import os
import signal
import subprocess
import sys
import time
import urllib.request

PORT = os.environ.get("PORT", "3000")

backend_proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "/app/backend", "--host", "127.0.0.1", "--port", "8000"]
)

for _ in range(40):
    if backend_proc.poll() is not None:
        sys.exit(backend_proc.returncode or 1)
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=1) as resp:
            if resp.status == 200:
                break
    except Exception:
        time.sleep(0.5)

frontend_proc = subprocess.Popen(
    ["/app/frontend/node_modules/.bin/next", "start", "-H", "0.0.0.0", "-p", PORT, "/app/frontend"]
)

def _shutdown(signum, frame):
    for p in (frontend_proc, backend_proc):
        if p.poll() is None:
            p.terminate()
    sys.exit(0)

signal.signal(signal.SIGTERM, _shutdown)
signal.signal(signal.SIGINT, _shutdown)

while True:
    if backend_proc.poll() is not None:
        frontend_proc.terminate()
        sys.exit(backend_proc.returncode or 1)
    if frontend_proc.poll() is not None:
        backend_proc.terminate()
        sys.exit(frontend_proc.returncode or 1)
    time.sleep(1)
