"""Rutas de cuentas, países seguidos, «Mis países» y panel de administración (Fase 4)."""
import json
import time
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app import auth
from app.auth import User, current_user, require_admin, same_origin
from app.news.store import HOUR, country_count, last_seen, recent_articles, topic_breakdown
from app.translate import translate_titles

MAX_FOLLOWS = 50
FEED_ARTICLES = 3
FEED_REVISIT_S = 30 * 60  # volver a «Mis países» antes de media hora no reinicia lo «nuevo»

router = APIRouter(prefix="/api", dependencies=[Depends(same_origin)])


class Credentials(BaseModel):
    email: str
    password: str


class Register(Credentials):
    accept_privacy: bool = False


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class PasswordConfirm(BaseModel):
    password: str


class RoleChange(BaseModel):
    role: str


def _db(request: Request):
    return request.app.state.db


def _secure(request: Request) -> bool:
    return request.app.state.settings.cookie_secure


def _follows(conn, user_id: int) -> list[str]:
    return [r["iso3"] for r in conn.execute(
        "SELECT iso3 FROM follows WHERE user_id = ? ORDER BY created_at", (user_id,))]


def _me(conn, user: User) -> dict:
    return {
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at,
        "last_login_at": user.last_login_at,
        "follows": _follows(conn, user.id),
    }


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


# ------------------------------------------------------------------ sesión

@router.post("/auth/register", status_code=201)
async def register(body: Register, request: Request, response: Response):
    if not body.accept_privacy:
        raise HTTPException(422, "Debes aceptar la política de privacidad")
    email = auth.check_new_credentials(body.email, body.password)
    conn = _db(request)
    user = auth.create_user(conn, email, body.password)
    auth.set_session_cookie(response, auth.create_session(conn, user.id), _secure(request))
    return _me(conn, auth.get_user(conn, user.id))


@router.post("/auth/login")
async def login(body: Credentials, request: Request, response: Response):
    limiter: auth.LoginLimiter = request.app.state.login_limiter
    email, ip = auth.normalize_email(body.email), _client_ip(request)
    limiter.check(email, ip)
    conn = _db(request)
    user = auth.authenticate(conn, email, body.password)
    if user is None:
        limiter.fail(email, ip)
        # mismo mensaje exista o no el correo
        raise HTTPException(401, "Correo o contraseña incorrectos")
    limiter.success(email)
    auth.set_session_cookie(response, auth.create_session(conn, user.id), _secure(request))
    return _me(conn, auth.get_user(conn, user.id))


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, response: Response):
    auth.delete_session(_db(request), request.cookies.get(auth.COOKIE))
    auth.clear_session_cookie(response, _secure(request))


# ------------------------------------------------------------------ mi cuenta

@router.get("/me")
async def me(request: Request, user: User | None = Depends(auth.current_user_optional)):
    # sin sesión responde null y no 401: la web lo pregunta en cada visita y así no
    # deja un error en la consola de quien no tiene cuenta
    return _me(_db(request), user) if user else None


@router.put("/me/follows/{iso3}", status_code=204)
async def follow(iso3: str, request: Request, user: User = Depends(current_user)):
    if request.app.state.countries.by_iso3(iso3) is None:
        raise HTTPException(404, "País no encontrado")
    conn = _db(request)
    follows = _follows(conn, user.id)
    if iso3 not in follows and len(follows) >= MAX_FOLLOWS:
        raise HTTPException(422, f"Puedes seguir como mucho {MAX_FOLLOWS} países")
    conn.execute("INSERT OR IGNORE INTO follows (user_id, iso3, created_at) VALUES (?, ?, ?)",
                 (user.id, iso3, time.time()))
    conn.commit()


@router.delete("/me/follows/{iso3}", status_code=204)
async def unfollow(iso3: str, request: Request, user: User = Depends(current_user)):
    conn = _db(request)
    conn.execute("DELETE FROM follows WHERE user_id = ? AND iso3 = ?", (user.id, iso3))
    conn.commit()


@router.get("/me/feed")
async def feed(request: Request, lang: str = "es", user: User = Depends(current_user)):
    """Cada país seguido: noticias de 24 h, cuántas desde la última visita, el tema
    principal y sus titulares más relevantes."""
    conn, now = _db(request), time.time()
    row = conn.execute("SELECT last_feed_at, feed_baseline_at FROM users WHERE id = ?", (user.id,)).fetchone()
    baseline = row["feed_baseline_at"]
    if row["last_feed_at"] is None or now - row["last_feed_at"] > FEED_REVISIT_S:
        baseline = row["last_feed_at"]
        conn.execute("UPDATE users SET last_feed_at = ?, feed_baseline_at = ? WHERE id = ?", (now, baseline, user.id))
        conn.commit()
    countries = []
    for iso3 in _follows(conn, user.id):
        country = request.app.state.countries.by_iso3(iso3)
        if country is None:
            continue
        topics = topic_breakdown(conn, iso3, now)
        articles, _ = recent_articles(conn, iso3, now)
        translated = await translate_titles(conn, request.app.state.translator, articles[:FEED_ARTICLES],
                                            target="en" if lang == "en" else "es")
        countries.append({
            "iso3": iso3,
            "slug": country.slug,
            "name_es": country.name_es,
            "name_en": country.name_en,
            "flag_svg": country.flag_svg,
            "news_24h": country_count(conn, iso3, now - 24 * HOUR),
            "new_since_last_visit": country_count(conn, iso3, baseline) if baseline else None,
            "top_topic": max(topics, key=topics.get) if topics else None,
            "articles": [asdict(a) for a in translated],
        })
    return {"last_visit": baseline, "countries": countries, "updated_at": last_seen(conn)}


