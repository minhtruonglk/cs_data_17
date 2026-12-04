"""Worker độc lập. Khóa hệ điều hành ngăn hai worker chạy cùng thư mục."""
import os
import threading
import time
from pathlib import Path
from scheduling import Store
from report_job import build_report

class WorkerLock:
    def __init__(self,path): self.path=Path(path)
    def __enter__(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.file=open(self.path,'a+b')
        if self.path.stat().st_size == 0:
            self.file.write(b'0'); self.file.flush()
        self.file.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.file.close()
            raise RuntimeError('Đã có worker chạy trong thư mục này')
        return self
    def __exit__(self,*args): self.file.close()

def run(root=None):
    root=Path(root or Path(__file__).parent)
    store=Store(root)
    with WorkerLock(root/'runtime'/'worker.lock'):
        store.recover()
        stop=threading.Event()
        def pulse():
            while not stop.is_set():
                store.heartbeat(os.getpid())
                stop.wait(10)
        heartbeat=threading.Thread(target=pulse,daemon=True)
        heartbeat.start()
        print('Worker đã chạy. Lịch lấy từ giao diện, múi giờ Việt Nam.',flush=True)
        try:
            while True:
                store.schedule_due()
                job=store.claim()
                if job:
                    try:
                        import json
                        # Tác vụ bù dùng kỳ tương ứng mốc lịch gốc, không phải ngày khởi động lại.
                        from datetime import datetime
                        moment=datetime.fromisoformat(job['slot'] or job['created'])
                        output=build_report(root,json.loads(job['config']),job['id'],moment)
                        store.finish(job['id'],output=output)
                    except Exception as exc:
                        store.finish(job['id'],error=str(exc))
                else: time.sleep(5)
        finally:
            stop.set()
            with store.connect() as db: db.execute('DELETE FROM worker WHERE id=1')

if __name__=='__main__': run()
