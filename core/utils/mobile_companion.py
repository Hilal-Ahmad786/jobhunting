"""On-demand, read-only companion. No account credentials are exposed."""
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

class MobileCompanion:
    def __init__(self, data_directory='data'):
        self.data_directory = Path(data_directory).resolve()
        self.token = secrets.token_urlsafe(32)
        self.server = None

    def snapshot(self):
        from core.database.database_manager import DatabaseManager
        db = DatabaseManager(str(self.data_directory / 'job_hunter.db'))
        try:
            from core.utils.job_filters import is_sample
            jobs = [{'title': job.title, 'company': job.company.name, 'url': job.url, 'source': job.source} for job in db.get_jobs(limit=500) if not is_sample(job)]
        finally:
            db.close()
        path = self.data_directory / 'application_tracker.json'
        applications = json.loads(path.read_text()) if path.exists() else []
        applications = [{key: app.get(key) for key in ('job_title', 'company', 'status')} for app in applications]
        return {'jobs': jobs, 'applications': applications}

    def start(self, host='127.0.0.1', port=0):
        owner = self
        page = Path(__file__).resolve().parents[2] / 'mobile/index.html'
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                path = urlsplit(self.path).path
                status, content_type = 200, 'text/html; charset=utf-8'
                if path == '/':
                    body = page.read_bytes()
                elif path == '/api/snapshot':
                    if not secrets.compare_digest(self.headers.get('Authorization', ''), 'Bearer ' + owner.token):
                        status, body = 401, b'Unauthorized'
                    else:
                        try:
                            content_type = 'application/json'
                            body = json.dumps(owner.snapshot()).encode()
                        except Exception:
                            status, body = 500, b'Could not read local data'
                else:
                    status, body = 404, b'Not found'
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Referrer-Policy', 'no-referrer')
                self.send_header('X-Content-Type-Options', 'nosniff')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        self.server = ThreadingHTTPServer((host, port), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self.server.server_address[1]

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=2)
            self.server = None
