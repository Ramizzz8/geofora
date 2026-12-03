import time

from app.news.gdelt import Article
from app.news.store import save_articles, save_counts


def test_news_empty_country_returns_empty_list(client):
    r = client.get("/api/country/tuvalu/news")
    assert r.status_code == 200
    assert r.json()["articles"] == []


def test_news_returns_articles(client):
    now = time.time()
    save_articles(client.app.state.db, "JPN", [Article("https://x/1", "Tokyo news", "en", "x.com", "Japan", now - 60)])
    body = client.get("/api/country/japon/news").json()
    assert body["range"] == "7d"
    a = body["articles"][0]
    assert a["title_original"] == "Tokyo news"
    assert a["domain"] == "x.com"
    assert set(a) >= {"url", "title", "title_original", "language", "translated", "domain", "seen_at"}


def test_news_unknown_country_404(client):
    assert client.get("/api/country/narnia/news").status_code == 404


def test_heatmap(client):
    now = time.time()
    save_counts(client.app.state.db, now - 60, "en", {"JPN": 1})
    body = client.get("/api/heatmap").json()
    assert body["counts"] == {"JPN": 1}
    assert "updated_at" in body


def test_news_includes_image(client):
    now = time.time()
    save_articles(client.app.state.db, "JPN", [Article("https://x/9", "Foto", "en", "x.com", "", now - 60, image="https://img/9.jpg")])
    a = client.get("/api/country/japon/news").json()["articles"][0]
    assert a["image"] == "https://img/9.jpg"


def _spanish_article(client):
    save_articles(client.app.state.db, "JPN", [Article("https://x/5", "Hola", "es", "x.com", "", time.time() - 60)])


class _Upper:
    async def translate(self, texts, source, target):
        return [f"{target}:{t}" for t in texts]


def test_news_lang_param_selects_target(client):
    _spanish_article(client)
    client.app.state.translator = _Upper()
    assert client.get("/api/country/japon/news?lang=en").json()["articles"][0]["title"] == "en:Hola"
    assert client.get("/api/country/japon/news").json()["articles"][0]["title"] == "Hola"


def test_news_unknown_lang_falls_back_to_spanish(client):
    _spanish_article(client)
    client.app.state.translator = _Upper()
    r = client.get("/api/country/japon/news?lang=xx")
    assert r.status_code == 200
    assert r.json()["articles"][0]["title"] == "Hola"


def test_regions_and_news_of_one_region(client):
    from app.news.store import save_region_counts
    now = time.time()
    db = client.app.state.db
    save_region_counts(db, now - 60, "en", {("JPN", "JA40"): 2})
    save_articles(db, "JPN", [
        Article("https://x/t", "Tokio", "en", "x.com", "", now - 60, regions=("JA40",)),
        Article("https://x/o", "Osaka", "en", "x.com", "", now - 60, regions=("JA32",)),
    ])
    assert client.get("/api/country/japon/regions").json() == {"counts": {"JA40": 2}}
    body = client.get("/api/country/japon/news?region=JA40,JA01").json()
    assert [a["title"] for a in body["articles"]] == ["Tokio"]
    assert client.get("/api/country/japon/news?region=x' OR 1").status_code == 422


def test_topics_filter_news_and_heatmap(client):
    from app.news.store import save_topic_counts

    db, now = client.app.state.db, time.time()
    save_topic_counts(db, now - 60, "en", {("JPN", "salud"): 4})
    save_articles(db, "JPN", [
        Article("https://x/s", "Hospital", "en", "x.com", "", now - 60, topic="salud"),
        Article("https://x/c", "Concierto", "en", "x.com", "", now - 60, topic="cultura"),
    ])
    assert client.get("/api/country/japon/topics").json() == {"counts": {"salud": 4}}
    assert client.get("/api/heatmap?topic=salud").json()["counts"] == {"JPN": 4}
    body = client.get("/api/country/japon/news?topic=salud").json()
    assert [(a["title"], a["topic"]) for a in body["articles"]] == [("Hospital", "salud")]
    assert client.get("/api/country/japon/news?topic=deportes").status_code == 422
    assert client.get("/api/heatmap?topic=x").status_code == 422
