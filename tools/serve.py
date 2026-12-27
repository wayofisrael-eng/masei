# A small static server that answers Range requests, as GitHub Pages does. usage: python3 tools/serve.py DIR PORT
import sys, os, re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
class H(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.webmanifest': 'application/manifest+json', '.pmtiles': 'application/octet-stream', '.js': 'text/javascript'}
    def log_message(self, *a): pass
    def end_headers(self): self.send_header('Accept-Ranges', 'bytes'); self.send_header('Cache-Control', 'max-age=0'); super().end_headers()
    def do_GET(self):
        rng = self.headers.get('Range'); path = self.translate_path(self.path)
        m = re.match(r'bytes=(\d+)-(\d*)$', rng or '')
        if not m or not os.path.isfile(path): return super().do_GET()
        size = os.path.getsize(path); a = int(m[1]); b = min(int(m[2]) if m[2] else size - 1, size - 1)
        if a >= size: self.send_response(416); self.send_header('Content-Range', f'bytes */{size}'); self.end_headers(); return
        self.send_response(206); self.send_header('Content-Type', self.guess_type(path)); self.send_header('Content-Range', f'bytes {a}-{b}/{size}'); self.send_header('Content-Length', str(b - a + 1)); self.end_headers()
        with open(path, 'rb') as f: f.seek(a); self.wfile.write(f.read(b - a + 1))
os.chdir(sys.argv[1]); ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), H).serve_forever()
