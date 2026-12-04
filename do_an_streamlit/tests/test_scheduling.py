import tempfile
import unittest
from datetime import datetime
from pathlib import Path
import pandas as pd
from scheduling import Store,DEFAULT,TZ,next_due,period_bounds
from report_job import build_report
from worker import WorkerLock

class SchedulingTest(unittest.TestCase):
    def test_calendar_timezone(self):
        cfg={**DEFAULT,'frequency':'monthly','monthday':31,'hour':7}
        self.assertEqual(next_due(cfg,datetime(2026,2,1,tzinfo=TZ)),datetime(2026,2,28,7,tzinfo=TZ))
        cfg['frequency']='weekly';cfg['weekday']=0
        self.assertEqual(next_due(cfg,datetime(2026,11,2,8,tzinfo=TZ)),datetime(2026,11,9,7,tzinfo=TZ))
        start,end=period_bounds('previous_month',datetime(2026,1,1,tzinfo=TZ))
        self.assertEqual(str(start),'2025-12-01');self.assertEqual(str(end),'2025-12-31')
    def test_persistence_and_dedup(self):
        with tempfile.TemporaryDirectory() as folder:
            s=Store(folder)
            s.save({**DEFAULT,'enabled':True},datetime(2026,11,2,6,tzinfo=TZ))
            s=Store(folder)
            self.assertTrue(s.settings()['enabled'])
            now=datetime(2026,11,2,7,1,tzinfo=TZ)
            s.schedule_due(now);s.schedule_due(now)
            self.assertEqual(len(s.history()),1)
            j=s.claim();self.assertIsNotNone(j);self.assertIsNone(s.claim())
            with self.assertRaises(ValueError):s.enqueue()
            s.finish(j['id'],error='Kiểm tra lỗi')
            self.assertEqual(s.history()[0]['status'],'failed')
            s.enqueue();s.claim();s.recover()
            self.assertEqual(s.history()[0]['status'],'failed')
    def test_catchup_and_disabled(self):
        with tempfile.TemporaryDirectory() as folder:
            s=Store(folder)
            s.save({**DEFAULT,'enabled':True},datetime(2026,10,1,6,tzinfo=TZ))
            s.schedule_due(datetime(2026,11,2,8,tzinfo=TZ))
            self.assertEqual(len(s.history()),1)
            self.assertTrue(s.history()[0]['slot'].startswith('2026-10-01'))
            self.assertTrue(s.settings()['next_run'].startswith('2026-11-03'))
            s.save({**DEFAULT,'enabled':False})
            s.schedule_due(datetime(2027,1,1,tzinfo=TZ))
            self.assertEqual(len(s.history()),1)
    def test_worker_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            with WorkerLock(Path(folder)/'test.lock'):
                with self.assertRaises(RuntimeError):
                    with WorkerLock(Path(folder)/'test.lock'):pass
    def test_report_job(self):
        sales=pd.DataFrame({'order_number':['SO1'],'date_order':pd.to_datetime(['2026-10-31 23:59:59']),'employee_code':['A'],'warehouse_code':['W'],'default_code':['001'],'product_uom_qty':[2],'price_unit':[5],'price_total':[10]})
        emp=pd.DataFrame({'employee_code':['A'],'name':['A'],'branch_name':['W'],'target':[10],'start_date':pd.to_datetime(['2026-10-01']),'end_date':pd.to_datetime(['2026-10-31'])})
        inv=pd.DataFrame({'default_code':['001'],'product_name':['A'],'sum':[3],'standard_price':[5]})
        def load(root):return {k:(df,pd.DataFrame(),[]) for k,df in [('sales',sales),('employee',emp),('inventory',inv)]}
        with tempfile.TemporaryDirectory() as folder:
            name=build_report(folder,DEFAULT,1,datetime(2026,11,1,7,tzinfo=TZ),loader=load)
            path=Path(folder)/'reports'/name
            x=pd.read_excel(path,sheet_name='Doanh_so_thang')
            self.assertEqual(x.doanh_so.sum(),10)
            k=pd.read_excel(path,sheet_name='KPI')
            self.assertEqual(k.iloc[0].ty_le,1)
            self.assertFalse(list(path.parent.glob('*.tmp')))

if __name__=='__main__':unittest.main()
