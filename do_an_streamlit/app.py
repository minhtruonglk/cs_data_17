from pathlib import Path
from datetime import timedelta
import pandas as pd
import streamlit as st
from analytics import sales_report, kpi_report, inventory_report, export_excel
from data_cache import load_source
from schedule_ui import render as render_schedule
from dashboard_ui import style, heading, metric, table, trend, ranking, statuses, BLUE, TEAL

st.set_page_config(page_title='Báo cáo kinh doanh', page_icon='📊', layout='wide', initial_sidebar_state='expanded')
style()
ROOT = Path(__file__).parent
KINDS = {'sales':'Bán hàng','employee':'Nhân viên / KPI','inventory':'Tồn kho'}
PAGES = ['Tổng quan', 'Bán hàng', 'KPI nhân viên', 'Tồn kho', 'Kiểm tra dữ liệu',
         'Xuất báo cáo', 'Thiết lập lịch', 'Lịch sử báo cáo', 'Giới thiệu']
DESCRIPTIONS = {
    'Tổng quan':'Tổng hợp số liệu bán hàng và tồn kho.',
    'Bán hàng':'Thống kê doanh số theo tháng, kho và sản phẩm.',
    'KPI nhân viên':'So sánh doanh số thực tế với chỉ tiêu của nhân viên.',
    'Tồn kho':'Thống kê số lượng tồn và cảnh báo hàng dưới ngưỡng.',
    'Kiểm tra dữ liệu':'Kiểm tra dữ liệu trong các file Excel nguồn.',
    'Xuất báo cáo':'Tạo báo cáo Excel từ bộ lọc đang áp dụng.',
    'Thiết lập lịch':'Quản lý lịch tạo báo cáo tự động và nguồn dữ liệu.',
    'Lịch sử báo cáo':'Theo dõi các tác vụ và tải báo cáo đã hoàn thành.',
    'Giới thiệu':'Thông tin về đồ án và cách tính các chỉ tiêu.'}

# Only small derived tables are cached by Streamlit. Large validated source
# frames live in one process-local cache, shared on disk with the worker.
@st.cache_data(show_spinner=False, max_entries=12)
def source_options(source_sig, _sales):
    return (_sales.date_order.min().date(), _sales.date_order.max().date(),
            sorted(_sales.warehouse_code.unique().tolist()),
            sorted(_sales.employee_code.unique().tolist()))


@st.cache_data(show_spinner=False, max_entries=12)
def sales_summary(source_sig, start, end, warehouses, employees, _filtered):
    return ((_filtered.price_total.sum(), _filtered.order_number.nunique(),
             _filtered.product_uom_qty.sum(), _filtered.default_code.nunique()),
            sales_report(_filtered))


@st.cache_data(show_spinner=False, max_entries=12)
def kpi_summary(sales_sig, employee_sig, start, end, employees, _sales, _emp):
    return kpi_report(_sales, _emp, start, end)


# Key changes when source files change or when the exact filter changes.
def sales_result(frame):
    return sales_summary(signatures['sales'],start,end,tuple(sorted(warehouses)),
                         tuple(sorted(employees)),frame)


def kpi_result(frame, emp):
    return kpi_summary(signatures['sales'],signatures['employee'],start,end,
                       tuple(sorted(employees)),frame,emp)

with st.sidebar:
    st.header('Báo cáo kinh doanh')
    st.caption('Đồ án tổng hợp báo cáo tự động')
    page = st.radio('Chức năng', PAGES, key='navigation')
    st.divider()

heading(page, DESCRIPTIONS[page])
if page in ['Thiết lập lịch','Lịch sử báo cáo']:
    st.sidebar.caption('Múi giờ: Việt Nam')
    render_schedule(ROOT,page)
    st.stop()
if page == 'Giới thiệu':
    with st.container(border=True):
        st.subheader('Tự động tổng hợp báo cáo kinh doanh')
        st.markdown('Đọc ba file Excel có sẵn → kiểm tra → tổng hợp → xuất báo cáo, thủ công hoặc theo lịch thiết lập trên giao diện.')
        st.markdown('''- Bán hàng: tổng `price_total` được gọi là **doanh số theo file**, chưa khẳng định có/không gồm thuế.
- KPI: giả định `target` là chỉ tiêu doanh số cùng đơn vị tiền với `price_total`. Chỉ tính kỳ đầy đủ trong khoảng ngày chọn. Không chia chỉ tiêu theo số ngày.
- Tồn kho: ảnh chụp độc lập, không bị lọc theo ngày bán, kho bán hoặc nhân viên. Giá trị tồn chỉ mang tính tham khảo, không dùng để tính lợi nhuận lịch sử.
- Không tự loại dòng bán giống nhau vì chưa có mã dòng đơn hàng. Dòng không hợp lệ bị loại khỏi phép tính và xuất riêng để đối chiếu.
- Dữ liệu được xử lý tại máy chạy ứng dụng. Chỉ đưa lên máy chủ được phép lưu dữ liệu doanh nghiệp.''')
    st.stop()

