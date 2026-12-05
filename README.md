# Phân tích dữ liệu và lập báo cáo kinh doanh

Đồ án thực hiện theo **Option 1: Phân tích dữ liệu và lập báo cáo**. Chương trình sử dụng Python và Streamlit để phân tích dữ liệu bán hàng, chỉ tiêu nhân viên và tồn kho từ các file Excel.

## 1. Mục tiêu

- Thống kê doanh số, số lượng bán và số đơn hàng theo thời gian.
- Xác định tháng có doanh số cao nhất, thấp nhất và sản phẩm bán chạy.
- So sánh kết quả bán hàng theo kho và theo dõi mức độ hoàn thành KPI của nhân viên.
- Phát hiện hàng tồn dưới ngưỡng, tồn âm và các vấn đề về chất lượng dữ liệu.
- Đưa ra nhận xét, đề xuất dựa trên kết quả phân tích và xuất báo cáo Excel.

## 2. Công nghệ sử dụng

| Công nghệ | Mục đích |
| --- | --- |
| Python | Xử lý nghiệp vụ |
| Pandas, NumPy | Làm sạch, tính toán và tổng hợp dữ liệu |
| Streamlit | Xây dựng giao diện |
| Altair | Vẽ biểu đồ |
| Openpyxl, XlsxWriter | Đọc và xuất file Excel |
| SQLite | Lưu thiết lập lịch và lịch sử báo cáo |

## 3. Dữ liệu đầu vào

Chương trình đọc sheet đầu tiên của ba file Excel trong thư mục `data/`. Hàng đầu tiên chứa tên cột.

| File | Nội dung |
| --- | --- |
| `sales_data.xlsx` | Dữ liệu đơn hàng và doanh số |
| `employee_data.xlsx` | Thông tin nhân viên và chỉ tiêu KPI |
| `inventory_data.xlsx` | Số lượng tồn kho và giá vốn |

Các cột cần có:

- `sales_data.xlsx`: `order_number`, `date_order`, `employee_code`, `warehouse_code`, `default_code`, `product_uom_qty`, `price_unit`, `price_total`.
- `employee_data.xlsx`: `employee_code`, `name`, `branch_name`, `target`, `start_date`, `end_date`.
- `inventory_data.xlsx`: `default_code`, `product_name`, `sum`, `standard_price`.

Nếu repository không chứa dữ liệu Excel, cần tạo thư mục `data/` và bổ sung đủ ba file đúng cấu trúc trước khi chạy. Nên lưu các mã sản phẩm, nhân viên và đơn hàng dưới dạng văn bản để giữ số 0 ở đầu mã.

## 4. Chức năng chính

| Chức năng | Mô tả |
| --- | --- |
| Tổng quan | Hiển thị các chỉ số kinh doanh và biểu đồ tổng hợp. |
| Bán hàng | Phân tích doanh số theo tháng, kho, sản phẩm; xếp hạng sản phẩm theo doanh số và số lượng; nhận xét và đề xuất. |
| KPI nhân viên | So sánh doanh số thực tế với chỉ tiêu được giao. |
| Tồn kho | Thống kê số lượng, giá trị tồn kho và cảnh báo dưới ngưỡng. |
| Kiểm tra dữ liệu | Phát hiện dòng lỗi và dữ liệu trùng lặp. |
| Xuất báo cáo | Tổng hợp kết quả phân tích và tải file Excel. |
| Thiết lập lịch | Cấu hình thời gian tạo báo cáo tự động. |
| Lịch sử báo cáo | Theo dõi kết quả chạy và tải lại báo cáo đã tạo. |
| Giới thiệu | Trình bày mục đích và quy tắc xử lý của chương trình. |

## 5. Cấu trúc thư mục

```text
do_an_streamlit/
├── .streamlit/
│   └── config.toml
├── data/                     # Dữ liệu Excel đầu vào
├── reports/                  # Báo cáo tự động được tạo khi chạy
├── runtime/                  # SQLite và cache, tự tạo khi chạy
├── tests/                    # Kiểm thử
├── analytics.py              # Làm sạch và tổng hợp dữ liệu
├── sales_analysis.py         # Nhận xét và đề xuất về bán hàng
├── app.py                    # Giao diện chính
├── dashboard_ui.py           # Biểu đồ và định dạng giao diện
├── data_cache.py             # Cache dữ liệu
├── report_job.py             # Tạo báo cáo tự động
├── schedule_ui.py            # Giao diện thiết lập lịch
├── scheduling.py             # Xử lý lịch và hàng đợi tác vụ
├── worker.py                 # Thực thi báo cáo theo lịch
├── run.py                    # Khởi động chương trình
├── verify_data.py            # Kiểm tra dữ liệu
├── benchmark_performance.py  # Đo thời gian xử lý
├── requirements.txt
└── README.md
```

