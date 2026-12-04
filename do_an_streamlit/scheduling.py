"""Lịch lưu SQLite; tất cả thời điểm lịch dùng Asia/Ho_Chi_Minh."""
import calendar
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Asia/Ho_Chi_Minh')
DEFAULT = {'enabled':False,'frequency':'daily','hour':7,'minute':0,'weekday':0,'monthday':1,'period':'previous_month','threshold':5.0,'next_run':None}

def now_local():
    return datetime.now(TZ)

def next_due(config, after):
    after = after.astimezone(TZ)
    for offset in range(370):
        day = (after + timedelta(days=offset)).date()
        match = config['frequency']=='daily'
        if config['frequency']=='weekly': match = day.weekday()==config['weekday']
        if config['frequency']=='monthly':
            match = day.day == min(config['monthday'],calendar.monthrange(day.year,day.month)[1])
        candidate = datetime(day.year,day.month,day.day,config['hour'],config['minute'],tzinfo=TZ)
        if match and candidate > after: return candidate
    raise ValueError('Không tìm được lần chạy tiếp theo')

def period_bounds(period, moment):
    d = moment.astimezone(TZ).date()
    if period=='yesterday':
        d -= timedelta(days=1)
        return d,d
    first = d.replace(day=1)
    if period=='current_month': return first,d
    if period=='previous_month':
        last = first-timedelta(days=1)
        return last.replace(day=1),last
    if period=='all': return None,None
    raise ValueError('Kỳ báo cáo không hợp lệ')

class Store:
    def __init__(self, root):
        self.root=Path(root)
        (self.root/'runtime').mkdir(parents=True,exist_ok=True)
        self.path=self.root/'runtime'/'schedule.sqlite3'
        with self.connect() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY AUTOINCREMENT, slot TEXT UNIQUE, status TEXT NOT NULL, config TEXT NOT NULL, created TEXT NOT NULL, started TEXT, finished TEXT, output TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS worker(id INTEGER PRIMARY KEY, heartbeat TEXT, pid INTEGER);
''')
            db.execute('INSERT OR IGNORE INTO settings VALUES(1,?)',(json.dumps(DEFAULT),))
    def connect(self):
        db=sqlite3.connect(self.path,timeout=20)
        db.row_factory=sqlite3.Row
        return db
    def settings(self):
        with self.connect() as db:
            return json.loads(db.execute('SELECT payload FROM settings WHERE id=1').fetchone()[0])
    def save(self, config, now=None):
        now=now or now_local()
        config={**DEFAULT,**config}
        if config['frequency'] not in ['daily','weekly','monthly']: raise ValueError('Tần suất sai')
        if config['period'] not in ['all','yesterday','current_month','previous_month']: raise ValueError('Kỳ báo cáo sai')
        for field,low,high in [('hour',0,23),('minute',0,59),('weekday',0,6),('monthday',1,31)]:
            if not low<=config[field]<=high: raise ValueError(f'{field} không hợp lệ')
        if config['threshold']<0: raise ValueError('Ngưỡng phải không âm')
        config['next_run']=next_due(config,now).isoformat() if config['enabled'] else None
        with self.connect() as db:
            db.execute('UPDATE settings SET payload=? WHERE id=1',(json.dumps(config),))
        return config
    def enqueue(self):
        config=self.settings()
        with self.connect() as db:
            # Không xếp thêm việc nếu đang có việc chờ/chạy, kể cả tác vụ theo lịch.
            db.execute('BEGIN IMMEDIATE')
            if db.execute("SELECT 1 FROM jobs WHERE status IN ('queued','running')").fetchone():
                raise ValueError('Đã có tác vụ chờ hoặc đang chạy. Xem Lịch sử báo cáo.')
            cur=db.execute("INSERT INTO jobs(status,config,created) VALUES('queued',?,?)",(json.dumps(config),now_local().isoformat()))
            return cur.lastrowid
    def schedule_due(self, now=None):
        now=now or now_local()
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            config=json.loads(db.execute('SELECT payload FROM settings WHERE id=1').fetchone()[0])
            if not config['enabled'] or not config['next_run']: return
            due=datetime.fromisoformat(config['next_run'])
            if due>now: return
            # Một tác vụ bù cho mốc đã lưu; bỏ qua các mốc trung gian khi máy tắt dài ngày.
            db.execute("INSERT OR IGNORE INTO jobs(slot,status,config,created) VALUES(?,'queued',?,?)",(due.isoformat(),json.dumps(config),now.isoformat()))
            config['next_run']=next_due(config,now).isoformat()
            db.execute('UPDATE settings SET payload=? WHERE id=1',(json.dumps(config),))
    def claim(self):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
            if row:
                db.execute("UPDATE jobs SET status='running',started=? WHERE id=?",(now_local().isoformat(),row['id']))
                return dict(row)
    def finish(self, job_id, output=None, error=None):
        with self.connect() as db:
            db.execute('UPDATE jobs SET status=?,finished=?,output=?,error=? WHERE id=?',('failed' if error else 'success',now_local().isoformat(),output,error,job_id))
    def recover(self):
        # Chỉ gọi sau khi đã lấy khóa worker độc quyền. Không chạy lại ngầm tác vụ bị ngắt.
        with self.connect() as db:
            db.execute("UPDATE jobs SET status='failed',finished=?,error='Worker dừng giữa chừng; hãy bấm Chạy ngay để chạy lại.' WHERE status='running'",(now_local().isoformat(),))
    def heartbeat(self,pid):
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO worker VALUES(1,?,?)',(now_local().isoformat(),pid))
    def worker_alive(self):
        with self.connect() as db:
            row=db.execute('SELECT heartbeat FROM worker WHERE id=1').fetchone()
        return bool(row and (now_local()-datetime.fromisoformat(row[0])).total_seconds()<40)
    def history(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute('SELECT * FROM jobs ORDER BY id DESC LIMIT 100')]
