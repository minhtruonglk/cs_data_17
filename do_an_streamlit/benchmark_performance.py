"""Measure local loading and processing without modifying Excel or scheduler DB."""
import argparse
from pathlib import Path
from time import perf_counter
from pandas.testing import assert_frame_equal
from analytics import sales_report,kpi_report
import data_cache as cache

ROOT=Path(__file__).resolve().parent


def timed(label, fn):
    start=perf_counter()
    result=fn()
    print(f'{label}: {perf_counter()-start:.3f} s',flush=True)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--excel',action='store_true',help='Also measure direct Excel parsing and compare with cache (slow).')
    args=parser.parse_args()
    frames={}
    for kind in ['sales','employee','inventory']:
        path=ROOT/'data'/f'{kind}_data.xlsx'
        first,sig=timed(f'{kind}: first load (Excel or existing disk cache)',lambda:cache.load_source(path,kind))
        cache._MEMORY.clear()
        second,sig2=timed(f'{kind}: reload without RAM cache',lambda:cache.load_source(path,kind))
        third,sig3=timed(f'{kind}: RAM cache',lambda:cache.load_source(path,kind))
        if sig!=sig2 or sig!=sig3:
            raise RuntimeError('Source changed during benchmark')
        for a,b in zip(first[:2],second[:2]): assert_frame_equal(a,b)
        assert first[2]==second[2] and third is second
        if args.excel:
            direct=timed(f'{kind}: direct Excel + validation',lambda:cache._read_excel(path,kind))
            if cache.signature(path)!=sig: raise RuntimeError('Source changed during benchmark')
            for a,b in zip(direct[:2],second[:2]): assert_frame_equal(a,b)
            assert direct[2]==second[2]
        frames[kind]=second[0]
        print(f'  Valid: {len(second[0]):,}; rejected: {len(second[1]):,}',flush=True)
    sales=frames['sales']
    timed('Sales aggregation',lambda:sales_report(sales))
    if not sales.empty:
        timed('KPI aggregation',lambda:kpi_report(sales,frames['employee'],sales.date_order.min(),sales.date_order.max()))
    print('Cache parity checks passed.',flush=True)


if __name__=='__main__': main()
