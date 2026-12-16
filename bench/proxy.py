# 本地记账代理：把请求原样转发到 DeepSeek，记录每次调用的 token 用量（不记录 key）
import http.server, socketserver, urllib.request, urllib.error, json, sys, time, threading
PORT = int(sys.argv[1]); LOG = sys.argv[2]
lock = threading.Lock()
def find_usage(text):
    try:
        j = json.loads(text)
        if isinstance(j, dict) and j.get("usage"): return j["usage"]
    except Exception: pass
    for line in reversed(text.splitlines()):
        s = line[5:].strip() if line.startswith("data:") else line.strip()
        if '"usage"' in s:
            try:
                u = json.loads(s).get("usage")
                if u: return u
            except Exception: pass
    return None
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def _fwd(self, method):
        n = int(self.headers.get("content-length", 0) or 0)
        body = self.rfile.read(n) if n else None
        t0 = time.time()
        req = urllib.request.Request("https://api.deepseek.com" + self.path, data=body, method=method)
        for k in ("authorization", "content-type", "accept"):
            if self.headers.get(k): req.add_header(k, self.headers[k])
        try:
            resp = urllib.request.urlopen(req, timeout=120); status = resp.status
        except urllib.error.HTTPError as e:
            resp = e; status = e.code
        self.send_response(status)
        self.send_header("content-type", resp.headers.get("content-type", "application/json"))
        self.send_header("transfer-encoding", "chunked"); self.send_header("connection", "close")
        self.end_headers()
        buf = b""
        while True:
            chunk = resp.read1(65536) if hasattr(resp, "read1") else resp.read(65536)
            if not chunk: break
            buf += chunk
            self.wfile.write(b"%x\r\n" % len(chunk) + chunk + b"\r\n"); self.wfile.flush()
        self.wfile.write(b"0\r\n\r\n"); self.wfile.flush()
        model = stream = None; nimg = 0
        if body:
            nimg = body.count(b'"image_url"')
            try:
                j = json.loads(body); model = j.get("model"); stream = j.get("stream")
            except Exception: pass
        rec = dict(t=round(t0, 3), dur=round(time.time() - t0, 3), method=method, path=self.path, status=status,
                   model=model, stream=stream, images=nimg, req_bytes=n, usage=find_usage(buf.decode("utf-8", "replace")))
        with lock:
            with open(LOG, "a") as f: f.write(json.dumps(rec) + "\n")
    def do_POST(self): self._fwd("POST")
    def do_GET(self): self._fwd("GET")
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True
S(("127.0.0.1", PORT), H).serve_forever()
