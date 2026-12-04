"""Đối chiếu toàn bộ dữ liệu, không cần chạy giao diện."""
from pathlib import Path
import json,time
import pandas as pd
from analytics import prepare,sales_report,kpi_report,inventory_report
root=Path(__file__).parent
frames={}
result={}
for kind in ['employee','inventory','sales']:
    start=time.time()
    df=pd.read_excel(root/'data'/f'{kind}_data.xlsx',engine='openpyxl',dtype={'employee_code':'string','default_code':'string','order_number':'string','warehouse_code':'string'})
    good,bad,notes=prepare(df,kind)
    frames[kind]=good
    result[kind]={'input_rows':len(df),'valid_rows':len(good),'invalid_rows':len(bad),'notes':notes,'seconds':round(time.time()-start,1)}
    print(kind,result[kind],flush=True)
s=frames['sales']; m,w,p=sales_report(s)
assert abs(m.doanh_so.sum()-s.price_total.sum()) < 1
assert abs(w.doanh_so.sum()-s.price_total.sum()) < 1
assert abs(p.doanh_so.sum()-s.price_total.sum()) < 1
k=kpi_report(s,frames['employee'],s.date_order.min(),s.date_order.max())
result['summary']={'min_date':str(s.date_order.min()),'max_date':str(s.date_order.max()),'sales_total':float(s.price_total.sum()),'unique_orders':int(s.order_number.nunique()),'kpi_rows':len(k),'kpi_status':{str(a):int(b) for a,b in k.trang_thai.value_counts().items()},'inventory_rows':len(inventory_report(frames['inventory'],5))}
(root/'KET_QUA_KIEM_TRA.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(result['summary'],flush=True)
