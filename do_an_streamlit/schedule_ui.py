from datetime import datetime,time
from pathlib import Path
import pandas as pd
import streamlit as st
from scheduling import Store,TZ

FREQUENCIES={'Hằng ngày':'daily','Hằng tuần':'weekly','Hằng tháng':'monthly'}
PERIODS={'Hôm qua':'yesterday','Tháng hiện tại đến ngày chạy':'current_month','Tháng trước':'previous_month','Toàn bộ dữ liệu':'all'}
DAYS=['Thứ hai','Thứ ba','Thứ tư','Thứ năm','Thứ sáu','Thứ bảy','Chủ nhật']
LABELS={'queued':'Đang chờ','running':'Đang chạy','success':'Thành công','failed':'Thất bại'}


def local_time(value):
    if not value: return '—'
    return datetime.fromisoformat(value).astimezone(TZ).strftime('%d/%m/%Y %H:%M')


def render(root, page):
    store=Store(root)
    config=store.settings()
    alive=store.worker_alive()
    if alive: st.success('Lịch tự động: đang hoạt động.')
    else: st.warning('Worker chưa chạy. Khởi động bằng python run.py để sử dụng lịch tự động.')
    if page=='Thiết lập lịch':
        st.caption('Thiết lập giờ Việt Nam (Asia/Ho_Chi_Minh). Lịch chạy độc lập với trình duyệt.')
        left,right=st.columns([3,2])
        with left:
            with st.container(border=True):
                st.subheader('Cài đặt lịch báo cáo')
                with st.form('schedule_settings'):
                    enabled=st.checkbox('Bật lịch tự động',value=config['enabled'])
                    a,b=st.columns(2)
                    frequency=a.selectbox('Tần suất',list(FREQUENCIES),index=list(FREQUENCIES.values()).index(config['frequency']))
                    run_time=b.time_input('Giờ chạy',value=time(config['hour'],config['minute']),step=60)
                    a,b=st.columns(2)
                    weekday=a.selectbox('Ngày trong tuần (lịch tuần)',DAYS,index=config['weekday'])
                    monthday=b.number_input('Ngày trong tháng (lịch tháng)',min_value=1,max_value=31,value=config['monthday'])
                    st.caption('Nếu tháng không có ngày đã chọn, chạy vào ngày cuối tháng.')
                    period=st.selectbox('Dữ liệu đưa vào báo cáo',list(PERIODS),index=list(PERIODS.values()).index(config['period']))
                    threshold=st.number_input('Ngưỡng cảnh báo tồn tối thiểu',min_value=0.,value=float(config['threshold']))
                    if st.form_submit_button('Lưu thiết lập',type='primary',use_container_width=True):
                        config=store.save({'enabled':enabled,'frequency':FREQUENCIES[frequency],'hour':run_time.hour,'minute':run_time.minute,'weekday':DAYS.index(weekday),'monthday':int(monthday),'period':PERIODS[period],'threshold':threshold})
                        st.success('Đã lưu. Thay đổi lịch được áp dụng cho các tác vụ được xếp sau thời điểm lưu.')
        with right:
            with st.container(border=True):
                st.subheader('Lịch đã lưu')
                st.markdown('**Đang bật**' if config['enabled'] else '**Đang tắt**')
                st.caption('Lần chạy tiếp theo (giờ Việt Nam)')
                st.markdown(f"### {local_time(config['next_run'])}")
                st.caption('Báo cáo tự động không dùng bộ lọc tạm thời của dashboard.')
                if st.button('Chạy ngay với thiết lập đã lưu',disabled=not alive,use_container_width=True):
                    try:
                        job_id=store.enqueue()
                        st.success(f'Đã xếp tác vụ #{job_id}. Mở Lịch sử báo cáo để kiểm tra.')
                    except ValueError as exc: st.warning(str(exc))
        with st.container(border=True):
            st.subheader('File dữ liệu nguồn')
            rows=[]
            for kind in ['sales','employee','inventory']:
                path=Path(root)/'data'/f'{kind}_data.xlsx'
                rows.append({'File':path.name,'Trạng thái':'Có sẵn' if path.exists() else 'Thiếu file','Dung lượng MB':round(path.stat().st_size/1024**2,2) if path.exists() else None,'Cập nhật (giờ VN)':datetime.fromtimestamp(path.stat().st_mtime,TZ).strftime('%d/%m/%Y %H:%M') if path.exists() else ''})
            st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
            st.caption('Cập nhật bằng cách thay file trong thư mục data khi không có tác vụ đang chạy. Báo cáo đọc lại khi file nguồn thay đổi.')
    else:
        st.button('Làm mới lịch sử')
        jobs=store.history()
        if not jobs:
            st.info('Chưa có báo cáo. Vào Thiết lập lịch để lưu lịch hoặc Chạy ngay.')
            return
        cols=st.columns(4)
        for col,(status,label) in zip(cols,LABELS.items()):
            col.metric(label,sum(j['status']==status for j in jobs))
        st.caption('Thống kê trên tối đa 100 tác vụ gần nhất.')
        with st.container(border=True):
            st.subheader('Danh sách tác vụ')
            selected_status=st.multiselect('Lọc trạng thái',list(LABELS.values()))
            visible=[j for j in jobs if not selected_status or LABELS[j['status']] in selected_status]
            columns=['Mã','Loại','Mốc lịch (VN)','Trạng thái','Bắt đầu (VN)','Kết thúc (VN)','File','Lỗi']
            summary=pd.DataFrame([{'Mã':j['id'],'Loại':'Theo lịch' if j['slot'] else 'Chạy ngay','Mốc lịch (VN)':local_time(j['slot']),'Trạng thái':LABELS[j['status']],'Bắt đầu (VN)':local_time(j['started']),'Kết thúc (VN)':local_time(j['finished']),'File':j['output'],'Lỗi':j['error']} for j in visible],columns=columns)
            st.dataframe(summary,use_container_width=True,hide_index=True)
        done=[j for j in jobs if j['status']=='success' and j['output']]
        if done:
            with st.container(border=True):
                st.subheader('Tải báo cáo đã hoàn thành')
                selected=st.selectbox('Chọn báo cáo để tải',done,format_func=lambda j:f"#{j['id']} · {j['output']}")
                folder=(Path(root)/'reports').resolve()
                path=(folder/selected['output']).resolve()
                if path.parent==folder and path.is_file():
                    st.download_button('Tải báo cáo Excel',path.read_bytes(),path.name,mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
                else: st.warning('File báo cáo đã bị di chuyển hoặc xóa khỏi thư mục reports.')
        st.caption('File lưu trong reports. Máy phải bật và worker phải chạy; đóng tab trình duyệt không làm dừng lịch. Tác vụ lỗi không tự thử lại, hãy sửa nguồn rồi Chạy ngay.')
