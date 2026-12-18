"""Single-origin deployment behind a managed HTTPS proxy."""
import os
import re


def public_host():
    host = os.getenv("DRAINWISE_HOST") or os.getenv("RAILWAY_PUBLIC_DOMAIN", "")
    if host and not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host):
        raise ValueError("Expected a DNS hostname without scheme or path")
    return host


def allowed(request):
    host = public_host()
    if request.method == "GET" and request.url.path == "/health":
        return True
    if host:
        if request.headers.get("host", "").lower() != host:
            return False
        expected = "https://" + host
    else:
        if request.url.hostname not in ("localhost", "127.0.0.1", "testserver"):
            return False
        expected = str(request.base_url).rstrip("/")
    origin = request.headers.get("origin")
    return request.method == "GET" or origin is None or origin == expected