loaded, rejected, notes, signatures = {}, {}, {}, {}
required = {'Tổng quan':('sales','inventory'), 'Bán hàng':('sales',),
            'KPI nhân viên':('sales','employee'), 'Tồn kho':('inventory',),
            'Kiểm tra dữ liệu':tuple(KINDS), 'Xuất báo cáo':tuple(KINDS)}[page]
with st.spinner('Đang đọc dữ liệu...'):
    for kind in required:
        path = ROOT/'data'/f'{kind}_data.xlsx'
        try:
            data, sig = load_source(path, kind)
            loaded[kind], rejected[kind], notes[kind] = data
            signatures[kind] = sig
        except FileNotFoundError:
            st.error(f'Thiếu file: {path.name}')
        except Exception as exc:
            st.error(f'{KINDS[kind]}: {exc}')
if not loaded:
    st.info('Đặt ba file Excel vào thư mục data theo hướng dẫn README.md.')
    st.stop()

sales = loaded.get('sales')
filtered = kpi_sales = sales
start = end = None
warehouses, employees = [], []

# Separate persistent keys from widget keys, so navigation does not discard filters.
def remember(key):
    st.session_state[f'saved_{key}'] = st.session_state[key]


def set_dates(start_date, end_date):
    value = (start_date,end_date)
    st.session_state['saved_filter_dates'] = value
    st.session_state['filter_dates'] = value


def reset_filters(min_date,max_date):
    set_dates(min_date,max_date)
    for key in ['filter_warehouses','filter_employees']:
        st.session_state[key] = []
        st.session_state[f'saved_{key}'] = []


if page in ['Tổng quan','Bán hàng','KPI nhân viên','Xuất báo cáo'] and sales is not None and not sales.empty:
    min_date,max_date,warehouse_options,employee_options = source_options(signatures['sales'],sales)
    saved = st.session_state.get('saved_filter_dates',(min_date,max_date))
    if len(saved) > 2 or any(not min_date <= d <= max_date for d in saved) or (len(saved) == 2 and saved[0] > saved[1]):
        saved = (min_date,max_date)
    if ('filter_dates' in st.session_state and st.session_state['filter_dates'] != saved) or ('filter_dates' not in st.session_state and saved != (min_date,max_date)):
        st.session_state['filter_dates'] = saved
    for key,options in [('filter_warehouses',warehouse_options),('filter_employees',employee_options)]:
        selected = [x for x in st.session_state.get(f'saved_{key}',[]) if x in options]
        if key not in st.session_state or st.session_state[key] != selected:
            st.session_state[key] = selected
    with st.sidebar:
        st.subheader('Bộ lọc báo cáo')
        st.caption('Chọn thời gian và phạm vi báo cáo.')
        p1,p2 = st.columns(2)
        p1.button('30 ngày cuối',on_click=set_dates,args=(max(min_date,max_date-timedelta(days=29)),max_date),use_container_width=True)
        p2.button('Toàn kỳ',on_click=set_dates,args=(min_date,max_date),use_container_width=True)
        dates = st.date_input('Khoảng ngày bán / kỳ KPI',value=(min_date,max_date),min_value=min_date,max_value=max_date,key='filter_dates',format='DD/MM/YYYY',on_change=remember,args=('filter_dates',))
        # Keep partial selections until the second date is chosen.
        if page != 'KPI nhân viên':
            warehouses = st.multiselect('Kho bán hàng',warehouse_options,key='filter_warehouses',format_func=lambda x:x or '(Chưa có mã)',on_change=remember,args=('filter_warehouses',))
        else:
            st.caption('KPI sử dụng doanh số toàn bộ kho.')
        employees = st.multiselect('Mã nhân viên',employee_options,key='filter_employees',format_func=lambda x:x or '(Chưa có mã)',on_change=remember,args=('filter_employees',))
        st.button('Đặt lại bộ lọc',on_click=reset_filters,args=(min_date,max_date),use_container_width=True)
    if len(dates) != 2:
        st.info('Chọn đủ ngày bắt đầu và kết thúc.')
        st.stop()
    start,end = dates
    # Avoid copying 895k rows for the default full-period selection.
    mask = None
    if (start,end) != (min_date,max_date):
        mask = (sales.date_order >= pd.Timestamp(start)) & (sales.date_order < pd.Timestamp(end)+pd.Timedelta(days=1))
    if employees:
        employee_mask = sales.employee_code.isin(employees)
        mask = employee_mask if mask is None else mask & employee_mask
    if page in ['KPI nhân viên','Xuất báo cáo'] or not warehouses:
        kpi_sales = sales if mask is None else sales.loc[mask]
    if warehouses:
        warehouse_mask = sales.warehouse_code.isin(warehouses)
        filtered = sales.loc[warehouse_mask if mask is None else mask & warehouse_mask]
    else:
        filtered = kpi_sales
    scope = f'{len(warehouses)} kho' if warehouses else 'Tất cả kho'
    staff = f'{len(employees)} nhân viên' if employees else 'Tất cả nhân viên'
    st.caption(f'Từ {start:%d/%m/%Y} đến {end:%d/%m/%Y} | {scope} | {staff}')
