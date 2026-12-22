"""Serve the static Lab 06 FET Bias & Q-Point Analyzer locally (stdlib only).

Usage:
    python webapp.py                       # http://127.0.0.1:8000/ (opens browser)
    python webapp.py --port 8080 --no-browser

The app itself (index.html + web/static/lab06.css + web/static/app.js) is fully
static and also works by opening index.html directly or via GitHub Pages.
The legacy Lab 5 Python renderer remains available as ``src.web_app``.
"""
from __future__ import annotations

import argparse
import functools
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


class Lab06Handler(SimpleHTTPRequestHandler):
    """Static file handler rooted at the repository (index.html + web/)."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the Lab 06 static web app.")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser")
    args = parser.parse_args(argv)

    handler = functools.partial(Lab06Handler, directory=str(ROOT_DIR))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{args.port}/index.html"
    print(f"Lab 06 FET Bias & Q-Point Analyzer: {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
