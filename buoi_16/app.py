import os
import io
from datetime import datetime
import pandas as pd
import numpy as np
import streamlit as st
from apscheduler.schedulers.background import BackgroundScheduler

# Thư viện xuất định dạng Excel
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

# --- CẤU HÌNH GIAO DIỆN STREAMLIT ---
st.set_page_config(
    page_title="Hệ Thống Phân Tích Dữ Liệu & Báo Cáo Tự Động",
    page_icon="📈",
    layout="wide"
)

# --- 1. TỐI ƯU HÓA ĐỌC DỮ LIỆU TỪ 3 FILE EXCEL ---
@st.cache_data(show_spinner="Đang đọc dữ liệu từ Excel (Gần 900k bản ghi)...")
def load_enterprise_data():
    sales_path = "example_data/sales_data.xlsx"
    emp_path = "example_data/employee_data.xlsx"
    inv_path = "example_data/inventory_data.xlsx"

    if not (os.path.exists(sales_path) and os.path.exists(emp_path) and os.path.exists(inv_path)):
        st.error("❌ Không tìm thấy đủ 3 file: sales_data.xlsx, employee_data.xlsx, inventory_data.xlsx!")
        st.stop()

    df_sales = pd.read_excel(sales_path)
    df_emp = pd.read_excel(emp_path)
    df_inv = pd.read_excel(inv_path)

    # Đảm bảo chuẩn hóa kiểu ngày tháng
    df_sales['date_order'] = pd.to_datetime(df_sales['date_order'])
    df_sales['year'] = df_sales['date_order'].dt.year
    df_sales['month_year'] = df_sales['date_order'].dt.to_period('M').astype(str)

    # Tính giá trị tồn kho
    df_inv['inventory_value'] = df_inv['sum'] * df_inv['standard_price']

    # Danh mục nhân viên duy nhất
    df_emp_unique = df_emp.drop_duplicates(subset=['employee_code'])[['employee_code', 'name', 'branch_name']]

    return df_sales, df_emp, df_inv, df_emp_unique

df_sales_raw, df_emp_raw, df_inv_raw, df_emp_meta = load_enterprise_data()

# --- 2. HÀM XUẤT BÁO CÁO EXCEL ĐỊNH DẠNG CHUYÊN NGHIỆP ---
def generate_excel_report(df_sales_filtered, df_emp_perf, df_inv):
    wb = Workbook()
    wb.remove(wb.active)

    font_header = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    fill_header = PatternFill(start_color='1F4E78', fill_type='solid')
    border_thin = Border(left=Side(style='thin', color='D9D9D9'),
                         right=Side(style='thin', color='D9D9D9'),
                         top=Side(style='thin', color='D9D9D9'),
                         bottom=Side(style='thin', color='D9D9D9'))

    # Sheet 1: Hiệu suất nhân viên
    ws_hr = wb.create_sheet(title="Hieu_Suat_Nhan_Vien")
    for r in dataframe_to_rows(df_emp_perf, index=False, header=True):
        ws_hr.append(r)

    # Sheet 2: Tồn kho & Cảnh báo
    ws_inv = wb.create_sheet(title="Quan_Ly_Ton_Kho")
    inv_export = df_inv[['default_code', 'product_name', 'sum', 'standard_price', 'inventory_value', 'warning_status']]
    for r in dataframe_to_rows(inv_export, index=False, header=True):
        ws_inv.append(r)

    # Sheet 3: Doanh số theo Kho hàng
    ws_wh = wb.create_sheet(title="Doanh_Thu_Kho_Hang")
    df_wh = df_sales_filtered.groupby('warehouse_code').agg(
        Tong_Doanh_Thu=('price_total', 'sum'),
        Tong_So_Luong=('product_uom_qty', 'sum'),
        So_Don_Hang=('order_number', 'nunique')
    ).reset_index().sort_values(by='Tong_Doanh_Thu', ascending=False)
    for r in dataframe_to_rows(df_wh, index=False, header=True):
        ws_wh.append(r)

    # Định dạng các sheet
    for ws in wb.worksheets:
        for cell in ws[1]:
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = Alignment(horizontal='center', vertical='center')
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
            for cell in row:
                cell.border = border_thin

    return wb

# --- 3. TIẾN TRÌNH CRONJOB TỰ ĐỘNG CHẠY NGẦM ---
def automated_cron_job():
    try:
        os.makedirs("auto_reports", exist_ok=True)
        # Lấy dữ liệu năm gần nhất
        curr_year = df_sales_raw['year'].max()
        sales_sub = df_sales_raw[df_sales_raw['year'] == curr_year]
        
        # Tính toán dữ liệu nhân viên
        emp_calc = sales_sub.groupby('employee_code').agg(
            Thuc_Dat=('price_total', 'sum'),
            So_Don=('order_number', 'nunique')
        ).reset_index()
        emp_summary = pd.merge(df_emp_meta, emp_calc, on='employee_code', how='left').fillna(0)
        
        # Tồn kho cảnh báo
        df_inv_calc = df_inv_raw.copy()
        df_inv_calc['warning_status'] = np.where(df_inv_calc['sum'] <= 5, "CẦN NHẬP GẤP", "Bình thường")

        wb = generate_excel_report(sales_sub, emp_summary, df_inv_calc)
        report_name = f"auto_reports/Bao_Cao_Tu_Dong_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        wb.save(report_name)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Cronjob: Đã xuất thành công file {report_name}")
    except Exception as e:
        print(f"❌ Lỗi Cronjob: {e}")

