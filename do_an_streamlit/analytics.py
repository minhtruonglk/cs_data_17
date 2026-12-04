"""Xử lý dữ liệu độc lập với giao diện để có thể kiểm thử."""
from io import BytesIO
import pandas as pd
import numpy as np

SCHEMAS = {
 'sales': ['order_number','date_order','employee_code','warehouse_code','default_code','product_uom_qty','price_unit','price_total'],
 'employee': ['employee_code','name','branch_name','target','start_date','end_date'],
 'inventory': ['default_code','product_name','sum','standard_price'],
}
NUMBERS = {'sales':['product_uom_qty','price_unit','price_total'], 'employee':['target'], 'inventory':['sum','standard_price']}
DATES = {'sales':['date_order'], 'employee':['start_date','end_date'], 'inventory':[]}
KEYS = {'sales':['order_number','default_code'], 'employee':['employee_code'], 'inventory':['default_code']}


def prepare(df, kind):
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    missing = set(SCHEMAS[kind]) - set(df.columns)
    if missing:
        raise ValueError('Thiếu cột: ' + ', '.join(sorted(missing)))
    df = df[SCHEMAS[kind]].copy()
    errors = pd.Series('', index=df.index)
    def flag(mask, message):
        errors.loc[mask] += message + '; '
    text_cols = set(SCHEMAS[kind]) - set(NUMBERS[kind]) - set(DATES[kind])
    for c in text_cols:
        df[c] = df[c].astype('string').str.strip().fillna('')
    for c in KEYS[kind]:
        flag(df[c].eq(''), f'Trống {c}')
    for c in NUMBERS[kind]:
        df[c] = pd.to_numeric(df[c], errors='coerce')
        flag(df[c].isna() | df[c].isin([float('inf'),float('-inf')]), f'Sai số {c}')
    for c in DATES[kind]:
        df[c] = pd.to_datetime(df[c], errors='coerce', format='mixed')
        flag(df[c].isna(), f'Sai ngày {c}')
    if kind == 'employee':
        df['start_date'] = df.start_date.dt.normalize()
        df['end_date'] = df.end_date.dt.normalize()
        flag(df.end_date < df.start_date, 'Ngày kết thúc trước ngày bắt đầu')
        flag(df.target < 0, 'Chỉ tiêu âm')
    if kind == 'inventory':
        flag(df.standard_price < 0, 'Giá vốn âm')
    bad = df.loc[errors.ne('')].copy()
    bad.insert(0, 'dong_excel', bad.index + 2)
    bad['loi'] = errors[errors.ne('')]
    good = df.loc[errors.eq('')].copy()
    # Không tự xóa dòng bán hàng giống nhau: thiếu mã dòng nên chưa chứng minh được trùng.
    notes = []
    duplicates = int(good.duplicated().sum())
    if duplicates:
        if kind == 'employee':
            good = good.drop_duplicates().copy()
            notes.append(f'Đã gộp {duplicates:,} dòng nhân viên/KPI giống hoàn toàn để không lặp chỉ tiêu.')
        else:
            notes.append(f'{duplicates:,} dòng giống hoàn toàn; được giữ nguyên, cần đối chiếu nguồn.')
    if kind == 'inventory' and good.default_code.duplicated().any():
        raise ValueError('Mã sản phẩm tồn kho bị lặp. Cần chuẩn hóa về một dòng/mã trước khi dùng.')
    return good, bad, notes


def sales_report(sales):
    monthly = sales.groupby(sales.date_order.dt.to_period('M').rename('thang')).agg(doanh_so=('price_total','sum'),so_luong=('product_uom_qty','sum')).reset_index()
    monthly['thang'] = monthly.thang.astype(str)
    warehouses = sales.groupby('warehouse_code', as_index=False, dropna=False).agg(doanh_so=('price_total','sum'),so_don=('order_number','nunique'))
    products = sales.groupby('default_code', as_index=False).agg(doanh_so=('price_total','sum'),so_luong=('product_uom_qty','sum'))
    return monthly, warehouses, products.sort_values('doanh_so', ascending=False)


