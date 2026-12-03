import time

from app.auth import COOKIE
from app.make_admin import make_admin
from app.news.gdelt import Article
from app.news.store import save_articles, save_counts, save_topic_counts

PASS = "contraseña-segura"


def register(client, email="ana@ejemplo.com", password=PASS):
    return client.post("/api/auth/register", json={"email": email, "password": password, "accept_privacy": True})


def test_register_opens_a_session_with_a_safe_cookie(client):
    r = register(client)
    assert r.status_code == 201
    assert r.json()["email"] == "ana@ejemplo.com" and r.json()["role"] == "user"
    cookie = r.headers["set-cookie"]
    assert f"{COOKIE}=" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
    assert client.get("/api/me").json()["follows"] == []
    # la base de datos no guarda ni la contraseña ni el token
    db = client.app.state.db
    assert PASS not in db.execute("SELECT password_hash FROM users").fetchone()[0]
    assert client.cookies[COOKIE] not in db.execute("SELECT token_hash FROM sessions").fetchone()[0]


def test_register_requires_privacy_and_unique_email(client):
    r = client.post("/api/auth/register", json={"email": "a@ejemplo.com", "password": PASS})
    assert r.status_code == 422
    register(client)
    assert register(client, "ANA@ejemplo.com").status_code == 409


def test_login_logout_and_wrong_password(client):
    register(client)
    client.post("/api/auth/logout", json={})
    assert client.get("/api/me").json() is None
    bad = client.post("/api/auth/login", json={"email": "ana@ejemplo.com", "password": "mala-clave"})
    unknown = client.post("/api/auth/login", json={"email": "nadie@ejemplo.com", "password": "mala-clave"})
    assert bad.status_code == unknown.status_code == 401
    assert bad.json() == unknown.json()  # no revela si el correo existe
    assert client.post("/api/auth/login", json={"email": "Ana@Ejemplo.com", "password": PASS}).status_code == 200
    assert client.get("/api/me").status_code == 200


def test_too_many_failed_logins_are_blocked(client):
    register(client)
    client.post("/api/auth/logout", json={})
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "ana@ejemplo.com", "password": "mala-clave"})
    r = client.post("/api/auth/login", json={"email": "ana@ejemplo.com", "password": PASS})
    assert r.status_code == 429


def test_changes_must_be_json_from_the_same_site(client):
    register(client)
    assert client.put("/api/me/follows/JPN", content="x", headers={"content-type": "text/plain"}).status_code == 415
    r = client.put("/api/me/follows/JPN", json={}, headers={"origin": "https://malvada.example"})
    assert r.status_code == 403
    assert client.put("/api/me/follows/JPN", json={}, headers={"origin": "https://geofora.andresrami.com"}).status_code == 204


def test_follow_unfollow_and_unknown_country(client):
    register(client)
    assert client.put("/api/me/follows/JPN", json={}).status_code == 204
    assert client.put("/api/me/follows/JPN", json={}).status_code == 204  # dos veces no duplica
    assert client.put("/api/me/follows/XXX", json={}).status_code == 404
    assert client.get("/api/me").json()["follows"] == ["JPN"]
    client.request("DELETE", "/api/me/follows/JPN", json={})
    assert client.get("/api/me").json()["follows"] == []


def test_follow_needs_a_session(client):
    assert client.put("/api/me/follows/JPN", json={}).status_code == 401


def test_feed_shows_followed_countries_and_what_is_new(client):
    register(client)
    client.put("/api/me/follows/JPN", json={})
    db, now = client.app.state.db, time.time()
    save_counts(db, now - 3600, "en", {"JPN": 7})
    save_topic_counts(db, now - 3600, "en", {("JPN", "economia"): 5, ("JPN", "salud"): 2})
    save_articles(db, "JPN", [Article(f"https://x/{i}", f"Noticia {i}", "es", "x.com", "", now - 60 * i) for i in range(5)])
    body = client.get("/api/me/feed").json()
    assert body["last_visit"] is None  # primera visita: aún no hay «nuevas»
    (jp,) = body["countries"]
    assert (jp["slug"], jp["news_24h"], jp["top_topic"], jp["new_since_last_visit"]) == ("japon", 7, "economia", None)
    assert len(jp["articles"]) == 3
    # en una visita posterior (más de media hora después) se cuentan las nuevas
    db.execute("UPDATE users SET last_feed_at = ?", (now - 2 * 3600,))
    db.commit()
    save_counts(db, now - 600, "tr", {"JPN": 4})
    again = client.get("/api/me/feed").json()
    assert again["countries"][0]["new_since_last_visit"] == 11


