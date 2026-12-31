"""Local web page with a Run button. Listens on this computer only."""

import json
import mimetypes
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from coreguard.report import empty_page


class Runner:
    """Runs the pipeline in a separate process, one run at a time."""

    def __init__(self, root):
        self.root = root
        self.log = root / "output" / "run.log"
        self.process = None
        self.lock = threading.Lock()

    def start(self):
        with self.lock:
            if self.process and self.process.poll() is None:
                return False
            self.log.parent.mkdir(exist_ok=True)
            # A file, not a pipe: Spark's child processes can hold a pipe open after the run ends.
            with self.log.open("w", encoding="utf-8") as log:
                self.process = subprocess.Popen([sys.executable, "-m", "coreguard", "run"],
                                                cwd=self.root, stdout=log, stderr=subprocess.STDOUT)
            return True

    def status(self):
        if self.process is None:
            return {"state": "idle"}
        code = self.process.poll()
        if code is None:
            return {"state": "running"}
        if code == 0:
            return {"state": "done"}
        tail = self.log.read_text(encoding="utf-8", errors="replace")[-3000:]
        return {"state": "failed", "log": f"The run failed (exit code {code}).\n\n{tail}"}


def make_server(root, port):
    root = Path(root).resolve()
    runner = Runner(root)

    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, body=b"", kind="text/plain; charset=utf-8", headers=()):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def local(self):
            # Refuse other host names, so a website cannot reach this server through DNS tricks.
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.local():
                return self.reply(403)
            path = unquote(urlsplit(self.path).path)
            if path == "/":
                # Redirect, so the report's relative document links resolve.
                return self.reply(302, headers=[("Location", "/output/report.html")])
            if path == "/status":
                return self.reply(200, json.dumps(runner.status()).encode(), "application/json")
            report = root / "output" / "report.html"
            file = (root / path.lstrip("/")).resolve()
            if file == report and not report.exists():
                return self.reply(200, empty_page().encode(), "text/html; charset=utf-8")
            # Only the report and the demo documents are served.
            if not (file.is_file() and (file == report or file.is_relative_to(root / "data"))):
                return self.reply(404, b"Not found")
            kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            self.reply(200, file.read_bytes(), kind)

        def do_POST(self):
            # The custom header stops other websites from starting a run.
            if not self.local() or self.headers.get("X-CoreGuard") != "1":
                return self.reply(403)
            if self.path != "/run":
                return self.reply(404)
            self.reply(202 if runner.start() else 409)

        def log_message(self, *args):
            pass

    class Server(ThreadingHTTPServer):
        allow_reuse_address = False  # on Windows, reuse would let two servers share the port

    return Server(("127.0.0.1", port), Handler)


def serve(root, port=8765, open_browser=True):
    try:
        server = make_server(root, port)
    except OSError as error:
        raise SystemExit(f"Cannot use port {port} ({error}). Try: python -m coreguard serve --port 8766")
    url = f"http://127.0.0.1:{port}/"
    print(f"CoreGuard is at {url}  (press Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
