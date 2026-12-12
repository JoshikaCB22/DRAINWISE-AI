"""Local preview limited to the atlas and pilot layers."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pilot import WINDOWS


class Atlas(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path in ("/", "/index.html"):
            return "index.html"
        if path in {f"/data/{area}{suffix}.geojson" for area in WINDOWS for suffix in ("", ".terrain", ".drainage")}:
            return path[1:]
        return "missing.file"


if __name__ == "__main__":
    print("Open http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Atlas).serve_forever()
