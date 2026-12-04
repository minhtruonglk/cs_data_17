# Đồ án Streamlit v2: Báo cáo bán hàng, tồn kho và KPI theo lịch

## Thay đổi trong v2

- Đã bỏ hoàn toàn giao diện upload và chọn nguồn dữ liệu.
- Chỉ đọc ba file Excel có sẵn trong thư mục data.
- Thiết lập lịch trực tiếp trên giao diện: bật/tắt, giờ/phút, ngày/tuần/tháng, kỳ báo cáo, ngưỡng tồn.
- Múi giờ cố định Việt Nam: Asia/Ho_Chi_Minh.
- Lưu thiết lập và nhật ký vào SQLite, không mất khi khởi động lại.
- Worker chạy độc lập với trình duyệt. Nút Chạy ngay xếp tác vụ cho worker.
- Có lịch sử thành công/thất bại, thông báo lỗi và tải lại báo cáo.
- Khóa worker độc quyền, chống xếp lặp cùng mốc lịch. Không tự xóa báo cáo cũ.

## 1. Cài đặt

Khuyến nghị Python 3.11 hoặc 3.12; RAM 8 GB trở lên cho file bán hàng lớn.
Giải nén, mở thư mục do_an_streamlit trong VS Code, mở Terminal tại thư mục có app.py và run.py.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
```

Ubuntu:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
```

Nếu thiếu venv trên Ubuntu: cài python3-venv bằng trình quản lý gói hệ thống.
Sau khi Terminal báo đã khởi động, mở http://localhost:8501.

**Bản v2 cần chạy python run.py để có cả giao diện và worker.**
Lệnh cũ python -m streamlit run app.py chỉ khởi động giao diện; lịch sẽ không tự chạy nếu không có worker riêng.
Đóng tab trình duyệt không dừng lịch. Tắt máy, đóng Terminal hoặc Ctrl+C sẽ dừng chương trình nếu chưa cài chạy nền.

Có thể chạy riêng hai tiến trình khi cần:

```bash
python worker.py
python -m streamlit run app.py
```

Mỗi lệnh ở một Terminal. Chỉ cho phép một worker hoạt động trên cùng thư mục. Không chạy thêm worker riêng nếu đã dùng run.py.

## 2. Thiết lập lịch trên giao diện

1. Mở menu Thiết lập lịch.
2. Kiểm tra trạng thái Bộ chạy lịch đang hoạt động.
3. Bật lịch tự động.
4. Chọn tần suất, giờ và phút.
5. Nếu lịch tuần: chọn ngày trong tuần. Nếu lịch tháng: chọn ngày 1–31.
6. Chọn kỳ dữ liệu: Hôm qua, Tháng hiện tại đến ngày chạy, Tháng trước hoặc Toàn bộ dữ liệu.
7. Nhập ngưỡng tồn tối thiểu.
8. Bấm Lưu thiết lập và kiểm tra Lần chạy kế tiếp.
9. Có thể bấm Chạy ngay với thiết lập đã lưu để thử trước.
10. Mở Lịch sử báo cáo, bấm Làm mới; khi thành công, chọn báo cáo và tải Excel.

Ví dụ: ngày 1 hằng tháng, 07:00, kỳ Tháng trước. Mỗi lần chạy tạo báo cáo bán hàng và KPI của tháng đã kết thúc, kèm ảnh chụp tồn kho hiện có.
KPI chỉ xét kỳ nằm trọn khoảng báo cáo. Báo cáo Hôm qua thường không có kỳ KPI tháng đầy đủ; hãy dùng Tháng trước khi đánh giá KPI tháng.

Mốc lịch được hiểu theo giờ Việt Nam, không phụ thuộc múi giờ hệ điều hành. Windows cần gói tzdata đã có trong requirements.
Nếu chọn ngày 31 trong tháng chỉ có 28/29/30 ngày, lịch chạy vào ngày cuối tháng.
Bấm Lưu thiết lập sẽ tính mốc kế tiếp sau thời điểm lưu; không tự chạy bù một mốc trước đó ngay khi vừa bật lịch.

Lịch được worker kiểm tra khoảng mỗi 5 giây khi rảnh. Nếu báo cáo trước còn chạy, tác vụ mới chờ trong hàng đợi. Không bảo đảm đúng từng giây; file lớn cần thời gian xử lý.

### Khi máy bị tắt hoặc tiến trình dừng

