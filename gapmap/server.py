"""Tiny local web app. Standard library only.

GET  /              upload page
GET  /sample.csv    a synthetic class to try
GET  /sample-forms.csv  the same class as a Google Forms style export
GET  /key.json      the sample answer key
GET  /report?sample=1   report for the synthetic class
POST /report        body = results CSV, returns the HTML report
POST /api/analyze   body = results CSV, returns JSON
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .core import InputError, analyze_text, load_key
from .report import CSS, render
from .synth import make_class, to_csv, to_forms_csv

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_PATH = os.path.join(HERE, "..", "data", "grade7_math_key.json")
MAX_BODY = 2 * 1024 * 1024

HOME = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Gap Map</title>
<style>%s
.hero{padding:40px 0 8px}.hero .sub{margin-top:14px;font-size:17px}.hero h1{font-size:40px;line-height:1.1;max-width:720px}
.drop{border:2px dashed var(--line);border-radius:14px;padding:28px;text-align:center;background:#fff;margin-top:20px}
button,.btn{font:inherit;border:0;border-radius:10px;padding:10px 18px;background:var(--accent);color:#fff;cursor:pointer;text-decoration:none;display:inline-block}
.ghost{background:#eef1fb;color:var(--accent)}#err{color:var(--gap);margin-top:10px}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:28px}
</style></head><body><main>
<div class="brand">Gap Map</div>
<div class="hero"><h1>Your quiz already knows why students got it wrong.</h1>
<p class="sub">Upload one quiz export. Get a per-skill gap map, the wrong ideas behind the errors, and three 15-minute reteach groups for this week.</p></div>
<div class="drop"><p><input type="file" id="file" accept=".csv,text/csv"></p>
<p><button id="go">Make my gap map</button> <a class="btn ghost" id="try" href="/report?sample=1">Try a sample class</a></p>
<p class="who">This demo reads the sample quiz: a Google Forms style export, or a CSV with a <b>student</b> column and one column per question. <a href="/sample-forms.csv">Sample Forms export</a> . <a href="/sample.csv">Sample CSV</a> . <a href="/key.json">Answer key format</a></p>
<div id="err"></div></div>
<div class="steps"><div class="card"><b>1. Upload</b><p class="who">Export the quiz from Google Forms or as CSV. Nothing to install.</p></div>
<div class="card"><b>2. Read the map</b><p class="who">Each wrong option is tagged with the idea that leads to it.</p></div>
<div class="card"><b>3. Teach</b><p class="who">Print three short plans for this week's small groups.</p></div></div>
<footer>Sample data is synthetic.</footer></main>
<script>
document.getElementById('go').onclick = async () => {
  const f = document.getElementById('file').files[0];
  const err = document.getElementById('err');
  if (!f) { err.textContent = 'Choose a CSV file first, or try the sample class.'; return; }
  const r = await fetch('/report', {method: 'POST', headers: {'Content-Type': 'text/csv'}, body: await f.text()});
  const t = await r.text();
  if (!r.ok) { err.textContent = t; return; }
  document.open(); document.write(t); document.close();
};
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "GapMap/0.1"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        key = load_key(KEY_PATH)
        if url.path == "/":
            return self._send(200, HOME % CSS, "text/html")
        if url.path == "/sample.csv":
            return self._send(200, to_csv(make_class(key)[0], key), "text/csv")
        if url.path == "/sample-forms.csv":
            return self._send(200, to_forms_csv(make_class(key)[0], key), "text/csv")
        if url.path == "/key.json":
            with open(KEY_PATH, encoding="utf-8") as fh:
                return self._send(200, fh.read(), "application/json")
        if url.path == "/report" and parse_qs(url.query).get("sample"):
            text = to_csv(make_class(key)[0], key)
            return self._send(200, render(analyze_text(text, key), key), "text/html")
        if url.path == "/health":
            return self._send(200, "ok", "text/plain")
        return self._send(404, "not found", "text/plain")

    def do_POST(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return self._send(413 if length > MAX_BODY else 400, "Send a CSV under 2 MB.", "text/plain")
        text = self.rfile.read(length).decode("utf-8", errors="replace")
        key = load_key(KEY_PATH)
        try:
            analysis = analyze_text(text, key)
        except InputError as exc:
            return self._send(400, "Could not read that file: %s" % exc, "text/plain")
        if url.path == "/api/analyze":
            return self._send(200, json.dumps(analysis), "application/json")
        if url.path == "/report":
            return self._send(200, render(analysis, key), "text/html")
        return self._send(404, "not found", "text/plain")


def make_server(port=8765, host="127.0.0.1"):
    return ThreadingHTTPServer((host, port), Handler)


def serve(port=8765):
    httpd = make_server(port)
    print("Gap Map running at http://127.0.0.1:%d (Ctrl+C to stop)" % port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
