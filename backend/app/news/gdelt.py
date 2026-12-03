from dataclasses import dataclass


@dataclass
class Article:
    url: str
    title: str
    language: str  # ISO 639-1, o "und" si se desconoce
    domain: str
    source_country: str
    seen_at: float
    image: str | None = None  # foto principal de la noticia (solo https)
    score: int = 0  # lugares del país que menciona la noticia: más alto = más relevante
    regions: tuple[str, ...] = ()  # códigos FIPS de las regiones del país que menciona (SP29…)
    topic: str = ""  # uno de app.topics.TOPICS, o "" si no se le pudo asignar