- Sau khi khởi động lại, nếu còn mốc đã lưu quá hạn: xếp một tác vụ bù cho mốc đó, không tạo hàng loạt báo cáo cho tất cả mốc trung gian.
- Kỳ của tác vụ bù tính theo mốc lịch gốc. File đầu vào vẫn là ba file hiện có lúc chạy, không phải bản sao lịch sử tại mốc đã bỏ lỡ.
- Tác vụ đang chạy bị ngắt được đánh dấu thất bại khi worker khởi động lại. Không tự thử lại, hãy xem lỗi và Chạy ngay sau khi sửa.
- Tác vụ đã xếp giữ thiết lập lúc được xếp. Tắt lịch/chỉnh lịch không hủy việc đã chờ hoặc đang chạy.
- Không sửa/xóa runtime/schedule.sqlite3 khi chương trình đang chạy.

## 3. Cập nhật ba file nguồn

Giữ đúng tên trong data:

- sales_data.xlsx: order_number, date_order, employee_code, warehouse_code, default_code, product_uom_qty, price_unit, price_total.
- employee_data.xlsx: employee_code, name, branch_name, target, start_date, end_date.
- inventory_data.xlsx: default_code, product_name, sum, standard_price.

Hàng đầu là tiêu đề, chương trình đọc sheet đầu tiên. Không có upload trên giao diện.
Để cập nhật: đợi tác vụ hiện tại xong, thay file trong thư mục data bằng file mới cùng tên. Không thay file trong lúc đang đọc. Khuyến nghị chuẩn bị file bên ngoài data rồi đổi tên/thay thế một lần khi hoàn tất.

Giữ mã dạng văn bản để không mất số 0 đầu. Chương trình chưa tự đổi múi giờ date_order vì nguồn chưa xác nhận UTC hay giờ Việt Nam.
Lần đọc đầu gần 900.000 dòng có thể mất vài phút. Dashboard và worker có cache riêng; đọc lại khi ngày sửa/dung lượng file thay đổi. Khởi động lại để xóa cache trong bộ nhớ.
Worker yêu cầu đủ cả ba file; thiếu file hoặc sai schema sẽ ghi tác vụ thất bại, không tạo báo cáo thiếu phần.

## 4. Quy tắc nghiệp vụ

### Bán hàng

Doanh số theo file = tổng price_total, chưa khẳng định gồm/không gồm thuế. Không tự thay bằng số lượng nhân đơn giá. Chưa có trạng thái đơn nên chưa phân biệt được nháp/hủy nếu nguồn chứa các đơn này.
Số đơn đếm mã order_number riêng biệt. Giữ dấu âm. Không tự xóa dòng bán giống nhau do thiếu mã dòng đơn.
Bộ lọc ngày gồm cả ngày cuối. Bộ lọc dashboard chỉ áp dụng báo cáo thủ công; tác vụ tự động dùng kỳ trong Thiết lập lịch và tất cả kho/nhân viên.

### KPI

Giả định target là chỉ tiêu doanh số cùng đơn vị với price_total.
Tính theo employee_code và kỳ start_date đến hết end_date; không ghép nhiều-nhiều làm tăng doanh số.
Chỉ xét kỳ nằm trọn khoảng báo cáo, không chia chỉ tiêu theo số ngày.
Gộp dòng nhân viên/KPI giống hoàn toàn. Kỳ vẫn chồng lặp sau khi gộp được đánh dấu và để trống tỷ lệ.
Chỉ tiêu 0 hiện Chưa giao chỉ tiêu, không chia cho 0. ty_le = 1 nghĩa là 100%.
KPI dùng tất cả kho của nhân viên. branch_name không được dùng để suy ra warehouse_code.

### Tồn kho

sum là số lượng tồn; standard_price là giá vốn tại thời điểm xuất file. Giá trị tồn tham khảo = sum × standard_price, không dùng để tính lợi nhuận bán hàng lịch sử.
Ảnh chụp tồn độc lập với khoảng ngày bán/KPI; thiếu ngày chốt, kho và lịch sử nhập–xuất. Không coi ngày tạo báo cáo là ngày chốt tồn.
Ngưỡng cảnh báo là tham số chung người dùng nhập. Tồn bằng ngưỡng không cảnh báo; dưới ngưỡng dùng dấu <; số lượng âm có trạng thái riêng.

### Dữ liệu lỗi

Thiếu cột: từ chối file. Sai ngày/số, thiếu khóa, giá vốn âm hoặc chỉ tiêu âm: tách dòng khỏi phép tính. Báo cáo tự động có sheet lỗi và thống kê chất lượng dữ liệu. Báo cáo thành công có thể vẫn có dòng nguồn bị loại: cần đọc sheet Chat_luong_du_lieu.
Mã tồn bị lặp: từ chối để tránh tính sai giá trị. Không sửa file gốc.
Nguồn bán không có dữ liệu trong kỳ vẫn tạo báo cáo rỗng phần bán, ghi số dòng trong sheet Thong_tin; không suy đoán dữ liệu mới.

