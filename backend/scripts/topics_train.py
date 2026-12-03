"""Entrena el clasificador de temas y lo exporta para la web.

Uso: python -m scripts.topics_train DATOS_DIR [--out data/topics/model.json.gz]

Etiquetas de entrenamiento (supervisión débil, sin etiquetar nada a mano):
1. La sección del medio en la URL (/deportes/, /politics/…), si la hay.
2. Si no, el tema de las reglas sobre las etiquetas de GDELT, solo cuando gana con
   claridad (puntuación alta y el doble que el segundo tema).
Las noticias que no cumplen ninguna de las dos no se usan.

El modelo solo ve el título: así aprende a clasificar a partir de lo que lee el
usuario, y no hereda tal cual los fallos de las etiquetas de GDELT.
"""
import argparse
import gzip
import json
import random
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.topics import TOPICS, features, rule_scores
from scripts.topics_sections import section_topic

MAX_PER_TOPIC = 20000  # que los temas más frecuentes no ahoguen a los demás
CONFIDENT_SCORE = 5.0
MIN_PROB = 0.35  # por debajo, la noticia se queda sin tema
SEED = 7


def weak_label(row: dict) -> tuple[str | None, str]:
    """Tema y de dónde sale: 'seccion', 'reglas' o ''."""
    topic = section_topic(row["url"])
    if topic:
        return topic, "seccion"
    scores = sorted(rule_scores(row["themes"]).items(), key=lambda kv: -kv[1])
    if scores and scores[0][1] >= CONFIDENT_SCORE and (len(scores) == 1 or scores[0][1] >= 2 * scores[1][1]):
        return scores[0][0], "reglas"
    return None, ""


def load_training(path: Path) -> tuple[list[str], list[str], Counter]:
    by_topic: dict[str, list[str]] = {t: [] for t in TOPICS}
    sources = Counter()
    with path.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            topic, source = weak_label(row)
            if topic:
                by_topic[topic].append(row["title"])
                sources[source] += 1
    rng = random.Random(SEED)
    titles, labels = [], []
    for topic, items in by_topic.items():
        rng.shuffle(items)
        items = items[:MAX_PER_TOPIC]
        titles += items
        labels += [topic] * len(items)
    return titles, labels, sources


def train(titles: list[str], labels: list[str], min_df: int = 3) -> tuple[TfidfVectorizer, LogisticRegression]:
    vec = TfidfVectorizer(analyzer=features, sublinear_tf=True, min_df=min_df, max_features=80000)
    x = vec.fit_transform(titles)
    clf = LogisticRegression(C=4.0, max_iter=2000, class_weight="balanced")
    clf.fit(x, labels)
    return vec, clf


def export(vec: TfidfVectorizer, clf: LogisticRegression, out: Path) -> None:
    order = [list(clf.classes_).index(t) for t in TOPICS]
    feats = []
    for feat, col in vec.vocabulary_.items():
        weights = [round(float(clf.coef_[k, col]), 3) for k in order]
        if any(abs(w) >= 0.01 for w in weights):  # los rasgos que no pesan no cambian nada
            feats.append([feat, round(float(vec.idf_[col]), 4), weights])
    data = {
        "topics": list(TOPICS),
        "min_prob": MIN_PROB,
        "intercept": [round(float(clf.intercept_[k]), 4) for k in order],
        "features": sorted(feats),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"modelo: {len(feats)} rasgos, {out.stat().st_size / 1e6:.1f} MB")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("--out", type=Path, default=Path("data/topics/model.json.gz"))
    a = p.parse_args()
    titles, labels, sources = load_training(a.data / "train.jsonl")
    print("ejemplos:", len(titles), dict(sources), Counter(labels).most_common())
    vec, clf = train(titles, labels)
    export(vec, clf, a.out)


if __name__ == "__main__":
    main()
