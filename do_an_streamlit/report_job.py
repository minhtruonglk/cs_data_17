"""Tạo báo cáo tự động từ đúng ba file có sẵn, không phụ thuộc Streamlit."""
from pathlib import Path
import json
import pandas as pd
from analytics import sales_report,kpi_report,inventory_report,export_excel
from data_cache import load_source
from scheduling import period_bounds,now_local

def load_sources(root):
    return {kind:load_source(Path(root)/'data'/f'{kind}_data.xlsx',kind)[0]
            for kind in ['sales','employee','inventory']}

def build_report(root, config, job_id, moment=None, loader=load_sources):
    root=Path(root)
    moment=moment or now_local()
    sources=loader(root)
    sales=sources['sales'][0]
    start,end=period_bounds(config['period'],moment)
    if start is None:
        if sales.empty: raise ValueError('Không có dữ liệu bán hàng hợp lệ')
        start,end=sales.date_order.min().date(),sales.date_order.max().date()
    selected = sales if not sales.empty and (start,end) == (sales.date_order.min().date(),sales.date_order.max().date()) else sales[(sales.date_order>=pd.Timestamp(start)) & (sales.date_order<pd.Timestamp(end)+pd.Timedelta(days=1))]
    monthly,warehouses,products=sales_report(selected)
    tables={'Doanh_so_thang':monthly,'Doanh_so_kho':warehouses,'San_pham':products,
            'KPI':kpi_report(selected,sources['employee'][0],start,end),
            'Ton_kho':inventory_report(sources['inventory'][0],config['threshold'])}
    quality=[]
    for kind,(good,bad,notes) in sources.items():
        quality.append({'nguon':kind,'hop_le_sau_chuan_hoa':len(good),'dong_loi':len(bad),'ghi_chu':' | '.join(notes)})
        if not bad.empty: tables[f'Loi_{kind}']=bad
    tables['Chat_luong_du_lieu']=pd.DataFrame(quality)
    tables['Thong_tin']=pd.DataFrame({'noi_dung':['Gio_tao_Viet_Nam','Tu_ngay','Den_ngay','So_dong_ban_trong_ky','Doanh_so','Ngay_chot_ton','KPI','Nguong_ton'],
        'gia_tri':[moment.isoformat(),str(start),str(end),str(len(selected)),'Tong price_total theo file; chua xac nhan thue/don vi tien','Khong co trong file; khong coi ngay tao bao cao la ngay chot ton','Target cung don vi doanh so; chi ky day du; khoa ky chong lap',str(config['threshold'])]})
    folder=root/'reports'
    folder.mkdir(exist_ok=True)
    target=folder/f'Bao_cao_{moment:%Y%m%d_%H%M%S}_{job_id}.xlsx'
    pending=target.with_suffix('.tmp')
    try:
        pending.write_bytes(export_excel(tables))
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)
    return target.name