def test_change_password_closes_other_sessions(client):
    register(client)
    other = client.app.state.db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    client.post("/api/auth/login", json={"email": "ana@ejemplo.com", "password": PASS})  # segunda sesión
    assert client.post("/api/me/password", json={"current_password": "mala", "new_password": "nueva-clave-1"}).status_code == 403
    assert client.post("/api/me/password", json={"current_password": PASS, "new_password": "corta"}).status_code == 422
    assert client.post("/api/me/password", json={"current_password": PASS, "new_password": "nueva-clave-1"}).status_code == 204
    assert client.app.state.db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == other
    assert client.get("/api/me").status_code == 200  # la sesión actual sigue abierta


def test_export_and_delete_account(client):
    register(client)
    client.put("/api/me/follows/JPN", json={})
    r = client.get("/api/me/export")
    assert "attachment" in r.headers["content-disposition"]
    data = r.json()
    assert data["account"]["email"] == "ana@ejemplo.com" and data["follows"][0]["iso3"] == "JPN"
    assert "password" not in r.text
    assert client.request("DELETE", "/api/me", json={"password": "mala"}).status_code == 403
    assert client.request("DELETE", "/api/me", json={"password": PASS}).status_code == 204
    db = client.app.state.db
    assert [db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("users", "sessions", "follows")] == [0, 0, 0]
    assert client.get("/api/me").json() is None


def test_admin_panel_is_only_for_admins(client, settings):
    register(client, "jefa@ejemplo.com")
    assert client.get("/api/admin/stats").status_code == 403
    assert make_admin(settings.db_path, "Jefa@ejemplo.com")
    assert not make_admin(settings.db_path, "nadie@ejemplo.com")
    stats = client.get("/api/admin/stats").json()
    assert stats["users"]["total"] == 1 and stats["users"]["admins"] == 1
    assert stats["users"]["signups_14d"][-1] == 1 and len(stats["users"]["signups_14d"]) == 14


def test_admin_manages_other_users_but_not_itself(client, settings):
    register(client, "ana@ejemplo.com")
    client.put("/api/me/follows/JPN", json={})
    client.post("/api/auth/logout", json={})
    register(client, "jefa@ejemplo.com")
    make_admin(settings.db_path, "jefa@ejemplo.com")
    users = {u["email"]: u for u in client.get("/api/admin/users").json()}
    ana, jefa = users["ana@ejemplo.com"], users["jefa@ejemplo.com"]
    assert ana["follows"] == 1 and "password_hash" not in ana
    assert client.get("/api/admin/stats").json()["most_followed"][0]["iso3"] == "JPN"
    assert client.patch(f"/api/admin/users/{jefa['id']}", json={"role": "user"}).status_code == 409
    assert client.request("DELETE", f"/api/admin/users/{jefa['id']}", json={}).status_code == 409
    assert client.patch(f"/api/admin/users/{ana['id']}", json={"role": "jefe"}).status_code == 422
    assert client.patch(f"/api/admin/users/{ana['id']}", json={"role": "admin"}).json()["role"] == "admin"
    assert client.request("DELETE", f"/api/admin/users/{ana['id']}", json={}).status_code == 204
    assert [u["email"] for u in client.get("/api/admin/users").json()] == ["jefa@ejemplo.com"]


def test_last_admin_cannot_delete_own_account(client, settings):
    register(client, "jefa@ejemplo.com")
    make_admin(settings.db_path, "jefa@ejemplo.com")
    assert client.request("DELETE", "/api/me", json={"password": PASS}).status_code == 409