with st.sidebar:
    st.divider()
    st.caption(f'File dữ liệu đã đọc: {len(loaded)}/{len(required)}')

if page in ['Tổng quan','Bán hàng']:
    if filtered is None or filtered.empty:
        st.info('Chưa có dữ liệu bán hàng hợp lệ trong bộ lọc.')
    else:
        a,b,c,d = st.columns(4)
        totals,(monthly,wh,prod) = sales_result(filtered)
        metric(a,'Tổng doanh số',totals[0],True,help='Tổng price_total trong file nguồn; giữ nguyên dấu âm.')
        metric(b,'Số đơn hàng',totals[1],help='Đếm mã đơn hàng không trùng.')
        metric(c,'Số lượng bán ròng',totals[2],True)
        metric(d,'Số mã sản phẩm',totals[3])
        st.caption('Doanh số lấy từ cột price_total, chưa xác định thuế, đơn vị tiền hoặc trạng thái đơn.')
        st.subheader('Doanh số theo tháng')
        trend(monthly)
        left,right = st.columns(2)
        with left:
            st.markdown('**10 kho có doanh số cao nhất**')
            ranking(wh,'warehouse_code',color=BLUE)
        with right:
            st.markdown('**10 sản phẩm có doanh số cao nhất**')
            ranking(prod,'default_code',color=TEAL)
        if page == 'Bán hàng':
            st.subheader('Phân tích chi tiết')
            tab1,tab2,tab3,tab4 = st.tabs(['Theo tháng','Theo kho','Theo sản phẩm','Dòng đơn hàng'])
            with tab1: table(monthly)
            with tab2: table(wh.sort_values('doanh_so',ascending=False))
            with tab3:
                query=st.text_input('Tìm mã sản phẩm',key='sales_product_search')
                rows=prod[prod.default_code.str.contains(query,case=False,regex=False)] if query else prod
                table(rows)
            with tab4:
                query=st.text_input('Tìm mã đơn hàng hoặc mã sản phẩm',key='sales_line_search')
                rows=filtered
                if query: rows=rows[rows.order_number.str.contains(query,case=False,regex=False)|rows.default_code.str.contains(query,case=False,regex=False)]
                st.caption(f'Hiển thị tối đa 1.000 / {len(rows):,} dòng phù hợp.')
                table(rows.head(1000),height=420)
    if page == 'Tổng quan':
        st.divider()
        st.subheader('Tổng quan tồn kho')
        st.caption('Số liệu tồn kho không phụ thuộc kỳ bán hàng. Ngưỡng cảnh báo mặc định: 5.')
        if 'inventory' in loaded:
            inv=inventory_report(loaded['inventory'],5)
            a,b,c=st.columns(3)
            metric(a,'Số mã tồn kho',len(inv))
            metric(b,'Giá trị tồn tham khảo',inv.gia_tri_ton_tham_khao.sum(),True)
            metric(c,'Sản phẩm cần chú ý',int(inv.trang_thai.ne('Đủ tồn').sum()))
            statuses(inv,['Đủ tồn','Dưới ngưỡng','Tồn âm'])
        else: st.info('Chưa có nguồn tồn kho hợp lệ.')

