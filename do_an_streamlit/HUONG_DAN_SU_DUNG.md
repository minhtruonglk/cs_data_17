# Hướng dẫn sử dụng chương trình

**Đề tài:** Phân tích dữ liệu và lập báo cáo kinh doanh bằng Python và Streamlit.

Tài liệu hướng dẫn cách cài đặt, xem các báo cáo, sử dụng bộ lọc và xuất kết quả phân tích ra Excel.

## 1. Chuẩn bị dữ liệu

Đặt ba file Excel vào thư mục `data` của đồ án. Nếu chưa có thư mục này thì tạo mới.

```text
do_an_streamlit/
├── data/
│   ├── sales_data.xlsx
│   ├── employee_data.xlsx
│   └── inventory_data.xlsx
├── app.py
├── run.py
├── requirements.txt
└── README.md
```

| File | Nội dung |
| --- | --- |
| `sales_data.xlsx` | Đơn hàng, ngày bán, mã sản phẩm, số lượng, giá và doanh số. |
| `employee_data.xlsx` | Mã nhân viên, tên, chi nhánh, chỉ tiêu và thời gian áp dụng KPI. |
| `inventory_data.xlsx` | Mã sản phẩm, tên sản phẩm, số lượng tồn và giá vốn. |

Tên file và tên cột phải đúng với cấu trúc được mô tả trong [README.md](README.md). Chương trình đọc sheet đầu tiên của mỗi file. Hàng đầu tiên là tên cột. Hiện tại chưa hỗ trợ tải file lên trực tiếp từ giao diện.

## 2. Cài đặt và khởi động

Cần cài đặt Python (khuyến nghị phiên bản 3.11 hoặc 3.12). Mở Terminal hoặc Command Prompt tại thư mục chứa file `run.py`.

**Trên macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

