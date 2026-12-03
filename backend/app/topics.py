"""Temas de las noticias.

Dos clasificadores con la misma salida (uno de TOPICS o None):

- Reglas: convierten las etiquetas de temas de GDELT (V2Themes) en nuestros temas.
  Es la base con la que se compara el modelo propio.
- Modelo propio: regresión logística sobre n-gramas de caracteres del título,
  entrenada con scripts/topics_train.py. Se guarda como JSON y se aplica aquí en
  Python puro, sin scikit-learn en producción.
"""
import gzip
import json
import math
import re
import unicodedata
from pathlib import Path

TOPICS = ("politica", "conflicto", "economia", "sociedad", "salud", "clima", "tecnologia", "cultura")

# (etiqueta de GDELT, tema, peso). Una etiqueta que acaba en * vale para todas las que
# empiezan así. Las más genéricas (MEDICAL, EDUCATION…) pesan poco porque GDELT las
# pone casi en cualquier noticia; las muy frecuentes y sin tema claro no aparecen.
THEME_RULES: tuple[tuple[str, str, float], ...] = (
    # política
    ("ELECTION*", "politica", 3), ("LEGISLATION", "politica", 1.5), ("EPU_POLICY_CONGRESS", "politica", 2),
    ("EPU_POLICY_LAWMAKERS", "politica", 2), ("TAX_POLITICAL_PARTY*", "politica", 2), ("DEMOCRACY", "politica", 1.5),
    ("CONSTITUTIONAL", "politica", 1.5), ("RESIGNATION", "politica", 1.5), ("APPOINTMENT", "politica", 1),
    ("TAX_FNCACT_PRESIDENT", "politica", 0.7), ("TAX_FNCACT_PRIME_MINISTER", "politica", 1.5),
    ("TAX_FNCACT_MINISTER", "politica", 0.7), ("TAX_FNCACT_CANDIDATE*", "politica", 2),
    ("TAX_FNCACT_SENATOR", "politica", 2), ("TAX_FNCACT_LAWMAKERS", "politica", 2),
    ("TAX_FNCACT_POLITICIAN*", "politica", 1.5), ("WB_2473_DIPLOMACY_AND_NEGOTIATIONS", "politica", 1.5),
    ("TAX_FNCACT_AMBASSADOR", "politica", 1.5), ("SANCTIONS", "politica", 1.5), ("CORRUPTION", "politica", 1.5),
    ("PROTEST", "politica", 1), ("IMPEACHMENT", "politica", 3), ("REFERENDUM", "politica", 3),
    ("USPEC_POLITICS_GENERAL1", "politica", 0.3), ("GENERAL_GOVERNMENT", "politica", 0.3),
    # conflicto y seguridad
    ("ARMEDCONFLICT", "conflicto", 3), ("MILITARY", "conflicto", 2), ("TERROR", "conflicto", 3),
    ("WB_2462_POLITICAL_VIOLENCE_AND_WAR", "conflicto", 2.5), ("CEASEFIRE", "conflicto", 3),
    ("TAX_WEAPONS*", "conflicto", 1), ("TAX_FNCACT_SOLDIER*", "conflicto", 2), ("TAX_FNCACT_TROOPS", "conflicto", 2),
    ("TAX_MILITARY_TITLE*", "conflicto", 1), ("DRONES", "conflicto", 1.5), ("EXTREMISM", "conflicto", 2),
    ("REBELLION", "conflicto", 3), ("SUICIDE_ATTACK", "conflicto", 3), ("WB_2510_WAR_CRIMES", "conflicto", 2),
    ("WB_2471_PEACEKEEPING", "conflicto", 1), ("UNREST_BELLIGERENT", "conflicto", 1), ("MILITARY_COOPERATION", "conflicto", 2),
    # economía
    ("ECON_*", "economia", 2), ("ECON_STOCKMARKET", "economia", 3), ("ECON_INFLATION", "economia", 3),
    ("ECON_INTEREST_RATES", "economia", 3), ("ECON_CENTRALBANK", "economia", 3), ("EPU_ECONOMY", "economia", 1),
    ("WB_698_TRADE", "economia", 1.5), ("TAX_FNCACT_CEO", "economia", 1.5), ("TAX_FNCACT_INVESTOR*", "economia", 2),
    ("TAX_FNCACT_CHIEF_EXECUTIVE", "economia", 1.5), ("ENV_OIL", "economia", 1.5), ("ENV_NATURALGAS", "economia", 1.5),
    ("WB_1281_MANUFACTURING", "economia", 1), ("UNEMPLOYMENT", "economia", 2), ("WB_2670_JOBS", "economia", 0.5),
    ("STRIKE", "economia", 1.5), ("TOURISM", "economia", 1), ("TAX_ECON_PRICE", "economia", 0.3),
    # sociedad: justicia, crimen, migración, educación, religión
    ("SOC_GENERALCRIME", "sociedad", 2), ("CRIME_*", "sociedad", 2), ("ARREST", "sociedad", 2),
    ("TRIAL", "sociedad", 1.5), ("TAX_FNCACT_POLICE", "sociedad", 1), ("TAX_FNCACT_PROSECUTOR*", "sociedad", 1.5),
    ("TAX_FNCACT_JUDGE*", "sociedad", 1), ("ORGANIZED_CRIME", "sociedad", 2), ("DRUG_TRADE", "sociedad", 2),
    ("RAPE", "sociedad", 3), ("IMMIGRATION", "sociedad", 3), ("REFUGEES", "sociedad", 3),
    ("EDUCATION", "sociedad", 0.5), ("TAX_FNCACT_STUDENTS", "sociedad", 1), ("TAX_FNCACT_TEACHER*", "sociedad", 1.5),
    ("RELIGION", "sociedad", 1.5), ("TAX_RELIGION*", "sociedad", 0.5), ("DISCRIMINATION", "sociedad", 2),
    ("LGBT", "sociedad", 3), ("POVERTY", "sociedad", 1.5), ("TRAFFIC", "sociedad", 1),
    ("WB_2203_HUMAN_RIGHTS", "sociedad", 1),
    # salud
    ("TAX_DISEASE_*", "salud", 1), ("HEALTH_PANDEMIC", "salud", 3), ("HEALTH_VACCINATION", "salud", 3),
    ("WB_2167_PANDEMICS", "salud", 2), ("WB_1406_DISEASES", "salud", 1), ("WB_635_PUBLIC_HEALTH", "salud", 1),
    ("EPU_CATS_HEALTHCARE", "salud", 2), ("UNGP_HEALTHCARE", "salud", 1.5), ("WB_1431_CANCER", "salud", 2),
    ("WB_1350_PHARMACEUTICALS", "salud", 1), ("TAX_FNCACT_DOCTOR*", "salud", 1), ("TAX_FNCACT_NURSE*", "salud", 1.5),
    ("SOC_POINTSOFINTEREST_HOSPITAL*", "salud", 1), ("MEDICAL", "salud", 0.5), ("GENERAL_HEALTH", "salud", 0.5),
    # clima, medio ambiente y desastres naturales
    ("NATURAL_DISASTER_*", "clima", 2.5), ("ENV_CLIMATECHANGE", "clima", 3), ("UNGP_CLIMATE_CHANGE_ACTION", "clima", 2),
    ("WB_567_CLIMATE_CHANGE", "clima", 2), ("WB_571_CLIMATE_SCIENCE", "clima", 2), ("ENV_DEFORESTATION", "clima", 3),
    ("ENV_SPECIESENDANGERED", "clima", 3), ("ENV_POACHING", "clima", 2), ("ENV_GREEN", "clima", 1.5),
    ("ENV_SOLAR", "clima", 1.5), ("ENV_WINDPOWER", "clima", 1.5), ("WB_601_POLLUTION_MANAGEMENT", "clima", 2),
    ("CRISISLEX_O01_WEATHER", "clima", 1.5), ("DISASTER_FIRE", "clima", 1), ("WB_590_ECOSYSTEMS", "clima", 0.5),
    # ciencia y tecnología
    ("SCIENCE", "tecnologia", 2), ("SOC_EMERGINGTECH", "tecnologia", 2.5), ("TECH_*", "tecnologia", 2.5),
    ("CYBER_ATTACK", "tecnologia", 3), ("WB_670_ICT_SECURITY", "tecnologia", 1.5), ("WB_2120_SATELLITES", "tecnologia", 2),
    ("TAX_FNCACT_ASTRONAUT*", "tecnologia", 3), ("WB_662_SOCIAL_MEDIA", "tecnologia", 1),
    ("WB_286_TELECOMMUNICATIONS_AND_BROADBAND_ACCESS", "tecnologia", 1),
    ("WB_133_INFORMATION_AND_COMMUNICATION_TECHNOLOGIES", "tecnologia", 0.3),
    # cultura y deporte
    ("TAX_FNCACT_ACTOR*", "cultura", 2.5), ("TAX_FNCACT_ACTRESS*", "cultura", 2.5), ("TAX_FNCACT_ARTIST*", "cultura", 2),
    ("TAX_FNCACT_SINGER*", "cultura", 2.5), ("TAX_FNCACT_MUSICIAN*", "cultura", 2.5), ("TAX_FNCACT_RAPPER*", "cultura", 2.5),
    ("TAX_FNCACT_COMEDIAN*", "cultura", 2.5), ("TAX_FNCACT_FILMMAKER*", "cultura", 2.5), ("TAX_FNCACT_AUTHOR*", "cultura", 1),
    ("TAX_FNCACT_WRITER*", "cultura", 1), ("TAX_FNCACT_POET*", "cultura", 2), ("TAX_FNCACT_ATHLETE*", "cultura", 3),
    ("TAX_FNCACT_PLAYER*", "cultura", 2.5), ("TAX_FNCACT_COACH*", "cultura", 2.5), ("TAX_FNCACT_FOOTBALLER*", "cultura", 3),
    ("TAX_FNCACT_CHAMPION*", "cultura", 2.5), ("WB_1765_CULTURE_HERITAGE", "cultura", 1), ("GEN_HOLIDAY", "cultura", 0.5),
)