@router.post("/me/password", status_code=204)
async def change_password(body: PasswordChange, request: Request, user: User = Depends(current_user)):
    conn = _db(request)
    auth.check_user_password(conn, user, body.current_password)
    auth.check_password(body.new_password)
    auth.set_password(conn, user.id, body.new_password)
    # si alguien más tenía la sesión abierta, deja de tenerla
    auth.delete_other_sessions(conn, user.id, request.cookies.get(auth.COOKIE))


@router.get("/me/export")
async def export(request: Request, user: User = Depends(current_user)):
    """Todos los datos personales que guarda GEOFORA de esta cuenta (derecho de acceso
    y portabilidad del RGPD)."""
    conn = _db(request)
    follows = conn.execute("SELECT iso3, created_at FROM follows WHERE user_id = ? ORDER BY created_at", (user.id,))
    data = {
        "exported_at": time.time(),
        "account": {"email": user.email, "role": user.role, "created_at": user.created_at,
                    "last_login_at": user.last_login_at, "last_feed_at": user.last_feed_at},
        "follows": [{"iso3": r["iso3"], "since": r["created_at"]} for r in follows],
        "sessions_open": conn.execute("SELECT COUNT(*) FROM sessions WHERE user_id = ?", (user.id,)).fetchone()[0],
    }
    return Response(json.dumps(data, ensure_ascii=False, indent=2), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="geofora-mis-datos.json"'})


@router.delete("/me", status_code=204)
async def delete_me(body: PasswordConfirm, request: Request, response: Response, user: User = Depends(current_user)):
    conn = _db(request)
    auth.check_user_password(conn, user, body.password)
    if user.is_admin and _admins(conn) == 1:
        raise HTTPException(409, "Eres el único administrador: nombra otro antes de borrar tu cuenta")
    auth.delete_user(conn, user.id)
    auth.clear_session_cookie(response, _secure(request))


# ------------------------------------------------------------------ administración

def _admins(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin'").fetchone()[0]


@router.get("/admin/stats")
async def admin_stats(request: Request, _: User = Depends(require_admin)):
    conn, now = _db(request), time.time()
    day = 24 * HOUR
    count = lambda sql, *a: conn.execute(sql, a).fetchone()[0]  # noqa: E731
    signups = conn.execute(
        "SELECT CAST((? - created_at) / ? AS INTEGER) AS d, COUNT(*) AS n FROM users"
        " WHERE created_at >= ? GROUP BY d", (now, day, now - 14 * day)).fetchall()
    by_day = {r["d"]: r["n"] for r in signups}
    countries = request.app.state.countries
    top = conn.execute("SELECT iso3, COUNT(*) AS n FROM follows GROUP BY iso3 ORDER BY n DESC, iso3 LIMIT 10")
    return {
        "users": {
            "total": count("SELECT COUNT(*) FROM users"),
            "admins": _admins(conn),
            "active_7d": count("SELECT COUNT(*) FROM users WHERE last_login_at >= ?", now - 7 * day),
            "with_follows": count("SELECT COUNT(DISTINCT user_id) FROM follows"),
            # altas de los últimos 14 días, de hace 13 días a hoy
            "signups_14d": [by_day.get(d, 0) for d in range(13, -1, -1)],
        },
        "most_followed": [
            {"iso3": r["iso3"], "name_es": c.name_es if (c := countries.by_iso3(r["iso3"])) else r["iso3"],
             "name_en": c.name_en if c else r["iso3"], "followers": r["n"]}
            for r in top
        ],
        "news": {
            "last_seen": last_seen(conn),
            "items_24h": count("SELECT COALESCE(SUM(n), 0) FROM article_counts WHERE slot >= ?", now - day),
            "countries_24h": count("SELECT COUNT(DISTINCT iso3) FROM article_counts WHERE slot >= ?", now - day),
            "translations": count("SELECT COUNT(*) FROM translations"),
        },
    }


@router.get("/admin/users")
async def admin_users(request: Request, _: User = Depends(require_admin)):
    rows = _db(request).execute(
        "SELECT u.id, u.email, u.role, u.created_at, u.last_login_at, COUNT(f.iso3) AS follows"
        " FROM users u LEFT JOIN follows f ON f.user_id = u.id GROUP BY u.id ORDER BY u.created_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]


def _target(conn, user_id: int, admin: User) -> User:
    target = auth.get_user(conn, user_id)
    if target is None:
        raise HTTPException(404, "Usuario no encontrado")
    if target.id == admin.id:
        # así nunca se queda la web sin administrador por error
        raise HTTPException(409, "No puedes cambiar ni borrar tu propia cuenta desde aquí")
    return target


@router.patch("/admin/users/{user_id}")
async def admin_set_role(user_id: int, body: RoleChange, request: Request, admin: User = Depends(require_admin)):
    if body.role not in auth.ROLES:
        raise HTTPException(422, "Rol no válido")
    conn = _db(request)
    target = _target(conn, user_id, admin)
    conn.execute("UPDATE users SET role = ? WHERE id = ?", (body.role, target.id))
    conn.commit()
    return {"id": target.id, "role": body.role}


@router.delete("/admin/users/{user_id}", status_code=204)
async def admin_delete(user_id: int, request: Request, admin: User = Depends(require_admin)):
    conn = _db(request)
    auth.delete_user(conn, _target(conn, user_id, admin).id)
