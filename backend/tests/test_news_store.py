import pytest

from app.db import connect, init_db
from app.news.gdelt import Article
from app.news.store import heatmap, prune, recent_articles, save_articles, save_counts

NOW = 1_800_000_000.0
H = 3600


@pytest.fixture
def conn(tmp_path):
    c = connect(str(tmp_path / "n.db"))
    init_db(c)
    return c


def art(i, age_h, country="Spain", lang="es"):
    return Article(f"https://x/{i}", f"titular {i}", lang, "x.com", country, NOW - age_h * H)


def test_widens_to_7d_when_few_recent(conn):
    save_articles(conn, "AFG", [art(i, 10) for i in range(3)] + [art(100 + i, 5 * 24) for i in range(10)])
    arts, rng = recent_articles(conn, "AFG", NOW)
    assert rng == "7d"
    assert len(arts) == 13


def test_keeps_48h_when_enough(conn):
    save_articles(conn, "AFG", [art(i, 10) for i in range(6)] + [art(100 + i, 5 * 24) for i in range(10)])
    arts, rng = recent_articles(conn, "AFG", NOW)
    assert rng == "48h"
    assert len(arts) == 6


def test_caps_at_20_and_most_relevant_first(conn):
    from dataclasses import replace
    save_articles(conn, "AFG", [art(i, 1 + i * 0.1) for i in range(30)] + [replace(art(999, 40), score=5)])
    arts, _ = recent_articles(conn, "AFG", NOW)
    assert len(arts) == 20
    assert arts[0].url == "https://x/999"
    assert arts[1].url == "https://x/0"


def test_upsert_by_url(conn):
    save_articles(conn, "AFG", [art(1, 1)])
    save_articles(conn, "AFG", [art(1, 1)])
    assert len(recent_articles(conn, "AFG", NOW)[0]) == 1


def test_heatmap_sums_counts_of_last_24h(conn):
    save_counts(conn, NOW - 2 * H, "en", {"AFG": 3, "JPN": 1})
    save_counts(conn, NOW - 2 * H, "tr", {"JPN": 4})
    save_counts(conn, NOW - 30 * H, "en", {"AFG": 9})
    assert heatmap(conn, NOW) == {"AFG": 3, "JPN": 5}


def test_prune_removes_old(conn):
    save_articles(conn, "AFG", [art(1, 1), art(2, 8 * 24)])
    prune(conn, NOW - 7 * 24 * H)
    assert [a.url for a in recent_articles(conn, "AFG", NOW + 0)[0]] == ["https://x/1"]


def test_same_url_stored_for_each_country(conn):
    a = art(1, 1)
    save_articles(conn, "FRA", [a])
    save_articles(conn, "DEU", [a])
    assert len(recent_articles(conn, "FRA", NOW)[0]) == 1
    assert len(recent_articles(conn, "DEU", NOW)[0]) == 1


def test_same_title_from_different_urls_shown_once(conn):
    from dataclasses import replace
    a = art(1, 1)
    save_articles(conn, "AFG", [a, replace(a, url="https://mirror/1", title="Titular  1")] + [art(i, 2) for i in range(2, 8)])
    arts, _ = recent_articles(conn, "AFG", NOW)
    assert [x.url for x in arts].count("https://mirror/1") + [x.url for x in arts].count("https://x/1") == 1
    assert len(arts) == 7


def test_filters_by_any_code_of_the_region(conn):
    from dataclasses import replace
    save_articles(conn, "ESP", [
        replace(art(1, 1), regions=("SP29",)),
        replace(art(2, 1), regions=("SP56", "SP29")),
        replace(art(3, 1), regions=("SP60",)),
        replace(art(4, 1), regions=("SP290",)),  # no confunde códigos que empiezan igual
    ])
    assert {a.url for a in recent_articles(conn, "ESP", NOW, regions=["SP29"])[0]} == {"https://x/1", "https://x/2"}
    assert {a.url for a in recent_articles(conn, "ESP", NOW, regions=["SP60", "SP56"])[0]} == {"https://x/2", "https://x/3"}
    assert recent_articles(conn, "ESP", NOW, regions=["SP29"])[0][0].regions in {("SP29",), ("SP56", "SP29")}


def test_region_heatmap_sums_last_24h_of_one_country(conn):
    from app.news.store import region_heatmap, save_region_counts
    save_region_counts(conn, NOW - 2 * H, "en", {("ESP", "SP29"): 3, ("ESP", "SP56"): 1, ("COL", "CO02"): 5})
    save_region_counts(conn, NOW - 2 * H, "tr", {("ESP", "SP29"): 2})
    save_region_counts(conn, NOW - 30 * H, "en", {("ESP", "SP56"): 9})
    assert region_heatmap(conn, "ESP", NOW) == {"SP29": 5, "SP56": 1}
    prune(conn, NOW - 24 * H)
    assert conn.execute("SELECT COUNT(*) FROM region_counts").fetchone()[0] == 4  # solo se borra la de hace 30 h


def test_old_database_gets_the_regions_column_and_keeps_its_news(tmp_path):
    c = connect(str(tmp_path / "old.db"))
    c.execute("CREATE TABLE articles (url TEXT NOT NULL, iso3 TEXT NOT NULL, title TEXT NOT NULL, language TEXT NOT NULL,"
              " domain TEXT NOT NULL, source_country TEXT NOT NULL, seen_at REAL NOT NULL, score INTEGER NOT NULL DEFAULT 0,"
              " image TEXT, PRIMARY KEY (url, iso3))")
    c.execute("INSERT INTO articles VALUES ('https://x/1', 'AFG', 't', 'en', 'x.com', '', ?, 1, NULL)", (NOW,))
    init_db(c)
    (a,), _ = recent_articles(c, "AFG", NOW)
    assert a.regions == ()


def test_filters_by_topic_and_counts_topics(conn):
    from app.news.store import save_topic_counts, topic_breakdown

    save_articles(conn, "AFG", [
        Article("https://x/p", "voto", "es", "x.com", "", NOW - H, topic="politica"),
        Article("https://x/e", "bolsa", "es", "x.com", "", NOW - H, topic="economia"),
    ])
    arts, _ = recent_articles(conn, "AFG", NOW, topic="economia")
    assert [a.title for a in arts] == ["bolsa"] and arts[0].topic == "economia"
    save_topic_counts(conn, NOW - H, "en", {("AFG", "politica"): 3, ("ESP", "politica"): 1, ("AFG", "salud"): 2})
    save_topic_counts(conn, NOW - 30 * H, "en", {("AFG", "politica"): 50})  # fuera de las 24 h
    assert topic_breakdown(conn, "AFG", NOW) == {"politica": 3, "salud": 2}
    assert heatmap(conn, NOW, topic="politica") == {"AFG": 3, "ESP": 1}
    prune(conn, NOW)
    assert topic_breakdown(conn, "AFG", NOW + 1) == {}