@st.cache_resource
def init_background_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.start()
    return scheduler

scheduler = init_background_scheduler()

# --- 4. THANH BỘ LỌC (SIDEBAR) & QUẢN LÝ LỊCH CRON ---
st.sidebar.title("⚙️ CẤU HÌNH & BỘ LỌC")

# Bộ lọc thời gian (Năm)
available_years = sorted(df_sales_raw['year'].unique(), reverse=True)
selected_year = st.sidebar.selectbox("📅 Chọn Năm Phân Tích", available_years, index=0)

# Bộ lọc Kho hàng
warehouses = ["Tất cả"] + list(df_sales_raw['warehouse_code'].dropna().unique())
selected_wh = st.sidebar.selectbox("🏬 Chọn Kho Hàng / Điểm Phân Phối", warehouses)

# Áp dụng bộ lọc
filtered_sales = df_sales_raw[df_sales_raw['year'] == selected_year]
if selected_wh != "Tất cả":
    filtered_sales = filtered_sales[filtered_sales['warehouse_code'] == selected_wh]

# Quản lý Cronjob trực tiếp trên Sidebar
st.sidebar.markdown("---")
st.sidebar.subheader("⏰ LẬP LỊCH XUẤT EXCEL (CRON)")
enable_cron = st.sidebar.toggle("Kích hoạt Cronjob định kỳ", value=False)
cron_minutes = st.sidebar.number_input("Tần suất xuất (phút/lần)", min_value=1, max_value=120, value=10)

job_id = "periodic_excel_exporter"
current_job = scheduler.get_job(job_id)

if enable_cron:
    if not current_job:
        scheduler.add_job(automated_cron_job, 'interval', minutes=cron_minutes, id=job_id)
        st.sidebar.success(f"🟢 Đang chạy: Xuất mỗi {cron_minutes} phút")
    else:
        scheduler.reschedule_job(job_id, trigger='interval', minutes=cron_minutes)
        st.sidebar.info(f"🔵 Đã cập nhật tần suất: {cron_minutes} phút")
else:
    if current_job:
        scheduler.remove_job(job_id)
        st.sidebar.warning("🔴 Đã dừng tiến trình Cronjob")

if st.sidebar.button("⚡ Chạy Xuất File Ngay (Run Now)"):
    automated_cron_job()
    st.sidebar.success("✅ Đã tạo 1 file báo cáo mới trong thư mục `auto_reports/`!")

# --- 5. TÍNH TOÁN & HIỂN THỊ DASHBOARD (VẼ TỰ ĐỘNG) ---
st.title(f"📊 BÁO CÁO DOANH NGHIỆP TỔNG HỢP - NĂM {selected_year}")
st.caption(f"Dữ liệu phân tích thời gian thực | Bộ lọc kho: **{selected_wh}**")

# Xử lý số liệu Tồn kho
df_inv = df_inv_raw.copy()
df_inv['warning_status'] = np.where(df_inv['sum'] <= 5, "⚠️ CẦN NHẬP GẤP", "✅ Đủ hàng")

# Xử lý số liệu Nhân sự & Target
emp_perf = filtered_sales.groupby('employee_code').agg(
    Thuc_Dat=('price_total', 'sum'),
    So_Don=('order_number', 'nunique'),
    San_Luong=('product_uom_qty', 'sum')
).reset_index()
emp_full = pd.merge(df_emp_meta, emp_perf, on='employee_code', how='left').fillna(0)

# Ghép target năm đang chọn
emp_targets_year = df_emp_raw[df_emp_raw['start_date'].dt.year == selected_year].groupby('employee_code')['target'].sum().reset_index()
emp_full = pd.merge(emp_full, emp_targets_year, on='employee_code', how='left').fillna(0)
emp_full['Ty_Le_Dat'] = np.where(emp_full['target'] > 0, (emp_full['Thuc_Dat'] / emp_full['target']) * 100, 0.0)

# --- THẺ KPI ĐẦU TRANG ---
total_rev = filtered_sales['price_total'].sum()
total_orders = filtered_sales['order_number'].nunique()
total_qty = filtered_sales['product_uom_qty'].sum()
total_inv_val = df_inv['inventory_value'].sum()
alert_inv_count = (df_inv['warning_status'] == "⚠️ CẦN NHẬP GẤP").sum()

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
kpi1.metric("Doanh Thu Năm", f"{total_rev:,.0f} VNĐ")
kpi2.metric("Tổng Số Đơn Hàng", f"{total_orders:,} Đơn")
kpi3.metric("Tổng Giá Trị Tồn Kho", f"{total_inv_val:,.0f} VNĐ")
kpi4.metric("Mặt Hàng Cảnh Báo", f"{alert_inv_count:,} Mã sản phẩm", delta=f"-{alert_inv_count} mã cần nhập", delta_color="inverse")

