import hashlib
import json
import mimetypes
import os
import secrets
import sqlite3
import time
from contextlib import closing
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from app import PORT, act, connect, require, setup, state
from gemini import GeminiTutor

HOST = os.getenv(
    "ROOTED_HOST", "0.0.0.0" if os.getenv("RENDER") == "true" else "127.0.0.1"
)


def configured_origins():
    configured = os.getenv("ROOTED_ALLOWED_ORIGINS")
    if configured:
        origins = tuple(
            origin.strip() for origin in configured.split(",") if origin.strip()
        )
    elif os.getenv("RENDER_EXTERNAL_URL"):
        origins = (os.environ["RENDER_EXTERNAL_URL"],)
    else:
        origins = (f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}")

    for origin in origins:
        parsed = urlsplit(origin)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.netloc
            or parsed.path
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Allowed origins must be HTTP(S) origins without paths")
    return origins


ALLOWED_ORIGINS = configured_origins()
COOKIE_SECURE = os.getenv(
    "ROOTED_COOKIE_SECURE", "true" if os.getenv("RENDER") == "true" else "false"
).lower() in ("1", "true", "yes")


def allowed_request_origin(host, origin, allowed_origins):
    return any(
        origin == allowed and host == urlsplit(allowed).netloc
        for allowed in allowed_origins
    )


class Handler(BaseHTTPRequestHandler):
    def send_data(self, body, content="application/json", status=200, cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", content + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        if cookie:
            secure = "; Secure" if COOKIE_SECURE else ""
            self.send_header(
                "Set-Cookie",
                "sid=" + cookie + "; Path=/; HttpOnly; SameSite=Strict" + secure,
            )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_data(b"", status=204)
        p = self.path.split("?")[0]
        if p == "/":
            p = "/index.html"
        if p not in ["/index.html", "/style.css", "/garden.js", "/ui.js", "/icons.js", "/three.min.js", "/forest.js"]:
            return self.send_error(404)
        self.send_data(
            Path("public" + p).read_bytes(), mimetypes.guess_type(p)[0] or "text/plain"
        )

    def do_POST(self):
        try:
            host = self.headers.get("Host")
            origin = self.headers.get("Origin")
            require(
                self.path == "/api"
                and allowed_request_origin(host, origin, ALLOWED_ORIGINS)
                and self.headers.get("Content-Type") == "application/json"
            )
            n = int(self.headers["Content-Length"])
            require(0 < n < 200000)
            d = json.loads(self.rfile.read(n))
            cookie = SimpleCookie(self.headers.get("Cookie", "")).get("sid")

            def digest(x):
                return hashlib.sha256(x.encode()).hexdigest()

            sid = digest(cookie.value if cookie else "")
            token = None
            with closing(connect()) as db, db:
                zone = d.get("device", "UTC")
                ZoneInfo(zone)
                setup(db, zone)
                if not db.in_transaction:
                    db.execute("begin immediate")
                db.execute("delete from duels where created<?", (time.time() - 400,))
                db.execute("delete from sessions where expires<?", (time.time(),))
                db.execute("delete from grants where expires<?", (time.time(),))
                db.execute("update users set memory='' where expires<?", (time.time(),))
                db.execute(
                    "delete from chats where ts<? or owner in(select id from users where expires<?)",
                    (time.time() - 30 * 86400, time.time()),
                )
                if d["action"] in ("demo", "logout"):
                    db.execute("delete from sessions where token=?", (sid,))
                    if d["action"] == "demo":
                        require(d["id"] in [1, 2, 3])
                        token = secrets.token_urlsafe(32)
                        sid = digest(token)
                        db.execute(
                            "insert into sessions values(?,?,?)",
                            (sid, d["id"], time.time() + 28800),
                        )
                    d = {"action": "state"}
                user = db.execute(
                    "select users.* from sessions join users on owner=users.id where token=? and users.expires>?",
                    (sid, time.time()),
                ).fetchone()
                gemini = GeminiTutor()
                response = (
                    {}
                    if not user
                    else dict(result=act(db, user, d, sid, gemini if gemini.enabled else None), gemini={"enabled": gemini.enabled, "model": gemini.model}, **state(db, user))
                )
            self.send_data(json.dumps(response).encode(), cookie=token)
        except (
            KeyError,
            ValueError,
            TypeError,
            sqlite3.IntegrityError,
            OverflowError,
        ) as err:
            self.send_data(
                json.dumps(
                    {
                        "error": str(err)
                        if type(err) == ValueError
                        else "Invalid request"
                    }
                ).encode(),
                status=400,
            )


if __name__ == "__main__":
    print(f"Rooted demo listening on {HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