elif page == 'KPI nhân viên':
    st.caption('Chỉ xét kỳ nằm trọn khoảng ngày đã chọn. Target được giả định cùng đơn vị với doanh số. Không lọc theo kho.')
    if sales is None or start is None or 'employee' not in loaded:
        st.info('Cần file bán hàng và nhân viên có dữ liệu hợp lệ.')
    else:
        emp=loaded['employee']
        if employees: emp=emp[emp.employee_code.isin(employees)]
        kpi=kpi_result(kpi_sales,emp)
        if kpi.empty:
            st.info('Không có kỳ KPI đầy đủ trong khoảng ngày. Hãy chọn từ đầu tháng đến cuối tháng.')
        else:
            a,b,c,d=st.columns(4)
            metric(a,'Số kỳ nhân viên',len(kpi))
            metric(b,'Số kỳ đạt',int(kpi.trang_thai.eq('Đạt').sum()))
            metric(c,'Số kỳ chưa đạt',int(kpi.trang_thai.eq('Chưa đạt').sum()))
            metric(d,'Kỳ chồng lặp',int(kpi.trang_thai.eq('Kỳ chồng lặp').sum()))
            st.subheader('Kết quả KPI')
            statuses(kpi,['Đạt','Chưa đạt','Chưa giao chỉ tiêu','Kỳ chồng lặp'])
            if kpi.trang_thai.eq('Kỳ chồng lặp').any(): st.warning('Có kỳ KPI chồng lặp: không tính tỷ lệ, cần sửa nguồn trước khi đánh giá.')
            st.subheader('Chi tiết chỉ tiêu nhân viên')
            a,b,c=st.columns([2,1,1])
            query=a.text_input('Tìm tên hoặc mã nhân viên')
            branches=b.multiselect('Chi nhánh',sorted(kpi.branch_name.unique().tolist()),format_func=lambda x:x or '(Chưa có tên)')
            selected=c.multiselect('Trạng thái',kpi.trang_thai.unique().tolist())
            rows=kpi
            if query: rows=rows[rows.name.str.contains(query,case=False,regex=False)|rows.employee_code.str.contains(query,case=False,regex=False)]
            if branches: rows=rows[rows.branch_name.isin(branches)]
            if selected: rows=rows[rows.trang_thai.isin(selected)]
            st.caption(f'Hiển thị {len(rows):,} / {len(kpi):,} kỳ. Các thẻ và biểu đồ phản ánh toàn bộ kỳ đã tính trước bộ lọc bảng.')
            table(rows,height=430)

elif page == 'Tồn kho':
    st.caption('Tồn kho được lấy trực tiếp từ file nguồn, không phụ thuộc bộ lọc bán hàng.')
    if 'inventory' not in loaded:
        st.info('Cần file tồn kho hợp lệ.')
    else:
        with st.container(border=True):
            a,b=st.columns(2)
            a.date_input('Ngày chốt tồn (khai báo, file không có ngày)',value=None,key='snapshot',format='DD/MM/YYYY')
            threshold=b.number_input('Ngưỡng tồn tối thiểu chung',min_value=0.,value=5.)
        inv=inventory_report(loaded['inventory'],threshold)
        a,b,c,d=st.columns(4)
        metric(a,'Số mã sản phẩm',len(inv))
        metric(b,'Giá trị tồn tham khảo',inv.gia_tri_ton_tham_khao.sum(),True)
        metric(c,'Số mã dưới ngưỡng',int(inv.trang_thai.eq('Dưới ngưỡng').sum()))
        metric(d,'Số mã tồn âm',int(inv.trang_thai.eq('Tồn âm').sum()))
        a,b=st.columns(2)
        with a:
            st.subheader('Trạng thái tồn kho')
            statuses(inv,['Đủ tồn','Dưới ngưỡng','Tồn âm'])
        with b:
            st.markdown('**10 mã có giá trị tồn cao nhất**')
            ranking(inv,'default_code','gia_tri_ton_tham_khao',TEAL)
        st.subheader('Chi tiết hàng tồn')
        a,b=st.columns([2,1])
        search=a.text_input('Tìm mã hoặc tên sản phẩm')
        selected=b.multiselect('Trạng thái tồn',['Đủ tồn','Dưới ngưỡng','Tồn âm'])
        only=st.checkbox('Chỉ hiện hàng cần chú ý')
        rows=inv
        if search: rows=rows[rows.default_code.str.contains(search,case=False,regex=False)|rows.product_name.str.contains(search,case=False,regex=False)]
        if selected: rows=rows[rows.trang_thai.isin(selected)]
        if only: rows=rows[rows.trang_thai.ne('Đủ tồn')]
        st.caption(f'Hiển thị {len(rows):,} / {len(inv):,} mã. Thẻ tổng hợp không thay đổi theo bộ lọc bảng.')
        table(rows,height=430)

