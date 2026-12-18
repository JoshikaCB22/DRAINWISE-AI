"""Exercise a disposable Docker Compose project. Run from the repository root."""
import http.cookiejar
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check_app(port, password, logs=None, saved=None):
    client = build_opener(ProxyHandler({}), HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(f"http://127.0.0.1:{port}{path}", data,
                      {"Content-Type": "application/json"})
        with client.open(req, timeout=120 if path == "/api/ponding" else 30) as response:
            return json.load(response)

    require(request("/health")["status"] == "ready", "Bundle unavailable")
    require(request("/api/setup")["required"] == (saved is None), "Unexpected setup state")
    if saved is None:
        code = re.search(r"within 30 minutes: ([\w-]+)", logs)
        require(code, "Missing first-launch code")
        request("/api/setup", {"code": code[1], "password": password})
    request("/api/login", {"name": "admin", "password": password})
    for endpoint in ("areas", "map/Velachery", "rain/Velachery"):
        require(request("/api/" + endpoint), f"Empty response for {endpoint}")
    sample = request("/api/ponding", dict(rain=[20, 0, 0, 0], area=1, runoff=90,
                                          capacity=.2, blockage=80, storage=1000, elevation=0))
    require(sample["mode"] == "SIMULATION_ONLY" and
            {model["key"] for model in sample["models"]} == {"forest", "boost"},
            "Both simulated classifiers must respond")
    depths = {row["name"]: row["depth"] for row in sample["repairs"]}
    require(depths.get("Desilting") == 1.44 and depths.get("No intervention") == 14.4,
            "Unexpected simulated repair depths")
    if saved is None:
        saved = request("/api/scenarios", {
            "name": "Restart check",
            "settings": dict(area=1, capacity=0.15, blockage=40, runoff=75,
                             intensity=60, duration=60)})
    require(request("/api/scenarios") == [saved], "Unexpected scenario history")
    return saved


def run(root, work):
    for pattern in ("*.py", "Dockerfile", ".dockerignore", "compose.yaml", "load.sql",
                    "package*.json", "requirements.txt", "events.csv", "reports.csv",
                    "channel-source.json", "cover.bin"):
        for source in root.glob(pattern):
            shutil.copy2(source, work)
    shutil.copytree(root/"ui", work/"ui")
    (work/"data").mkdir()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    project = "dwcheck" + secrets.token_hex(8)
    env = {k: v for k, v in os.environ.items() if not k.startswith("COMPOSE_")}
    env.update(DRAINWISE_PORT=str(port), POSTGRES_PASSWORD=secrets.token_urlsafe(24))

    def compose(*args):
        return subprocess.check_output(
            ["docker", "compose", "-p", project, "-f", "compose.yaml",
             "--profile", "postgis", *args], cwd=work, env=env, encoding="utf-8")

    compose("config", "-q")
    try:
        wait = ("--wait", "--wait-timeout", "1200")
        compose("up", "--build", *wait, "app", "db")
        password = secrets.token_urlsafe(24)
        saved = check_app(port, password, compose("logs", "--no-color", "app"))
        compose("up", "--force-recreate", *wait, "app")
        check_app(port, password, saved=saved)
        print("Admin and scenario survived app replacement.")

        layer = "Velachery.geojson"
        raw = compose("exec", "-T", "app", "cat", "/app/data/" + layer)
        expected = len(json.loads(raw)["features"])
        (work/"data"/layer).write_text(raw, encoding="utf-8")
        (work/"data"/layer).chmod(0o644)
        sql = ("exec", "-T", "db", "psql", "-X", "-U", "postgres", "-d", "drainwise")
        for _ in range(2):
            compose(*sql, "-v", "area=Velachery", "-f", "/load.sql")
            count = compose(*sql, "-Atc", "SELECT count(*) FROM segment WHERE area='Velachery'")
            require(int(count) == expected > 0, "Unexpected PostGIS count")
        print(f"PostGIS retained {expected} segments across two imports.")
    finally:
        compose("down", "--volumes", "--rmi", "local")


if __name__ == "__main__":
    if not shutil.which("docker"):
        raise SystemExit("Install Docker with Compose v2 to run this check.")
    with tempfile.TemporaryDirectory() as directory:
        run(Path(__file__).resolve().parents[1], Path(directory))