MIN_SCORE = 2.0  # por debajo, ningún tema destaca lo bastante


def parse_themes(v2themes: str) -> dict[str, list[int]]:
    """Campo V2Themes del GKG → {etiqueta: [veces, posición de la primera en el texto]}.
    'ELECTION,120;KILL,40;ELECTION,300' → {'ELECTION': [2, 120], 'KILL': [1, 40]}"""
    out: dict[str, list[int]] = {}
    for item in v2themes.split(";"):
        name, _, offset = item.partition(",")
        if not name:
            continue
        pos = int(offset) if offset.isdigit() else 10**9
        if name in out:
            out[name][0] += 1
            out[name][1] = min(out[name][1], pos)
        else:
            out[name] = [1, pos]
    return out


def _rule_index():
    exact, prefixes = {}, []
    for name, topic, weight in THEME_RULES:
        if name.endswith("*"):
            prefixes.append((name[:-1], topic, weight))
        else:
            exact[name] = (topic, weight)
    # las reglas exactas mandan sobre los prefijos (ECON_STOCKMARKET pesa más que ECON_*)
    return exact, sorted(prefixes, key=lambda p: -len(p[0]))


_EXACT, _PREFIXES = _rule_index()


def _rule_for(theme: str) -> tuple[str, float] | None:
    if theme in _EXACT:
        return _EXACT[theme]
    for prefix, topic, weight in _PREFIXES:
        if theme.startswith(prefix):
            return topic, weight
    return None


