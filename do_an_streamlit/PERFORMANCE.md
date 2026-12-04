# Toi uu hieu nang

## Cap nhat
Dung UI va worker (Ctrl+C), chep de cac file trong ZIP vao thu muc do an.

```bash
python3 -m pip install -r requirements.txt
python3 run.py
```

Khong can thay doi Excel, SQLite, giao dien dashboard hay CSS da sua header.

## Cache
- Excel van la nguon chinh; lan dau va khi file thay doi, doc bang Openpyxl va kiem tra nhu cu.
- Cache NPZ nen (khong dung pickle), luu bang hop le, bang loi, ghi chu va kieu du lieu trong `runtime/data_cache/`.
- UI va worker chia se cache tren dia; khoa lien tien trinh va ghi file atomically. Moi tien trinh giu ban RAM rieng, khong chia se RAM.
- Tu vo hieu hoa khi file thay doi (mtime, size, ctime, inode), logic analytics hoac phien ban thu vien thay doi. Neu file loi/hong, doc lai Excel. Neu file nguon thieu, bao loi; khong dung cache cu.
- Cache co du lieu doanh nghiep. Khong commit vao Git, khong chia se. Them `runtime/data_cache/` vao `.gitignore` neu dung Git. Neu can xoa cache, dung ca UI va worker truoc khi xoa thu muc nay; khong xoa `runtime/schedule.sqlite3`.
- Chi nap cac nguon can cho tung trang. Tong hop ban hang va KPI luu cache theo file/bo loc (toi da 12 ket qua moi ham), khong cache nhieu DataFrame lon theo bo loc.
- Giu nguyen quy tac KPI ky nam tron, xung dot chi trong tap ky duoc chon, doanh so toan kho, quy tac giu dong ban trung, dau am va loi nguon.

## Do toc do tren may cua ban
Dung app/worker neu muon do doc lap, chay:

```bash
python3 benchmark_performance.py
python3 benchmark_performance.py --excel
python3 -m unittest discover -s tests -v
```

Lenh thu hai do them doc truc tiep Excel (co the cham) va doi chieu cache voi Excel, khong xoa cache hay sua file nguon. Thoi gian do khong bao gom khoi dong trinh duyet va ve bieu do.
