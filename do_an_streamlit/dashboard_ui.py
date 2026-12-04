"""Shared presentation helpers. No business rules or source mutations here."""
import altair as alt
import pandas as pd
import streamlit as st

BLUE = '#3978b5'
TEAL = '#4d9379'
STATUS_COLORS = {'Đạt':'#16805d', 'Chưa đạt':'#dc4755', 'Chưa giao chỉ tiêu':'#94a3b8', 'Kỳ chồng lặp':'#d97706', 'Đủ tồn':'#16805d', 'Dưới ngưỡng':'#d97706', 'Tồn âm':'#dc4755'}
LABELS = {'order_number':'Mã đơn', 'date_order':'Ngày bán', 'employee_code':'Mã nhân viên', 'warehouse_code':'Mã kho', 'default_code':'Mã sản phẩm', 'product_uom_qty':'Số lượng', 'price_unit':'Đơn giá', 'price_total':'Thành tiền', 'thang':'Tháng', 'doanh_so':'Doanh số', 'so_luong':'Số lượng', 'so_don':'Số đơn', 'name':'Nhân viên', 'branch_name':'Chi nhánh', 'target':'Chỉ tiêu', 'start_date':'Từ ngày', 'end_date':'Đến ngày', 'ty_le':'Tỷ lệ KPI', 'trang_thai':'Trạng thái', 'product_name':'Tên sản phẩm', 'ton_kho':'Tồn kho', 'gia_von':'Giá vốn', 'gia_tri_ton_tham_khao':'Giá trị tồn tham khảo', 'dong_excel':'Dòng Excel', 'loi':'Lỗi dữ liệu'}
NUMERIC = {'product_uom_qty','price_unit','price_total','doanh_so','so_luong','so_don','target','ton_kho','gia_von','gia_tri_ton_tham_khao','dong_excel'}


def style():
    # Keep the default Streamlit layout; only adjust spacing and metric cards.
    st.markdown('''<style>
    .block-container {
        padding-top: 4.5rem;
        padding-bottom: 2rem;
        max-width: 1450px;
    }
    [data-testid="stSidebar"] {border-right: 1px solid #e4e7eb;}
    [data-testid="stMetric"] {
        border: 1px solid #e0e4e9;
        border-radius: 6px;
        padding: 12px 14px;
        min-height: 90px;
    }
    [data-testid="stMetricValue"] {font-size: clamp(1.2rem, 2vw, 1.75rem);}
    @media (max-width: 640px) {
        .block-container {padding-top: 4.5rem; padding-left: 1rem; padding-right: 1rem;}
    }
    </style>''', unsafe_allow_html=True)


def heading(page, description):
    st.title(page)
    st.caption(description)


def number_text(value, decimals=0):
    return f'{value:,.{decimals}f}'.translate(str.maketrans(',.', '.,'))


def compact(value):
    value = float(value)
    for scale, suffix in [(1e12,'nghìn tỷ'),(1e9,'tỷ'),(1e6,'triệu'),(1e3,'nghìn')]:
        if abs(value) >= scale:
            return f'{number_text(value/scale, 2)} {suffix}'
    return number_text(value, 0 if value.is_integer() else 2)


def metric(col, label, value, abbreviated=False, help=None):
    exact = number_text(value, 2).rstrip('0').rstrip(',') if float(value) % 1 else number_text(value)
    col.metric(label, compact(value) if abbreviated else exact, help=(f'Giá trị đầy đủ: {exact}. ' if abbreviated else '') + (help or '') or None)


def table(frame, height=360, extra=None):
    config = {k: v for k,v in LABELS.items() if k in frame.columns}
    config.update({k: st.column_config.NumberColumn(LABELS.get(k,k), format=None) for k in NUMERIC.intersection(frame.columns)})
    for k in {'start_date','end_date'}.intersection(frame.columns):
        config[k] = st.column_config.DateColumn(LABELS[k], format='DD/MM/YYYY')
    if 'date_order' in frame:
        config['date_order'] = st.column_config.DatetimeColumn('Ngày bán',format='DD/MM/YYYY HH:mm')
    if 'ty_le' in frame:
        frame = frame.copy()
        frame['ty_le'] = frame['ty_le'] * 100
        config['ty_le'] = st.column_config.NumberColumn('Tỷ lệ KPI (%)', format='%.2f')
    config.update(extra or {})
    st.dataframe(frame, column_config=config, hide_index=True, use_container_width=True, height=height)


def trend(monthly):
    if monthly.empty: return
    data = monthly.assign(month_date=pd.to_datetime(monthly.thang + '-01'))
    base = alt.Chart(data).encode(x=alt.X('month_date:T', title=None, axis=alt.Axis(format='%m/%Y', labelOverlap=True)), y=alt.Y('doanh_so:Q',title='Doanh số',axis=alt.Axis(format='~s')), tooltip=[alt.Tooltip('month_date:T',title='Tháng',format='%m/%Y'),alt.Tooltip('doanh_so:Q',title='Doanh số',format=',.2f'),alt.Tooltip('so_luong:Q',title='Số lượng',format=',.2f')])
    chart = base.mark_line(color=BLUE, strokeWidth=2, point=True).properties(height=260)
    st.altair_chart(chart, use_container_width=True)


def ranking(frame, key, value='doanh_so', color=BLUE, limit=10):
    data = frame.nlargest(limit,value)[[key,value]].copy()
    if data.empty:
        st.info('Không có dữ liệu để hiển thị.')
        return
    data[key] = data[key].astype(str).replace('', '(Chưa có mã)')
    chart = alt.Chart(data).mark_bar(color=color).encode(y=alt.Y(f'{key}:N',sort='-x',title=None,axis=alt.Axis(labelLimit=180)),x=alt.X(f'{value}:Q',title=None,axis=alt.Axis(format='~s')),tooltip=[alt.Tooltip(f'{key}:N',title=LABELS.get(key,key)),alt.Tooltip(f'{value}:Q',title=LABELS.get(value,value),format=',.2f')]).properties(height=max(160,len(data)*29))
    st.altair_chart(chart,use_container_width=True)


def statuses(frame, order):
    counts = frame.trang_thai.value_counts().reindex(order,fill_value=0).rename_axis('status').reset_index(name='count')
    chart = alt.Chart(counts).mark_bar().encode(y=alt.Y('status:N',sort=order,title=None,axis=alt.Axis(labelLimit=180)),x=alt.X('count:Q',title='Số dòng / kỳ',axis=alt.Axis(tickMinStep=1)),color=alt.Color('status:N',scale=alt.Scale(domain=order,range=[STATUS_COLORS[s] for s in order]),legend=None),tooltip=[alt.Tooltip('status:N',title='Trạng thái'),alt.Tooltip('count:Q',title='Số lượng',format=',d')]).properties(height=max(125,len(order)*40))
    st.altair_chart(chart,use_container_width=True)