def rule_scores(themes: dict[str, list[int]]) -> dict[str, float]:
    """themes: {etiqueta: [veces, posición de la primera]}. Cuenta más una etiqueta
    que se repite y una que sale al principio del texto (donde está lo principal)."""
    scores: dict[str, float] = {}
    for theme, (count, first) in themes.items():
        rule = _rule_for(theme)
        if rule:
            topic, weight = rule
            boost = 1 + 1 / (1 + first / 500)
            scores[topic] = scores.get(topic, 0) + weight * (1 + math.log(count)) * boost
    return scores


def classify_by_rules(themes: dict[str, list[int]]) -> str | None:
    scores = rule_scores(themes)
    if not scores:
        return None
    topic, best = max(scores.items(), key=lambda kv: kv[1])
    return topic if best >= MIN_SCORE else None


# ---------------------------------------------------------------- modelo propio

_SPACES = re.compile(r"\s+")


def normalize(title: str) -> str:
    text = unicodedata.normalize("NFKC", title).lower()
    return _SPACES.sub(" ", text).strip()


def features(title: str) -> list[str]:
    """N-gramas de 2 a 4 caracteres dentro de cada palabra y las palabras enteras. Los
    caracteres funcionan en cualquier idioma, también en los que no separan palabras."""
    text = normalize(title)
    out = []
    for word in text.split(" "):
        if len(word) > 1:
            out.append("w:" + word)
        padded = f" {word} "
        for n in (2, 3, 4):
            out.extend(padded[i:i + n] for i in range(len(padded) - n + 1))
    return out


class Model:
    """Modelo exportado por scripts/topics_train.py: vocabulario con su idf y un peso por
    tema para cada rasgo. Predice como TfidfVectorizer(sublinear_tf, norma l2) +
    LogisticRegression de scikit-learn."""

    def __init__(self, data: dict):
        self.topics: list[str] = data["topics"]
        self.min_prob: float = data["min_prob"]
        self.intercept: list[float] = data["intercept"]
        self.vocab: dict[str, tuple[float, list[float]]] = {
            feat: (idf, weights) for feat, idf, weights in data["features"]
        }

    @classmethod
    def load(cls, path: Path) -> "Model":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return cls(json.load(f))

    def probabilities(self, title: str) -> dict[str, float]:
        counts: dict[str, int] = {}
        for feat in features(title):
            if feat in self.vocab:
                counts[feat] = counts.get(feat, 0) + 1
        values = {feat: (1 + math.log(n)) * self.vocab[feat][0] for feat, n in counts.items()}
        norm = math.sqrt(sum(v * v for v in values.values())) or 1.0
        logits = list(self.intercept)
        for feat, v in values.items():
            for k, w in enumerate(self.vocab[feat][1]):
                logits[k] += w * v / norm
        top = max(logits)
        exps = [math.exp(x - top) for x in logits]
        total = sum(exps)
        return {t: e / total for t, e in zip(self.topics, exps)}

    def classify(self, title: str) -> str | None:
        probs = self.probabilities(title)
        topic, p = max(probs.items(), key=lambda kv: kv[1])
        return topic if p >= self.min_prob else None


def classify(model: Model | None, title: str, themes: dict[str, list[int]]) -> str | None:
    """Lo que usa la web: el modelo; cuando duda, las reglas; si tampoco, sin tema.
    La combinación se eligió con datos de desarrollo (secciones de los medios), no con
    los titulares etiquetados a mano, que solo sirven para la evaluación final."""
    if model:
        topic = model.classify(title)
        if topic:
            return topic
    return classify_by_rules(themes)
