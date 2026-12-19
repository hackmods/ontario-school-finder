"""Serve site/dist locally with the content types nginx uses (ES modules need a JavaScript type).

    python scripts/serve.py [port] [directory]      # defaults: 8078, site/dist

Python's own `http.server` sends `.mjs` as text/plain on some systems, and browsers refuse to run
a module served that way, so the map (MapLibre 6 is an ES module) would not load in tests.
"""
from __future__ import annotations

import functools
import http.server
import sys
from pathlib import Path


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".json": "application/json",
        ".geojson": "application/geo+json",
        ".webmanifest": "application/manifest+json",
        ".svg": "image/svg+xml",
        ".md": "text/markdown; charset=utf-8",
        ".csv": "text/csv; charset=utf-8",
    }

    def log_message(self, *args) -> None:  # quiet: tests make thousands of requests
        pass

    moved: dict[str, str] = {}

    def send_head(self):
        # the same 301s nginx sends for pages that moved (redirects.map, read by deploy/nginx.conf)
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path in self.moved:
            self.send_response(301)
            self.send_header("Location", self.moved[path])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        return super().send_head()


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128  # the default of 5 refuses connections when the browser tests open many at once


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8078
    root = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).resolve().parent.parent / "site" / "dist")
    rmap = Path(root) / "redirects.map"
    if rmap.exists():  # lines like "/private-school/663492/ /school/663492/;"
        Handler.moved = dict(line.rstrip(";").split()[:2] for line in rmap.read_text(encoding="utf-8").splitlines() if line.strip())
    server = Server(("127.0.0.1", port), functools.partial(Handler, directory=root))
    print(f"serving {root} on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
