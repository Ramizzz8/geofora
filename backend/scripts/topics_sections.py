"""Sección del medio en la URL de la noticia → tema.

Muchas webs ponen la sección en la ruta (/deportes/, /politics/, /wirtschaft/…). Es una
etiqueta que asignó la propia redacción, independiente de las de GDELT, y se usa como
segunda fuente para entrenar el modelo. Solo vale para entrenar: la web clasifica por
el título.
"""
from urllib.parse import urlparse

SECTIONS: dict[str, tuple[str, ...]] = {
    "politica": (
        "politics", "politica", "politik", "politique", "politika", "politiki", "politiek", "polityka",
        "elecciones", "elections", "election", "gobierno", "government", "parlamento", "congreso",
        "us-politics", "uk-politics", "siyaset",
    ),
    "conflicto": (
        "defence", "defense", "military", "militar", "war", "guerra", "conflict", "conflicto", "terrorism",
        "terrorismo", "security", "seguridad-nacional", "ukraine-war", "russia-ukraine-war", "israel-war",
    ),
    "economia": (
        "business", "economia", "economy", "economie", "economics", "wirtschaft", "ekonomi", "ekonomija",
        "ekonomika", "oikonomia", "gazdasag", "markets", "mercados", "finance", "finanzas", "finanzen",
        "money", "dinero", "investing", "aktien", "bisnis", "negocios", "empresas", "companies", "economia-y-negocios",
        "finanse", "biznes", "ekonomia", "talous", "borsa", "bolsa", "stocks", "personal-finance", "real-estate",
    ),
    "sociedad": (
        "crime", "sucesos", "policiales", "policia", "cronaca", "hronika", "faits-divers", "faits-divers-justice",
        "justicia", "justice", "courts", "tribunales", "society", "sociedad", "societe", "drustvo", "gesellschaft",
        "education", "educacion", "educazione", "immigration", "inmigracion", "migracion", "religion",
        "seguridad", "judiciales", "policial", "kriminal", "crimen",
    ),
    "salud": (
        "health", "salud", "sante", "gesundheit", "salute", "zdravlje", "zdrowie", "medicine", "medicina",
        "wellness", "bienestar", "saude", "health-news", "coronavirus",
    ),
    "clima": (
        "environment", "medio-ambiente", "medioambiente", "climate", "clima", "climate-change", "umwelt",
        "ambiente", "environnement", "planeta", "planet", "weather", "tiempo", "meteo", "wetter", "natur",
        "sustainability", "sostenibilidad",
    ),
    "tecnologia": (
        "tech", "technology", "tecnologia", "technologie", "tehnologii", "teknologi", "tehnologija", "technik",
        "science", "ciencia", "scienza", "sciences", "wissenschaft", "wissen", "nauka", "ai", "gadgets",
        "innovation", "innovacion", "digital", "internet", "space", "espacio",
    ),
    "cultura": (
        "entertainment", "culture", "cultura", "kultur", "kultura", "showbiz", "espectaculos", "entretenimiento",
        "celebridades", "famosos", "movies", "cine", "film", "music", "musica", "television", "tv", "arts",
        "books", "libros", "stars", "boulevard", "gente", "celebrity", "celebrities", "kino", "kunst",
        "sport", "sports", "deportes", "deporte", "futbol", "football", "soccer", "spor", "urheilu", "calcio",
        "fussball", "tennis", "cricket", "basketball", "nba", "nfl", "mlb", "nhl", "baseball", "golf", "rugby",
        "formula-1", "f1", "motogp", "ciclismo", "cycling", "esportes", "sportweb", "deportivo", "esport",
        "sporting", "olympics", "boxing", "mma", "athletics", "baloncesto",
    ),
}

_BY_SECTION = {name: topic for topic, names in SECTIONS.items() for name in names}


def section_topic(url: str) -> str | None:
    """Tema de la primera sección reconocible de las tres primeras partes de la ruta."""
    for part in urlparse(url).path.lower().strip("/").split("/")[:3]:
        if part in _BY_SECTION:
            return _BY_SECTION[part]
    return None
