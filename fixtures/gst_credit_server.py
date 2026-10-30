"""Fixture to run the GST-credit frontend and backend locally in air-gapped isolation."""

import http.server
import mimetypes
import os
import socketserver
import sys
import threading
import time
from pathlib import Path

# Add GST-credit to sys.path so backend imports cleanly
GST_ROOT = Path("C:/Users/visha/Downloads/GST-credit")
if str(GST_ROOT) not in sys.path:
    sys.path.insert(0, str(GST_ROOT))


class SpaHandler(http.server.SimpleHTTPRequestHandler):
    """Serves the static Vite production build with SPA fallback for HTML5 routing."""

    def __init__(self, *args, **kwargs):
        directory = str(GST_ROOT / "vite-app" / "dist")
        super().__init__(*args, directory=directory, **kwargs)

    def do_GET(self):
        # Resolve target file in dist
        dist_dir = GST_ROOT / "vite-app" / "dist"
        clean_path = self.path.split("?")[0].lstrip("/")
        requested_file = dist_dir / clean_path

        if requested_file.is_file():
            # Serve real static asset (js, css, svg, png)
            content_type, _ = mimetypes.guess_type(str(requested_file))
            if clean_path.endswith(".js"):
                content_type = "application/javascript"
            elif clean_path.endswith(".css"):
                content_type = "text/css"

            try:
                with open(requested_file, "rb") as f:
                    content = f.read()
                self.send_response(200)
                if content_type:
                    self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return
            except Exception:
                pass

        # Fallback to index.html for client-side routing
        index_file = dist_dir / "index.html"
        with open(index_file, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass  # Quiet logging


class GstCreditStack:
    """Manages the lifecycle of both the FastAPI backend and the Vite SPA frontend."""

    def __init__(self, backend_port: int = 8000, frontend_port: int = 5173):
        self.backend_port = backend_port
        self.frontend_port = frontend_port
        self.frontend_server = None
        self.backend_server = None
        self.frontend_thread = None
        self.backend_thread = None

    def start(self):
        # 1. Start Frontend Server
        self.frontend_server = socketserver.TCPServer(("127.0.0.1", self.frontend_port), SpaHandler)
        self.frontend_server.allow_reuse_address = True
        self.frontend_thread = threading.Thread(target=self.frontend_server.serve_forever, daemon=True)
        self.frontend_thread.start()

        # 2. Start FastAPI Backend Server with uvicorn
        import uvicorn
        import backend.main

        config = uvicorn.Config(
            app=backend.main.app,
            host="127.0.0.1",
            port=self.backend_port,
            log_level="error",
        )
        self.backend_server = uvicorn.Server(config)
        self.backend_thread = threading.Thread(target=self.backend_server.run, daemon=True)
        self.backend_thread.start()

        # Wait briefly for servers to bind
        time.sleep(1.0)

    def stop(self):
        if self.frontend_server:
            self.frontend_server.shutdown()
            self.frontend_server.server_close()
        if self.backend_server:
            self.backend_server.should_exit = True