elif page == 'Kiểm tra dữ liệu':
    a,b,c=st.columns(3)
    metric(a,'Nguồn đọc thành công',len(loaded))
    metric(b,'Tổng dòng sau chuẩn hóa',sum(len(f) for f in loaded.values()))
    metric(c,'Dòng lỗi bị loại',sum(len(f) for f in rejected.values()))
    for kind,frame in loaded.items():
        with st.container(border=True):
            st.subheader(KINDS[kind])
            a,b=st.columns(2)
            metric(a,'Dòng hợp lệ',len(frame))
            metric(b,'Dòng lỗi',len(rejected[kind]))
            for note in notes[kind]: st.warning(note)
            if kind=='sales': st.caption(f'Thiếu mã nhân viên: {int(frame.employee_code.eq("").sum()):,}; thiếu kho: {int(frame.warehouse_code.eq("").sum()):,}. Các dòng này vẫn tính vào tổng bán hàng.')
            if not rejected[kind].empty:
                table(rejected[kind].head(500),height=250)
                st.download_button('Tải toàn bộ dòng lỗi CSV',rejected[kind].to_csv(index=False).encode('utf-8-sig'),f'{kind}_errors.csv',key=f'err_{kind}',mime='text/csv')

elif page == 'Xuất báo cáo':
    st.caption('Tồn kho độc lập với bộ lọc bán hàng; KPI dùng toàn bộ kho của nhân viên.')
    with st.container(border=True):
        a,b=st.columns(2)
        threshold=a.number_input('Ngưỡng tồn dùng trong báo cáo',min_value=0.,value=5.)
        snapshot=b.date_input('Ngày chốt tồn khai báo',value=None,format='DD/MM/YYYY')
        st.markdown('**Nội dung:** Doanh số tháng, doanh số kho, sản phẩm, KPI, tồn kho và thông tin bộ lọc (nếu có nguồn tương ứng).')
        signature=(tuple(sorted(signatures.items())),start,end,tuple(warehouses),tuple(employees),threshold,snapshot)
        if st.session_state.get('export_signature') != signature:
            st.session_state.pop('export_bytes',None)
            st.session_state.pop('export_signature',None)
        if st.button('Tạo báo cáo Excel',type='primary',use_container_width=True):
            with st.spinner('Đang tổng hợp và tạo Excel...'):
                tables={}
                if filtered is not None and start is not None:
                    _,(m,w,p)=sales_result(filtered)
                    tables.update({'Doanh_so_thang':m,'Doanh_so_kho':w,'San_pham':p})
                    if 'employee' in loaded:
                        emp=loaded['employee']
                        if employees: emp=emp[emp.employee_code.isin(employees)]
                        tables['KPI']=kpi_result(kpi_sales,emp)
                if 'inventory' in loaded: tables['Ton_kho']=inventory_report(loaded['inventory'],threshold)
                tables['Thong_tin']=pd.DataFrame({'Noi_dung':['Tu_ngay','Den_ngay','Kho_ban_hang','Nhan_vien','Ngay_chot_ton_khai_bao','Nguong_ton','Doanh_so','KPI','Ton_kho'],'Gia_tri':[str(start),str(end),', '.join(warehouses),', '.join(employees),str(snapshot),str(threshold),'Tong price_total; chua xac nhan thue va don vi tien','Target cung don vi doanh so; ky day du; tat ca kho','Anh chup; gia tri tham khao; khong tinh loi nhuan']})
                st.session_state['export_bytes']=export_excel(tables)
                st.session_state['export_signature']=signature
        if 'export_bytes' in st.session_state:
            st.success('Đã tạo báo cáo Excel.')
            st.download_button('Tải báo cáo Excel',st.session_state['export_bytes'],'Bao_cao_kinh_doanh.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