st.markdown("---")

# --- HỆ THỐNG CÁC TAB CHI TIẾT ---
tab_exec, tab_hr, tab_inventory, tab_download = st.tabs([
    "🏢 Executive Dashboard", 
    "👥 Doanh Số & Nhân Sự", 
    "📦 Quản Trị Kho & Cảnh Báo",
    "📥 Tải Báo Cáo Excel Tùy Chỉnh"
])

# --- TAB 1: EXECUTIVE DASHBOARD ---
with tab_exec:
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.subheader("📈 Xu Hướng Doanh Thu Theo Tháng")
        monthly_sales = filtered_sales.groupby('month_year')['price_total'].sum().reset_index()
        st.line_chart(data=monthly_sales, x='month_year', y='price_total')

    with col_c2:
        st.subheader("🏬 Doanh Thu Phân Bổ Theo Kho Hàng")
        top_wh = filtered_sales.groupby('warehouse_code')['price_total'].sum().sort_values(ascending=False).head(8)
        st.bar_chart(top_wh)

    st.subheader("🏆 Top 10 Sản Phẩm Đem Lại Doanh Thu Lớn Nhất")
    prod_sales = filtered_sales.groupby('default_code').agg(
        Doanh_Thu=('price_total', 'sum'),
        So_Luong_Ban=('product_uom_qty', 'sum')
    ).reset_index().sort_values(by='Doanh_Thu', ascending=False).head(10)
    
    # Ghép tên sản phẩm từ kho
    prod_sales = pd.merge(prod_sales, df_inv[['default_code', 'product_name']], on='default_code', how='left')
    st.dataframe(prod_sales[['default_code', 'product_name', 'So_Luong_Ban', 'Doanh_Thu']], use_container_width=True)

# --- TAB 2: HR & SALES ---
with tab_hr:
    col_hr1, col_hr2 = st.columns(2)
    with col_hr1:
        st.subheader("Doanh Thu Theo Văn Phòng / Chi Nhánh Nhân Sự")
        branch_rev = emp_full.groupby('branch_name')['Thuc_Dat'].sum()
        st.bar_chart(branch_rev)

    with col_hr2:
        st.subheader("Top 10 Chuyên Viên Kinh Doanh Xuất Sắc")
        top_sales_agents = emp_full.sort_values(by='Thuc_Dat', ascending=False).head(10)
        st.bar_chart(data=top_sales_agents, x='name', y='Thuc_Dat')

    st.subheader("Bảng Chi Tiết Hiệu Suất Nhân Viên")
    st.dataframe(
        emp_full[['employee_code', 'name', 'branch_name', 'target', 'Thuc_Dat', 'Ty_Le_Dat', 'So_Don']]
        .sort_values(by='Thuc_Dat', ascending=False),
        use_container_width=True
    )

# --- TAB 3: INVENTORY ---
with tab_inventory:
    col_inv1, col_inv2 = st.columns([1, 2])
    with col_inv1:
        st.subheader("Tình Trạng Kho Hàng")
        status_counts = df_inv['warning_status'].value_counts()
        st.dataframe(status_counts, use_container_width=True)
    with col_inv2:
        st.subheader("Top 5 Mặt Hàng Chiếm Giá Trị Kho Lớn Nhất")
        top_val_inv = df_inv.sort_values(by='inventory_value', ascending=False).head(5)
        st.bar_chart(data=top_val_inv, x='product_name', y='inventory_value')

    st.subheader("⚠️ Danh Sách Mặt Hàng Cần Nhập Thêm (Tồn Kho ≤ 5)")
    st.dataframe(
        df_inv[df_inv['sum'] <= 5][['default_code', 'product_name', 'sum', 'standard_price', 'inventory_value', 'warning_status']],
        use_container_width=True
    )

# --- TAB 4: TẢI BÁO CÁO EXCEL TRỰC TIẾP ---
with tab_download:
    st.subheader("Tải Về File Báo Cáo Excel Đã Định Dạng Chuẩn Doanh Nghiệp")
    st.write("File xuất ra bao gồm 3 Sheet: *Hiệu suất nhân sự*, *Quản lý tồn kho*, và *Tổng hợp doanh thu theo kho*.")
    
    output_wb = generate_excel_report(filtered_sales, emp_full, df_inv)
    buffer = io.BytesIO()
    output_wb.save(buffer)
    
    st.download_button(
        label="📥 Bấm để tải file Excel báo cáo ngay",
        data=buffer.getvalue(),
        file_name=f"Bao_Cao_Kinh_Doanh_{selected_year}_{selected_wh}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )