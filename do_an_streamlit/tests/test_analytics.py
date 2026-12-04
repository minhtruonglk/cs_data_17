import unittest
import pandas as pd
from analytics import prepare,kpi_report,inventory_report,export_excel

class AnalyticsTest(unittest.TestCase):
    def test_kpi_boundaries_zero_overlap(self):
        s=pd.DataFrame({'employee_code':['A','A','A','B'],'date_order':pd.to_datetime(['2026-01-31 23:59:59','2026-02-01','2026-01-01','2026-01-05'],format='mixed'),'price_total':[60,999,40,10]})
        e=pd.DataFrame({'employee_code':['A','A','B'],'name':['A','A','B'],'branch_name':['X']*3,'target':[100,200,0],'start_date':pd.to_datetime(['2026-01-01','2026-02-01','2026-01-01']),'end_date':pd.to_datetime(['2026-01-31','2026-02-28','2026-01-31'])})
        r=kpi_report(s,e,'2026-01-01','2026-01-31')
        self.assertEqual(len(r),2)
        self.assertEqual(r.iloc[0].doanh_so,100)
        self.assertEqual(r.iloc[0].ty_le,1)
        self.assertTrue(pd.isna(r.iloc[1].ty_le))
        r=kpi_report(s,pd.concat([e,e.iloc[[0]]]),'2026-01-01','2026-01-31')
        self.assertTrue(r[r.employee_code=='A'].ty_le.isna().all())
        self.assertTrue(kpi_report(s,e,'2026-01-02','2026-01-31').empty)
    def test_validation_and_inventory(self):
        df=pd.DataFrame({'default_code':['001','002','003'],'product_name':['A','B','C'],'sum':[0,-1,'bad'],'standard_price':[10,20,30]})
        good,bad,_=prepare(df,'inventory')
        self.assertEqual(len(bad),1)
        self.assertEqual(good.iloc[0].default_code,'001')
        inv=inventory_report(good,5)
        self.assertEqual(inv.trang_thai.tolist(),['Dưới ngưỡng','Tồn âm'])
        self.assertEqual(inv.gia_tri_ton_tham_khao.sum(),-20)
        self.assertTrue(export_excel({'Ton':inv}).startswith(b'PK'))
    def test_no_automatic_sales_deduplication(self):
        row={'order_number':'SO1','date_order':'2026-01-01','employee_code':'A','warehouse_code':'W','default_code':'001','product_uom_qty':1,'price_unit':10,'price_total':10}
        good,bad,notes=prepare(pd.DataFrame([row,row]),'sales')
        self.assertEqual(len(good),2)
        self.assertTrue(notes)

if __name__=='__main__': unittest.main()
