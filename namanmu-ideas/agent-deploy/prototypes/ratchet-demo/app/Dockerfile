# Demo app for both app A (report worker) and neighbour B (billing API).
# Behaviour is set by env:
#   CACHE_MB    memory the web process holds and touches at start (B: 450)
#   WORKERS     number of background worker processes (A v2: 8)
#   WORKER_MB   memory each worker grows to, 20 MB every 0.25 s (A v2: 380)
# GET /health returns 200 with the RSS of the web process.
FROM python:3.13-alpine
COPY <<'EOF' /srv/server.py
import os, time, multiprocessing as mp
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def touch(mb):
    return bytearray(b"\x01") * (mb * 1024 * 1024)

def worker(i, mb):
    held = []
    while sum(map(len, held)) < mb * 1024 * 1024:
        held.append(touch(20))
        time.sleep(0.25)
    print(f"worker {i} holds {mb} MB", flush=True)
    while True:
        time.sleep(60)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        rss = int(open("/proc/self/statm").read().split()[1]) * 4096 // 2**20
        body = f'{{"ok":true,"app":"{os.environ.get("APP_NAME","?")}","rss_mb":{rss}}}'.encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    cache = touch(int(os.environ.get("CACHE_MB", "0")))
    for i in range(int(os.environ.get("WORKERS", "0"))):
        mp.Process(target=worker, args=(i, int(os.environ.get("WORKER_MB", "0"))), daemon=True).start()
    print("listening on 8080", flush=True)
    ThreadingHTTPServer(("", 8080), H).serve_forever()
EOF
EXPOSE 8080
CMD ["python", "-u", "/srv/server.py"]