## 6. Cài đặt và chạy chương trình

Khuyến nghị sử dụng Python 3.11 hoặc 3.12. Mở Terminal tại thư mục chứa `app.py` và `run.py`.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
```

Truy cập địa chỉ [http://localhost:8501](http://localhost:8501).

Lệnh `python run.py` khởi động cả giao diện Streamlit và worker tạo báo cáo tự động. Nếu chỉ cần sử dụng dashboard, có thể chạy:

```bash
python -m streamlit run app.py
```

Nhấn `Ctrl+C` để dừng chương trình.

## 7. Cách xử lý dữ liệu

Quy trình: đọc Excel → kiểm tra và làm sạch dữ liệu → tổng hợp số liệu → hiển thị biểu đồ → nhận xét → xuất báo cáo.

- **Doanh số:** tính bằng tổng cột `price_total`. Số đơn hàng được đếm theo mã `order_number` không trùng nhau. Giữ nguyên các giá trị âm và không tự xóa dòng bán giống nhau khi chưa có mã dòng đơn hàng.
- **KPI:** tỷ lệ hoàn thành = doanh số thực tế / chỉ tiêu × 100%. Chỉ xét các kỳ KPI nằm trọn khoảng ngày được chọn. Kỳ chồng lặp và chỉ tiêu bằng 0 được đánh dấu riêng.
- **Tồn kho:** giá trị tồn kho tham khảo = số lượng tồn × giá vốn. Sản phẩm có số lượng dưới ngưỡng được cảnh báo, tồn âm được phân loại riêng.
- **Nhận xét:** sử dụng các phép thống kê và điều kiện Python để tìm tháng doanh số cao/thấp, sản phẩm bán chạy và đề xuất hướng xử lý. Không sử dụng mô hình AI.

Để giảm thời gian đọc Excel, chương trình lưu dữ liệu đã chuẩn hóa trong bộ nhớ và thư mục `runtime/data_cache/`. Cache được cập nhật khi nguồn thay đổi. Lần chạy đầu tiên có thể chậm hơn các lần tiếp theo.

## 8. Tự động tạo báo cáo (chức năng bổ sung)

Ngoài phân tích trực tiếp trên dashboard, chương trình hỗ trợ tạo báo cáo theo ngày, tuần hoặc tháng.

1. Mở menu **Thiết lập lịch** và bật lịch tự động.
2. Chọn tần suất, thời gian chạy, kỳ báo cáo và ngưỡng tồn kho.
3. Lưu thiết lập hoặc bấm **Chạy ngay** để thử.
4. Mở **Lịch sử báo cáo** để xem kết quả và tải Excel.

Lịch sử được lưu bằng SQLite, báo cáo tự động được lưu trong thư mục `reports/`. Lịch sử dụng múi giờ Việt Nam (`Asia/Ho_Chi_Minh`). Worker phải tiếp tục hoạt động thì báo cáo mới được tạo theo lịch; chỉ đóng trình duyệt không làm dừng worker.

## 9. Kiểm thử

```bash
python -m unittest discover -s tests -v
```

Đo thời gian đọc và xử lý dữ liệu (tùy chọn):

```bash
python benchmark_performance.py
```

## 10. Hạn chế và hướng phát triển

- Doanh số được tính theo file nguồn, chưa xác định thuế, đơn vị tiền tệ và trạng thái đơn hàng.
- Phân tích theo mã kho, chưa có thông tin khu vực địa lý cụ thể.
- Chỉ so sánh tháng có dữ liệu và nằm trọn khoảng ngày được chọn và phạm vi ngày nguồn; điều này không bảo đảm dữ liệu của tháng đã đầy đủ.
- Dữ liệu tồn kho chỉ phản ánh một thời điểm, chưa có lịch sử nhập xuất hoặc ngày chốt tồn.
- Các kỳ KPI chồng lặp hoặc thiếu dữ liệu bán hàng cần được kiểm tra trước khi đánh giá nhân viên.

Trong tương lai có thể bổ sung dữ liệu khu vực, so sánh doanh số giữa các kỳ và hoàn thiện chất lượng dữ liệu nguồn.

> Lưu ý: Không đưa dữ liệu nội bộ, cache, database và báo cáo chứa thông tin thực tế lên repository công khai khi chưa được phép chia sẻ. Có thể sử dụng dữ liệu mẫu đã ẩn danh để chạy thử.
