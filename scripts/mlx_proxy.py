#!/usr/bin/env python3
"""Model name rewriting proxy for MLX server."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request
import urllib.error

MLX_SERVER = "http://127.0.0.1:8001"
MLX_MODEL = "mlx-community/Qwen2.5-72B-Instruct-4bit"

class ProxyHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        # Rewrite model name in request
        try:
            data = json.loads(body)
            data["model"] = MLX_MODEL
            body = json.dumps(data).encode()
        except json.JSONDecodeError:
            pass

        # Forward to MLX server
        try:
            req = urllib.request.Request(
                f"{MLX_SERVER}{self.path}",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=300) as resp:
                response_data = resp.read()
                self.send_response(resp.status)
                for header, value in resp.headers.items():
                    if header.lower() not in ('transfer-encoding', 'connection'):
                        self.send_header(header, value)
                self.end_headers()
                self.wfile.write(response_data)
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            self.end_headers()
            self.wfile.write(e.read())
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(str(e).encode())

    def do_GET(self):
        # Forward GET requests (for /v1/models etc)
        try:
            req = urllib.request.Request(f"{MLX_SERVER}{self.path}")
            with urllib.request.urlopen(req, timeout=30) as resp:
                response_data = resp.read()
                self.send_response(resp.status)
                for header, value in resp.headers.items():
                    if header.lower() not in ('transfer-encoding', 'connection'):
                        self.send_header(header, value)
                self.end_headers()
                self.wfile.write(response_data)
        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(str(e).encode())

    def log_message(self, format, *args):
        print(f"[Proxy] {args[0]}")

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), ProxyHandler)
    print(f"MLX Proxy listening on 127.0.0.1:8000 -> {MLX_SERVER}")
    print(f"Rewriting model name to: {MLX_MODEL}")
    server.serve_forever()
