"""Demo workload: healthy by default, /crash simulates failure for self-healing demo."""

import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

CRASHED = False
PORT = int(os.environ.get("PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        global CRASHED
        if self.path == "/health":
            if CRASHED:
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b"unhealthy")
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
            return

        if self.path == "/crash":
            CRASHED = True
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Simulated crash — process will exit")
            # Exit so Kubernetes restarts the container; health checker also reacts
            sys.exit(1)

        if self.path == "/":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Self-Healing Demo App — GET /crash to simulate failure")
            return

        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Demo app listening on :{PORT}", flush=True)
    server.serve_forever()
