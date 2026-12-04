"""Shared, disposable local cache of validated Excel sources (no pickle)."""
from pathlib import Path
import hashlib
import json
import logging
import os
import tempfile
import threading
import numpy as np
import pandas as pd
import openpyxl
from filelock import FileLock
import analytics

LOG = logging.getLogger(__name__)
# Invalidate on parser/business-code or library changes, not just source changes.
VERSION = '1:' + hashlib.sha256(Path(analytics.__file__).read_bytes()).hexdigest() + ':' + pd.__version__ + ':' + np.__version__ + ':' + openpyxl.__version__
_MEMORY = {}
_MUTEX = threading.RLock()


def signature(path):
    s = Path(path).stat()
    return (s.st_mtime_ns, s.st_size, s.st_ctime_ns, s.st_ino)


def _read_excel(path, kind):
    frame = pd.read_excel(path, engine='openpyxl', dtype={c:'string' for c in ['employee_code','default_code','order_number','warehouse_code']})
    return analytics.prepare(frame, kind)


def _encode_frame(frame, prefix, arrays):
    columns = []
    arrays[prefix+'index'] = frame.index.to_numpy(dtype=np.int64)
    for i, col in enumerate(frame.columns):
        key = prefix+str(i)
        series = frame[col]
        dtype = str(series.dtype)
        if pd.api.types.is_string_dtype(series.dtype) or series.dtype == object:
            # All object columns produced by prepare are strings (error messages).
            if series.dtype == object and not all(isinstance(x,str) for x in series.dropna()):
                raise TypeError(f'Unsupported cache column {col}')
            codes, values = pd.factorize(series, sort=False)
            arrays[key] = codes.astype(np.int32)
            arrays[key+'dict'] = np.asarray(values, dtype=str)
            mode = 'text'
        elif pd.api.types.is_datetime64_any_dtype(series.dtype):
            arrays[key] = series.to_numpy(dtype='datetime64[ns]')
            mode = 'date'
        elif pd.api.types.is_numeric_dtype(series.dtype) and not pd.api.types.is_extension_array_dtype(series.dtype):
            arrays[key] = series.to_numpy()
            mode = 'number'
        else:
            raise TypeError(f'Unsupported cache dtype {dtype}')
        columns.append([str(col), dtype, mode])
    return columns


def _decode_frame(data, prefix, columns):
    result = {}
    for i, (col, dtype, mode) in enumerate(columns):
        key = prefix+str(i)
        values = data[key]
        if mode == 'text':
            dictionary = data[key+'dict'].astype(object)
            # Factorize uses -1 for missing; keep original missing values/dtype.
            out = np.empty(len(values), dtype=object)
            valid = values >= 0
            out[valid] = dictionary[values[valid]]
            out[~valid] = pd.NA
            result[col] = pd.Series(out, dtype=dtype)
        else:
            result[col] = pd.Series(values, dtype=dtype)
    frame = pd.DataFrame(result)
    frame.index = pd.Index(data[prefix+'index'])
    return frame


def _save(cache, sig, path, kind, result):
    good, bad, notes = result
    arrays = {}
    meta = {'version':VERSION,'signature':list(sig),'path':str(path),'kind':kind,'notes':notes,
            'good':_encode_frame(good,'g',arrays),'bad':_encode_frame(bad,'b',arrays)}
    arrays['metadata'] = np.asarray(json.dumps(meta, ensure_ascii=False))
    # Publish all tables and metadata together; readers never see a partial file.
    fd, tmp = tempfile.mkstemp(prefix=kind+'-', suffix='.npz', dir=cache.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            np.savez_compressed(f, **arrays)
        os.replace(tmp, cache)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _restore(cache, sig, path, kind):
    if not cache.is_file():
        return None
    try:
        with np.load(cache, allow_pickle=False) as data:
            meta = json.loads(str(data['metadata'].item()))
            if (meta['version'],meta['signature'],meta['path'],meta['kind']) != (VERSION,list(sig),str(path),kind):
                return None
            return (_decode_frame(data,'g',meta['good']),_decode_frame(data,'b',meta['bad']),meta['notes'])
    except Exception as exc:
        LOG.warning('Ignoring unreadable cache %s: %s', cache.name, exc)
        return None


def load_source(path, kind):
    """Return ((good, bad, notes), signature). Treat returned frames as read-only."""
    path = Path(path).resolve()
    if kind not in analytics.SCHEMAS:
        raise ValueError('Unknown source kind')
    key = (str(path),kind)
    with _MUTEX:
        sig = signature(path)
        if key in _MEMORY and _MEMORY[key][0] == sig:
            return _MEMORY[key][1], sig
        folder = path.parent.parent/'runtime'/'data_cache'
        cache = folder/(kind+'.npz')
        # UI and worker share one disk snapshot and serialize initial Excel parsing.
        try:
            folder.mkdir(parents=True, exist_ok=True)
            lock = FileLock(str(cache)+'.lock', timeout=600)
            lock.acquire()
        except OSError as exc:
            LOG.warning('Disk cache unavailable: %s', exc)
            lock = None
        try:
            sig = signature(path)
            result = _restore(cache,sig,path,kind) if lock is not None else None
            if result is None:
                result = _read_excel(path,kind)
                if signature(path) != sig:
                    raise ValueError(f'{path.name} thay đổi khi đang đọc; thay file xong rồi chạy lại.')
                if lock is not None:
                    try:
                        _save(cache,sig,path,kind,result)
                    except (OSError,TypeError,ValueError) as exc:
                        LOG.warning('Could not save local cache: %s',exc)
            if signature(path) != sig:
                raise ValueError(f'{path.name} thay đổi khi đang đọc; thay file xong rồi chạy lại.')
            _MEMORY[key] = (sig,result)
            return result,sig
        finally:
            if lock is not None:
                lock.release()
