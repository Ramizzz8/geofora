"""Cuentas de usuario: contraseñas, sesiones y permisos.

- Contraseñas con scrypt (biblioteca estándar) y sal aleatoria por usuario.
- La cookie de sesión lleva un token aleatorio; la base de datos guarda solo su huella
  SHA-256, así que una copia de la base de datos no sirve para entrar.
- Diseño en docs/superpowers/specs/2026-12-03-geofora-fase4-usuarios.md.
"""
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from urllib.parse import urlparse

from fastapi import HTTPException, Request

COOKIE = "geofora_session"
SESSION_DAYS = 30
MIN_PASSWORD = 8
MAX_PASSWORD = 256  # scrypt con textos enormes sería una forma barata de cargar el servidor
ROLES = ("user", "admin")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")

# scrypt: unos 16 MB de memoria y ~50 ms por intento, lento a propósito
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2**14, 8, 1


@dataclass
class User:
    id: int
    email: str
    role: str
    created_at: float
    last_login_at: float | None
    last_feed_at: float | None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


# ------------------------------------------------------------------ contraseñas

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(got.hex(), digest)


# la comparación cuesta lo mismo exista o no el correo: así no se puede averiguar por tiempo
_DUMMY_HASH = hash_password(secrets.token_hex(8))


def normalize_email(email: str) -> str:
    return email.strip().lower()


def check_new_credentials(email: str, password: str) -> str:
    email = normalize_email(email)
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise HTTPException(422, "El correo no es válido")
    check_password(password)
    return email


def check_password(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise HTTPException(422, f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres")
    if len(password) > MAX_PASSWORD:
        raise HTTPException(422, "La contraseña es demasiado larga")


# ------------------------------------------------------------------ usuarios

def _user(row) -> User | None:
    return User(row["id"], row["email"], row["role"], row["created_at"], row["last_login_at"], row["last_feed_at"]) if row else None


USER_COLS = "id, email, role, created_at, last_login_at, last_feed_at"


def create_user(conn: sqlite3.Connection, email: str, password: str, role: str = "user") -> User:
    now = time.time()
    try:
        cur = conn.execute(
            "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (email, hash_password(password), role, now),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Ya existe una cuenta con ese correo") from None
    conn.commit()
    return get_user(conn, cur.lastrowid)


def get_user(conn: sqlite3.Connection, user_id: int) -> User | None:
    return _user(conn.execute(f"SELECT {USER_COLS} FROM users WHERE id = ?", (user_id,)).fetchone())


def authenticate(conn: sqlite3.Connection, email: str, password: str) -> User | None:
    row = conn.execute(f"SELECT {USER_COLS}, password_hash FROM users WHERE email = ?",
                       (normalize_email(email),)).fetchone()
    ok = verify_password(password[:MAX_PASSWORD], row["password_hash"] if row else _DUMMY_HASH)
    return _user(row) if row and ok else None


def check_user_password(conn: sqlite3.Connection, user: User, password: str) -> None:
    row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user.id,)).fetchone()
    if not row or not verify_password(password[:MAX_PASSWORD], row["password_hash"]):
        raise HTTPException(403, "La contraseña no es correcta")


def set_password(conn: sqlite3.Connection, user_id: int, password: str) -> None:
    conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), user_id))
    conn.commit()


def delete_user(conn: sqlite3.Connection, user_id: int) -> None:
    # sesiones y países seguidos se borran en cascada
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()


# ------------------------------------------------------------------ sesiones

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(conn: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (_token_hash(token), user_id, now, now + SESSION_DAYS * 86400),
    )
    conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (now, user_id))
    conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))  # limpieza de paso
    conn.commit()
    return token


def user_for_token(conn: sqlite3.Connection, token: str | None) -> User | None:
    if not token:
        return None
    row = conn.execute(
        f"SELECT {', '.join('u.' + c for c in USER_COLS.split(', '))} FROM sessions s JOIN users u ON u.id = s.user_id"
        " WHERE s.token_hash = ? AND s.expires_at > ?",
        (_token_hash(token), time.time()),
    ).fetchone()
    return _user(row)


def delete_session(conn: sqlite3.Connection, token: str | None) -> None:
    if token:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
        conn.commit()


def delete_other_sessions(conn: sqlite3.Connection, user_id: int, keep_token: str | None) -> None:
    conn.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?",
                 (user_id, _token_hash(keep_token or "")))
    conn.commit()


def set_session_cookie(response, token: str, secure: bool) -> None:
    response.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True, secure=secure,
                        samesite="lax", path="/")


def clear_session_cookie(response, secure: bool) -> None:
    response.delete_cookie(COOKIE, path="/", httponly=True, secure=secure, samesite="lax")


# ------------------------------------------------------------------ dependencias de FastAPI

def current_user_optional(request: Request) -> User | None:
    return user_for_token(request.app.state.db, request.cookies.get(COOKIE))


def current_user(request: Request) -> User:
    user = current_user_optional(request)
    if user is None:
        raise HTTPException(401, "Inicia sesión para continuar")
    return user


def require_admin(request: Request) -> User:
    user = current_user(request)
    if not user.is_admin:
        raise HTTPException(403, "Solo para administradores")
    return user


def same_origin(request: Request) -> None:
    """Peticiones que cambian algo: JSON y, si el navegador dice de dónde vienen, desde
    la propia web. Junto con SameSite=Lax frena las peticiones falsificadas (CSRF)."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise HTTPException(415, "Las peticiones deben enviarse en JSON")
    origin = request.headers.get("origin")
    if origin:
        allowed = {urlparse(request.app.state.settings.site_url).netloc, request.headers.get("host", "")}
        if urlparse(origin).netloc not in allowed:
            raise HTTPException(403, "Origen no permitido")


# ------------------------------------------------------------------ intentos de entrar

class LoginLimiter:
    """Tras demasiados fallos con un mismo correo (o desde una misma IP) en la ventana, se
    rechazan los intentos un rato. En memoria: la IP no se guarda en disco."""

    def __init__(self, per_email: int = 5, per_ip: int = 20, window_s: float = 15 * 60, now=time.monotonic):
        self.limits = {"email": per_email, "ip": per_ip}
        self.window = window_s
        self.now = now
        self.failures: dict[tuple[str, str], deque] = defaultdict(deque)

    def _recent(self, key: tuple[str, str]) -> deque:
        q = self.failures[key]
        while q and self.now() - q[0] > self.window:
            q.popleft()
        return q

    def check(self, email: str, ip: str) -> None:
        for kind, value in (("email", email), ("ip", ip)):
            if len(self._recent((kind, value))) >= self.limits[kind]:
                raise HTTPException(429, "Demasiados intentos. Espera unos minutos y vuelve a probar")

    def fail(self, email: str, ip: str) -> None:
        for key in (("email", email), ("ip", ip)):
            self.failures[key].append(self.now())

    def success(self, email: str) -> None:
        self.failures.pop(("email", email), None)
