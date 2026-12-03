import sqlite3
from dataclasses import dataclass

from app.news.gdelt import Article

HOUR = 3600
MAX_ARTICLES = 20


@dataclass
class ArticleOut:
    url: str
    title: str
    title_original: str
    language: str
    translated: bool
    domain: str
    seen_at: float
    image: str | None = None
    topic: str = ""

    @classmethod
    def untranslated(cls, a: Article) -> "ArticleOut":
        return cls(a.url, a.title, a.title, a.language, False, a.domain, a.seen_at, a.image, a.topic)


def save_articles(conn: sqlite3.Connection, iso3: str, articles: list[Article]) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO articles"
        " (url, iso3, title, language, domain, source_country, seen_at, score, image, regions, topic)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(a.url, iso3, a.title, a.language, a.domain, a.source_country, a.seen_at, a.score, a.image, " ".join(a.regions),
          a.topic)
         for a in articles],
    )
    conn.commit()


def save_counts(conn: sqlite3.Connection, slot: float, stream: str, counts: dict[str, int]) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO article_counts (iso3, slot, stream, n) VALUES (?, ?, ?, ?)",
        [(iso3, slot, stream, n) for iso3, n in counts.items()],
    )
    conn.commit()


def save_region_counts(conn: sqlite3.Connection, slot: float, stream: str, counts: dict[tuple[str, str], int]) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO region_counts (iso3, code, slot, stream, n) VALUES (?, ?, ?, ?, ?)",
        [(iso3, code, slot, stream, n) for (iso3, code), n in counts.items()],
    )
    conn.commit()


def save_topic_counts(conn: sqlite3.Connection, slot: float, stream: str, counts: dict[tuple[str, str], int]) -> None:
    conn.executemany(
        "INSERT OR REPLACE INTO topic_counts (iso3, topic, slot, stream, n) VALUES (?, ?, ?, ?, ?)",
        [(iso3, topic, slot, stream, n) for (iso3, topic), n in counts.items()],
    )
    conn.commit()


def prune(conn: sqlite3.Connection, older_than: float) -> None:
    conn.execute("DELETE FROM articles WHERE seen_at < ?", (older_than,))
    conn.execute("DELETE FROM article_counts WHERE slot < ?", (older_than,))
    conn.execute("DELETE FROM region_counts WHERE slot < ?", (older_than,))
    conn.execute("DELETE FROM topic_counts WHERE slot < ?", (older_than,))
    conn.commit()


def _query(conn, iso3: str, since: float, regions: list[str] | None = None, topic: str | None = None) -> list[Article]:
    conditions, params = ["iso3 = ?", "seen_at >= ?"], [iso3, since]
    if regions:
        # una región puede tener varios códigos: vale con que la noticia mencione uno
        conditions.append("(" + " OR ".join(["(' ' || regions || ' ') LIKE ?"] * len(regions)) + ")")
        params += [f"% {r} %" for r in regions]
    if topic:
        conditions.append("topic = ?")
        params.append(topic)
    rows = conn.execute(
        "SELECT url, title, language, domain, source_country, seen_at, score, image, regions, topic FROM articles"
        f" WHERE {' AND '.join(conditions)} ORDER BY score DESC, seen_at DESC LIMIT ?",
        (*params, MAX_ARTICLES * 3),
    ).fetchall()
    # muchos medios republican la misma noticia con otra URL: se muestra una vez
    out, seen = [], set()
    for r in rows:
        key = " ".join(r["title"].lower().split())
        if key not in seen:
            seen.add(key)
            out.append(Article(**{**dict(r), "regions": tuple(r["regions"].split())}))
    return out[:MAX_ARTICLES]


def recent_articles(
    conn: sqlite3.Connection,
    iso3: str,
    now: float,
    min_count: int = 5,
    regions: list[str] | None = None,
    topic: str | None = None,
) -> tuple[list[Article], str]:
    recent = _query(conn, iso3, now - 48 * HOUR, regions, topic)
    if len(recent) >= min_count:
        return recent, "48h"
    return _query(conn, iso3, now - 7 * 24 * HOUR, regions, topic), "7d"


def heatmap(conn: sqlite3.Connection, now: float, topic: str | None = None) -> dict[str, int]:
    if topic:
        rows = conn.execute(
            "SELECT iso3, SUM(n) AS n FROM topic_counts WHERE topic = ? AND slot >= ? GROUP BY iso3",
            (topic, now - 24 * HOUR),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT iso3, SUM(n) AS n FROM article_counts WHERE slot >= ? GROUP BY iso3",
            (now - 24 * HOUR,),
        ).fetchall()
    return {r["iso3"]: r["n"] for r in rows}


def region_heatmap(conn: sqlite3.Connection, iso3: str, now: float) -> dict[str, int]:
    rows = conn.execute(
        "SELECT code, SUM(n) AS n FROM region_counts WHERE iso3 = ? AND slot >= ? GROUP BY code",
        (iso3, now - 24 * HOUR),
    ).fetchall()
    return {r["code"]: r["n"] for r in rows}


def country_count(conn: sqlite3.Connection, iso3: str, since: float) -> int:
    """Noticias de un país desde un momento (todas, no solo las guardadas)."""
    row = conn.execute("SELECT SUM(n) FROM article_counts WHERE iso3 = ? AND slot >= ?", (iso3, since)).fetchone()
    return row[0] or 0


def topic_breakdown(conn: sqlite3.Connection, iso3: str, now: float) -> dict[str, int]:
    """Noticias de las últimas 24 h de un país, por tema."""
    rows = conn.execute(
        "SELECT topic, SUM(n) AS n FROM topic_counts WHERE iso3 = ? AND slot >= ? GROUP BY topic",
        (iso3, now - 24 * HOUR),
    ).fetchall()
    return {r["topic"]: r["n"] for r in rows}


def last_seen(conn: sqlite3.Connection) -> float | None:
    return conn.execute("SELECT MAX(seen_at) FROM articles").fetchone()[0]