def kpi_report(sales, employees, start, end):
    """Chỉ xét kỳ nằm trọn bộ lọc, tính doanh số theo ngày lịch trong kỳ.
    Phát hiện và khóa KPI các kỳ chồng nhau, không ghép nhiều-nhiều dữ liệu bán hàng.
    """
    start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    e = employees[(employees.start_date >= start) & (employees.end_date <= end)].copy()
    e = e.sort_values(['employee_code','start_date','end_date']).reset_index(drop=True)
    if e.empty:
        return pd.DataFrame(columns=list(e.columns)+['doanh_so','ty_le','trang_thai'])
    # Same overlap rule, inclusive endpoints. Earlier max end and next start
    # identify every overlapping interval without scanning active intervals.
    grouped_periods = e.groupby('employee_code', sort=False)
    previous_end = grouped_periods.end_date.cummax().groupby(e.employee_code, sort=False).shift()
    next_start = grouped_periods.start_date.shift(-1)
    conflicts = (previous_end.ge(e.start_date) | next_start.le(e.end_date)).to_numpy()
    # Aggregate only the fields needed for KPI and retain the original daily sums.
    daily = sales.groupby([sales.employee_code,sales.date_order.dt.normalize().rename('ngay')]).price_total.sum()
    grouped = {str(code): part.droplevel(0) for code,part in daily.groupby(level=0)}
    actual = np.zeros(len(e), dtype=float)
    for code, indices in grouped_periods.indices.items():
        amounts = grouped.get(str(code))
        if amounts is None:
            continue
        dates = amounts.index.to_numpy(dtype='datetime64[ns]')
        values = amounts.to_numpy()
        starts = e.start_date.iloc[indices].to_numpy(dtype='datetime64[ns]')
        ends = e.end_date.iloc[indices].to_numpy(dtype='datetime64[ns]')
        left = dates.searchsorted(starts, side='left')
        right = dates.searchsorted(ends, side='right')
        # Sum the original daily values, not cumulative subtraction (which can
        # lose precision for small KPI periods following very large sales).
        actual[indices] = [values[a:b].sum() for a,b in zip(left,right)]
    target = e.target.to_numpy()
    ratio = np.full(len(e), np.nan)
    np.divide(actual, target, out=ratio, where=(target>0)&~conflicts)
    e['doanh_so'] = actual
    e['ty_le'] = ratio
    e['trang_thai'] = np.select([conflicts,target==0,actual>=target],
                               ['Kỳ chồng lặp','Chưa giao chỉ tiêu','Đạt'], default='Chưa đạt')
    # Original result constructed rows with Python strings, not StringDtype.
    for col in ['employee_code','name','branch_name']:
        if col in e:
            e[col] = e[col].astype(object)
    return e


def inventory_report(inventory, threshold):
    result = inventory.rename(columns={'sum':'ton_kho','standard_price':'gia_von'}).copy()
    result['gia_tri_ton_tham_khao'] = result.ton_kho * result.gia_von
    result['trang_thai'] = 'Đủ tồn'
    result.loc[result.ton_kho < threshold,'trang_thai'] = 'Dưới ngưỡng'
    result.loc[result.ton_kho < 0,'trang_thai'] = 'Tồn âm'
    return result


def export_excel(tables):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter', engine_kwargs={'options':{'strings_to_formulas':False,'strings_to_urls':False}}) as writer:
        for title, df in tables.items():
            # Chỉ xuất bảng tổng hợp, không xuất gần 900k dòng vào bộ nhớ mỗi lần.
            df.to_excel(writer, sheet_name=title[:31], index=False)
            sheet = writer.sheets[title[:31]]
            sheet.freeze_panes(1, 0)
            sheet.autofilter(0,0,len(df),max(len(df.columns)-1,0))
            sheet.set_column(0,max(len(df.columns)-1,0),22)
    return buffer.getvalue()
