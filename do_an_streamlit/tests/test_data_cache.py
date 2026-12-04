import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from pandas.testing import assert_frame_equal
import data_cache as cache


class CacheTest(unittest.TestCase):
    def test_disk_memory_invalidation_and_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'data'/'inventory_data.xlsx'
            path.parent.mkdir()
            original = pd.DataFrame({'default_code':['001','002','003'],'product_name':['A','B','C'],'sum':[0,-1,'bad'],'standard_price':[10,20,30]})
            original.to_excel(path,index=False)
            with patch.object(cache,'_read_excel', wraps=cache._read_excel) as reader:
                first,sig=cache.load_source(path,'inventory')
                self.assertEqual(reader.call_count,1)
                self.assertIs(cache.load_source(path,'inventory')[0],first)
                cache._MEMORY.clear()
                second,sig2=cache.load_source(path,'inventory')
                self.assertEqual(reader.call_count,1)
                self.assertEqual(sig,sig2)
                for a,b in zip(first[:2],second[:2]): assert_frame_equal(a,b)
                self.assertEqual(first[2],second[2])
                original.loc[0,'sum']=5
                original.to_excel(path,index=False)
                changed,sig3=cache.load_source(path,'inventory')
                self.assertNotEqual(sig,sig3)
                self.assertEqual(changed[0].iloc[0]['sum'],5)
                self.assertEqual(reader.call_count,2)
                cache._MEMORY.clear()
                (Path(folder)/'runtime/data_cache/inventory.npz').write_bytes(b'bad cache')
                self.assertEqual(cache.load_source(path,'inventory')[0][0].iloc[0]['sum'],5)
                self.assertEqual(reader.call_count,3)
                cache._MEMORY.clear()

    def test_sales_codes_dates_and_duplicate_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'data'/'sales_data.xlsx';path.parent.mkdir()
            row={'order_number':'0001','date_order':'2026-01-01 23:59:59','employee_code':'001','warehouse_code':'','default_code':'0002','product_uom_qty':1.25,'price_unit':10.5,'price_total':13.125}
            pd.DataFrame([row,row,{**row,'date_order':'invalid'}]).to_excel(path,index=False)
            first,_=cache.load_source(path,'sales')
            cache._MEMORY.clear()
            with patch.object(cache,'_read_excel',side_effect=AssertionError('Cache should be used')):
                second,_=cache.load_source(path,'sales')
            for a,b in zip(first[:2],second[:2]): assert_frame_equal(a,b)
            self.assertEqual(first[2],second[2])
            self.assertEqual(len(second[0]),2)
            self.assertEqual(second[0].iloc[0].order_number,'0001')
            cache._MEMORY.clear()

    def test_all_valid_empty_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'data'/'sales_data.xlsx';path.parent.mkdir()
            row={'order_number':'0001','date_order':'2026-01-01','employee_code':'001','warehouse_code':'W','default_code':'0002','product_uom_qty':1,'price_unit':10,'price_total':10}
            pd.DataFrame([row]).to_excel(path,index=False)
            first,_=cache.load_source(path,'sales')
            self.assertTrue(first[1].empty)
            cache._MEMORY.clear()
            with patch.object(cache,'_read_excel',side_effect=AssertionError('Cache should be used')):
                second,_=cache.load_source(path,'sales')
            for a,b in zip(first[:2],second[:2]): assert_frame_equal(a,b)
            cache._MEMORY.clear()