## 5. File và thư mục

- app.py: dashboard, bộ lọc, xuất thủ công; đã bỏ upload.
- schedule_ui.py: màn hình lịch và lịch sử tải báo cáo.
- scheduling.py: SQLite, lịch ngày/tuần/tháng, hàng đợi và trạng thái.
- worker.py: xử lý nền, heartbeat, khóa worker, khôi phục tác vụ bị ngắt.
- report_job.py: đọc ba file và tạo Excel tự động.
- run.py: khởi động giao diện và worker bằng một lệnh.
- analytics.py: kiểm tra và tính báo cáo.
- tests/: kiểm thử nghiệp vụ và lịch chạy.
- data/: ba file nguồn kèm theo.
- runtime/: tự tạo lúc chạy, chứa thiết lập và nhật ký SQLite. Sao lưu thư mục này nếu muốn giữ lịch khi chuyển máy.
- reports/: tự tạo lúc chạy, chứa các báo cáo Excel có dấu thời gian và mã tác vụ.

Dữ liệu xử lý trên máy chạy ứng dụng. Chạy trong môi trường được phép lưu dữ liệu doanh nghiệp. Bộ cài chưa triển khai lên máy của bạn; lịch mặc định tắt, cần bật trên giao diện sau khi cài.

## 6. Chạy nền Ubuntu bằng systemd (tùy chọn)

Chép dự án vào /opt/do_an_streamlit, tạo .venv và cài thư viện trước.
Tạo /etc/systemd/system/do-an-streamlit.service, thay YOUR_USER bằng user thật có quyền đọc data và ghi runtime/reports:

```ini
[Unit]
Description=Streamlit reporting dashboard and scheduler
After=network.target

[Service]
Type=simple
User=YOUR_USER
WorkingDirectory=/opt/do_an_streamlit
ExecStart=/opt/do_an_streamlit/.venv/bin/python /opt/do_an_streamlit/run.py --server.headless=true
Restart=on-failure
RestartSec=5
KillMode=control-group

[Install]
WantedBy=multi-user.target
```

Sau khi cấu hình đúng user và đường dẫn:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now do-an-streamlit
sudo systemctl status do-an-streamlit
journalctl -u do-an-streamlit -n 100 --no-pager
```

Giờ chạy báo cáo vẫn chỉnh hoàn toàn trong giao diện; systemd chỉ giữ chương trình hoạt động và khởi động cùng máy.
Trên Windows, có thể tạo Task Scheduler tác vụ lúc đăng nhập/khởi động để chạy .venv\Scripts\python.exe với đối số run.py và Start in là thư mục dự án. Lịch báo cáo vẫn cấu hình trong Streamlit.

## 7. Kiểm thử và demo

```bash
python -m unittest discover -s tests -v
python verify_data.py
```

8 bài kiểm thử bao gồm: cuối ngày, chỉ tiêu 0, kỳ chồng, dữ liệu lỗi, xuất Excel; ngày cuối tháng, đổi năm, lưu lịch, chống chạy lặp, chạy bù, khôi phục sau gián đoạn và khóa worker.

Demo: mở Kiểm tra dữ liệu → chọn tháng đầy đủ xem bán hàng/KPI → mở Thiết lập lịch → lưu giờ chạy → Chạy ngay → Lịch sử báo cáo → tải Excel → đặt một mốc vài phút tới và đóng tab trình duyệt, giữ chương trình chạy để chứng minh tự động hóa.

Dàn ý báo cáo: bài toán → dữ liệu → quy tắc → kiến trúc Streamlit/SQLite/worker/Pandas → cài đặt → kiểm thử → kết quả → hạn chế và hướng phát triển.

Dữ liệu thực tế: 895.392 dòng bán, 586.385 mã đơn; từ 05/02/2021 đến 22/10/2026. 2.865 dòng nhân viên/KPI giống hoàn toàn được gộp. 6 dòng tồn có giá vốn âm tách khỏi phép tính. Sau gộp vẫn có kỳ KPI chồng lặp, cần đối chiếu nguồn trước khi đánh giá nhân viên thật.

Kiểm tra v2 trước khi đóng gói: 8 bài kiểm thử đạt; Streamlit AppTest xác nhận giao diện không có file uploader, lưu được giờ 09:15; thử worker độc lập tạo báo cáo Excel từ đủ ba file thật và tải được qua Lịch sử báo cáo. Chưa cài dịch vụ lên máy của người dùng và chưa kiểm tra hình thức bằng trình duyệt thực tế.