**Trên Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
```

Sau khi chương trình khởi động, mở trình duyệt và truy cập [http://localhost:8501](http://localhost:8501).

Nếu Streamlit yêu cầu nhập email ở lần chạy đầu tiên, có thể bỏ trống và nhấn Enter. Lần đầu mở báo cáo bán hàng có thể mất nhiều thời gian do chương trình phải đọc và chuẩn hóa file Excel. Những lần sau sẽ nhanh hơn nhờ cache dữ liệu.

Nếu chỉ cần xem dashboard, không cần chạy lịch tự động, có thể dùng lệnh sau trong môi trường Python đã cài thư viện:

```bash
python -m streamlit run app.py
```

Không chạy trực tiếp `python app.py` vì giao diện Streamlit cần runtime riêng.

## 3. Sử dụng bộ lọc

Bên trái giao diện là danh sách chức năng và bộ lọc báo cáo. Bộ lọc thời gian, kho và nhân viên xuất hiện trên những trang cần dữ liệu bán hàng.

| Bộ lọc | Cách sử dụng |
| --- | --- |
| Khoảng ngày bán / kỳ KPI | Chọn ngày bắt đầu và ngày kết thúc cần phân tích. |
| 30 ngày cuối | Chọn 30 ngày gần nhất tính đến ngày cuối có trong dữ liệu nguồn, không phải ngày hiện tại. |
| Toàn kỳ | Xem toàn bộ khoảng thời gian có dữ liệu. |
| Kho bán hàng | Chọn một hoặc nhiều kho. Bỏ trống để xem tất cả kho. |
| Mã nhân viên | Chọn một hoặc nhiều nhân viên. Bỏ trống để xem tất cả. |
| Đặt lại bộ lọc | Quay về toàn bộ thời gian, kho và nhân viên. |

Các biểu đồ và số liệu được cập nhật theo bộ lọc. Riêng KPI sử dụng doanh số của nhân viên trên tất cả kho; báo cáo tồn kho không phụ thuộc vào bộ lọc bán hàng.

## 4. Sử dụng các chức năng

### 4.1. Tổng quan

Chọn **Tổng quan** ở menu bên trái để xem tình hình kinh doanh chung:

- Tổng doanh số, số đơn hàng, số lượng bán ròng và số mã sản phẩm.
- Biểu đồ doanh số theo tháng.
- 10 kho và 10 sản phẩm có doanh số cao nhất.
- Số mã tồn kho, giá trị tồn tham khảo và số sản phẩm cần chú ý (ngưỡng mặc định là 5).

Có thể di chuột lên biểu đồ để xem số liệu chi tiết.

### 4.2. Bán hàng

Đây là chức năng chính của đồ án.

1. Chọn **Bán hàng**.
2. Chọn khoảng ngày, kho hoặc nhân viên cần phân tích.
3. Xem biểu đồ doanh số theo tháng và xếp hạng sản phẩm.
4. Đọc phần **Nhận xét và đề xuất** để xác định tháng doanh số cao nhất, thấp nhất và sản phẩm bán chạy theo số lượng bán ròng.
5. Xem bảng **Phân tích chi tiết** ở phía dưới.

Bảng phân tích gồm bốn tab:

| Tab | Nội dung |
| --- | --- |
| Theo tháng | Doanh số và số lượng bán theo tháng. |
| Theo kho | Kết quả bán hàng của từng kho. |
| Theo sản phẩm | Tìm mã sản phẩm và sắp xếp theo doanh số hoặc số lượng bán ròng. |
| Dòng đơn hàng | Tìm theo mã đơn hàng hoặc mã sản phẩm; hiển thị tối đa 1.000 dòng phù hợp. |

Để so sánh tháng có doanh số cao nhất và thấp nhất, cần chọn ít nhất hai tháng có dữ liệu và nằm trọn khoảng ngày được xét. Tháng biên không đủ ngày không được dùng để xếp hạng. Điều này không bảo đảm mọi tháng được xét đều có dữ liệu đầy đủ.

### 4.3. KPI nhân viên

1. Chọn **KPI nhân viên**.
2. Chọn khoảng ngày chứa trọn các kỳ KPI cần xem (ví dụ từ đầu tháng đến cuối tháng).
3. Chọn mã nhân viên nếu muốn xem một nhóm cụ thể.
4. Xem biểu đồ kết quả và bảng chi tiết. Có thể tìm tên, mã nhân viên, lọc chi nhánh và trạng thái trong bảng.

| Trạng thái | Ý nghĩa |
| --- | --- |
| Đạt | Doanh số thực tế đạt hoặc vượt chỉ tiêu. |
| Chưa đạt | Doanh số thực tế thấp hơn chỉ tiêu. |
| Chưa giao chỉ tiêu | Chỉ tiêu bằng 0. |
| Kỳ chồng lặp | Các kỳ chỉ tiêu giao nhau; không tính tỷ lệ hoàn thành cho kỳ này. |

Bộ lọc riêng của bảng chỉ thay đổi các dòng hiển thị, không thay đổi các thẻ chỉ số và biểu đồ KPI phía trên. Cần kiểm tra tính đầy đủ của dữ liệu bán hàng trước khi đánh giá nhân viên.

### 4.4. Tồn kho

1. Chọn **Tồn kho**.
2. Nhập ngưỡng tồn tối thiểu chung (mặc định 5).
3. Nếu biết ngày chốt tồn, có thể nhập ngày này để tham chiếu; ngày khai báo không làm thay đổi dữ liệu tồn.
4. Xem giá trị tồn kho, số mã dưới ngưỡng, tồn âm và biểu đồ sản phẩm có giá trị tồn cao nhất.
5. Tìm sản phẩm theo mã hoặc tên. Chọn **Chỉ hiện hàng cần chú ý** để xem hàng tồn dưới ngưỡng hoặc tồn âm.

Sản phẩm có số lượng nhỏ hơn ngưỡng được đánh dấu **Dưới ngưỡng**; tồn âm được phân loại riêng. Dữ liệu tồn kho là số liệu có sẵn tại một thời điểm, không phải kết quả tính lại lịch sử nhập xuất.

### 4.5. Kiểm tra dữ liệu

Chọn **Kiểm tra dữ liệu** để xem số dòng hợp lệ, dòng lỗi và ghi chú chất lượng của từng file. Nếu có dòng lỗi, chương trình hiển thị mẫu và cung cấp nút **Tải toàn bộ dòng lỗi CSV**.

Mở file CSV hoặc xem lý do lỗi để chỉnh lại Excel nguồn. Chương trình không tự sửa file Excel gốc. Các dòng bán hàng giống nhau hoàn toàn không tự động bị xóa vì chưa có mã riêng của từng dòng đơn hàng.

### 4.6. Xuất báo cáo Excel

1. Chọn **Xuất báo cáo**.
2. Thiết lập khoảng ngày, kho và nhân viên ở bộ lọc bên trái.
3. Nhập ngưỡng tồn dùng trong báo cáo và ngày chốt tồn nếu biết.
4. Bấm **Tạo báo cáo Excel**.
5. Khi xuất hiện thông báo đã tạo báo cáo, bấm **Tải báo cáo Excel** để lưu file `Bao_cao_kinh_doanh.xlsx`.

Các sheet có thể có trong file Excel (tùy nguồn dữ liệu hợp lệ):

| Sheet | Nội dung |
| --- | --- |
| `Doanh_so_thang` | Tổng hợp theo tháng. |
| `Doanh_so_kho` | Tổng hợp theo kho. |
| `San_pham` | Tổng hợp theo sản phẩm. |
| `Nhan_xet` | Nhận xét và đề xuất từ kết quả bán hàng. |
| `KPI` | Kết quả thực hiện chỉ tiêu nhân viên. |
| `Ton_kho` | Số liệu và trạng thái tồn kho. |
| `Thong_tin` | Thông tin bộ lọc và cách tính báo cáo. |

Nếu thay đổi bộ lọc sau khi tạo file, cần bấm tạo báo cáo lại. Tồn kho trong Excel không bị giới hạn bởi bộ lọc bán hàng; KPI vẫn tính trên tất cả kho.

### 4.7. Thiết lập lịch (chức năng bổ sung)

Chương trình có thể tạo báo cáo định kỳ mà không cần thao tác trên trình duyệt. Cần khởi động bằng `python run.py` để worker hoạt động.

1. Chọn **Thiết lập lịch** và kiểm tra trạng thái worker.
2. Tích **Bật lịch tự động**.
3. Chọn tần suất hằng ngày, hằng tuần hoặc hằng tháng.
4. Chọn giờ chạy; chọn thêm ngày trong tuần hoặc ngày trong tháng nếu cần.
5. Chọn dữ liệu đưa vào báo cáo: hôm qua, tháng hiện tại đến ngày chạy, tháng trước hoặc toàn bộ dữ liệu.
6. Nhập ngưỡng cảnh báo tồn tối thiểu và bấm **Lưu thiết lập**.
7. Kiểm tra lần chạy tiếp theo tại mục **Lịch đã lưu**.

Để thử ngay, bấm **Chạy ngay với thiết lập đã lưu**. Sau đó mở Lịch sử báo cáo để xem kết quả. Nếu muốn tắt lịch tự động, bỏ tích và lưu lại.

Ví dụ khi trình diễn với dữ liệu lịch sử, nên chọn **Toàn bộ dữ liệu**, vì kỳ hôm qua hoặc tháng trước có thể không có đơn hàng trong file nguồn.

Lịch sử dụng giờ Việt Nam và không dùng bộ lọc tạm thời của dashboard. Máy và worker phải hoạt động để tạo báo cáo đúng lịch; đóng tab trình duyệt không làm dừng worker.

### 4.8. Lịch sử báo cáo

1. Chọn **Lịch sử báo cáo**.
2. Bấm **Làm mới lịch sử** để cập nhật trạng thái tác vụ.
3. Có thể lọc theo trạng thái Đang chờ, Đang chạy, Thành công hoặc Thất bại.
4. Trong phần **Tải báo cáo đã hoàn thành**, chọn file và bấm **Tải báo cáo Excel**.

Báo cáo tự động được lưu trong thư mục `reports/` và lịch sử được lưu trong `runtime/schedule.sqlite3`. File báo cáo tự động còn có thể chứa sheet chất lượng dữ liệu và các dòng lỗi. Nếu tác vụ thất bại, xem cột Lỗi, sửa nguyên nhân và chạy lại; chương trình không tự thử lại.

### 4.9. Giới thiệu

Trang này trình bày mục tiêu đồ án, cách tính các chỉ tiêu và các lưu ý về dữ liệu. Nên đọc trước khi sử dụng kết quả phân tích để đưa ra kết luận.

## 5. Cập nhật dữ liệu và dừng chương trình

Khi cần cập nhật dữ liệu, nên dừng chương trình bằng `Ctrl+C` tại Terminal, thay file tương ứng trong thư mục `data/` (giữ nguyên tên file và cấu trúc cột), rồi khởi động lại. Cache sẽ tự cập nhật khi phát hiện file nguồn thay đổi.

Không cần xóa thư mục `runtime/` sau mỗi lần cập nhật. Xóa thư mục này sẽ làm mất thiết lập lịch và lịch sử đã lưu. Nếu chỉ muốn tạo lại cache, dừng chương trình và xóa riêng `runtime/data_cache/`.

## 6. Một số lỗi thường gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| Báo thiếu file Excel | Kiểm tra tên file và thư mục `data/`. |
| Báo thiếu cột hoặc dữ liệu không hợp lệ | Kiểm tra tiêu đề cột theo README và xem mục Kiểm tra dữ liệu. |
| `ModuleNotFoundError` | Kích hoạt đúng môi trường Python và chạy `python -m pip install -r requirements.txt`. |
| `missing ScriptRunContext` | Dừng chương trình, chạy `python run.py` hoặc `python -m streamlit run app.py`. |
| Tải dữ liệu lần đầu chậm | Chờ quá trình đọc Excel và tạo cache hoàn tất. |
| Báo cáo không có doanh số | Kiểm tra bộ lọc, kỳ báo cáo và phạm vi ngày của file nguồn. Không mặc định doanh số thực tế bằng 0. |
| Không có kết quả KPI | Chọn khoảng ngày bao gồm trọn kỳ chỉ tiêu và kiểm tra hai nguồn bán hàng, nhân viên. |
| Worker chưa chạy | Khởi động cả hệ thống bằng `python run.py`. |
| Không tải được báo cáo cũ | Kiểm tra file tương ứng còn tồn tại trong thư mục `reports/` hay không. |

## 7. Gợi ý trình diễn đồ án

1. Mở trang Tổng quan để giới thiệu tập dữ liệu và các chỉ số chính.
2. Mở Bán hàng, chọn toàn kỳ rồi thử lọc theo một khoảng ngày chứa nhiều tháng đầy đủ.
3. Xem tháng doanh số cao/thấp, sản phẩm bán chạy, nhận xét và đề xuất.
4. Giới thiệu ngắn phần KPI nhân viên và tồn kho.
5. Mở Kiểm tra dữ liệu để cho thấy cách chương trình xử lý dữ liệu lỗi.
6. Tạo và tải một file Excel, mở sheet `Nhan_xet` cùng các bảng tổng hợp.
7. Nếu cần, trình diễn thêm chức năng Chạy ngay và Lịch sử báo cáo.

**Lưu ý:** Doanh số được tính từ `price_total` trong file nguồn; chưa xác nhận đơn vị tiền, thuế và trạng thái đơn hàng. Các nhận xét chỉ dựa vào số liệu và quy tắc thống kê, không khẳng định nguyên nhân kinh doanh khi chưa có thông tin bổ sung. Không chia sẻ dữ liệu nội bộ hoặc báo cáo thực tế khi chưa được phép.
