"""Khởi động giao diện và worker cùng lúc: python run.py."""
import subprocess
import sys
import time
from pathlib import Path
root=Path(__file__).parent
if __name__=='__main__':
    processes=[]
    try:
        processes.append(subprocess.Popen([sys.executable,str(root/'worker.py')],cwd=root))
        processes.append(subprocess.Popen([sys.executable,'-m','streamlit','run',str(root/'app.py'),*sys.argv[1:]],cwd=root))
        while all(p.poll() is None for p in processes): time.sleep(1)
        raise SystemExit(next((p.returncode for p in processes if p.returncode is not None),0))
    except KeyboardInterrupt:
        pass
    finally:
        for p in processes:
            if p.poll() is None: p.terminate()
        for p in processes:
            try: p.wait(timeout=10)
            except subprocess.TimeoutExpired: p.kill()
