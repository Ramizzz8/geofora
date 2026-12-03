"""Compara las reglas y el modelo propio con los titulares etiquetados a mano.

Uso: python -m scripts.topics_eval [--gold data/topics/gold.jsonl] [--model data/topics/model.json.gz]

Métrica principal: F1 macro sobre los 8 temas (cada tema pesa igual, aunque haya
pocos titulares de salud o clima). Se da también el acierto global, contando
«ninguno» como una respuesta más, y un intervalo de confianza al 95 % por
remuestreo (bootstrap) de la diferencia entre ambos.
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

from sklearn.metrics import accuracy_score, confusion_matrix, f1_score

from app.topics import TOPICS, Model, classify, classify_by_rules

NONE = "ninguno"
LABELS = list(TOPICS)


def macro_f1(gold: list[str], pred: list[str]) -> float:
    return f1_score(gold, pred, labels=LABELS, average="macro", zero_division=0)


def bootstrap_diff(gold, a, b, n=2000, seed=1) -> tuple[float, float]:
    rng = random.Random(seed)
    idx = range(len(gold))
    diffs = []
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]
        g = [gold[i] for i in s]
        diffs.append(macro_f1(g, [b[i] for i in s]) - macro_f1(g, [a[i] for i in s]))
    diffs.sort()
    return diffs[int(0.025 * n)], diffs[int(0.975 * n)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--gold", type=Path, default=Path("data/topics/gold.jsonl"))
    p.add_argument("--model", type=Path, default=Path("data/topics/model.json.gz"))
    a = p.parse_args()
    rows = [json.loads(line) for line in a.gold.open(encoding="utf-8")]
    model = Model.load(a.model)
    gold = [r["label"] for r in rows]
    preds = {
        "reglas": [classify_by_rules(r["themes"]) or NONE for r in rows],
        "modelo": [model.classify(r["title"]) or NONE for r in rows],
        "combinado": [classify(model, r["title"], r["themes"]) or NONE for r in rows],
    }
    print(f"{len(rows)} titulares:", dict(Counter(gold).most_common()))
    for name, pred in preds.items():
        print(f"\n{name}: F1 macro {macro_f1(gold, pred):.3f} · acierto {accuracy_score(gold, pred):.3f}"
              f" · sin tema {pred.count(NONE)}")
        print("  F1 por tema:", {t: round(f1_score(gold, pred, labels=[t], average='macro', zero_division=0), 2)
                                 for t in TOPICS})
        en = [i for i, r in enumerate(rows) if r["lang"] in ("en", "es")]
        other = [i for i in range(len(rows)) if i not in set(en)]
        for label, sub in (("inglés y español", en), ("otros idiomas", other)):
            print(f"  {label}: F1 macro {macro_f1([gold[i] for i in sub], [pred[i] for i in sub]):.3f}")
    for name in ("modelo", "combinado"):
        lo, hi = bootstrap_diff(gold, preds["reglas"], preds[name])
        print(f"\n{name} − reglas, F1 macro: IC 95 % [{lo:+.3f}, {hi:+.3f}]")
    print("\nmatriz de confusión del combinado (filas: etiqueta a mano):")
    labels = LABELS + [NONE]
    for t, row in zip(labels, confusion_matrix(gold, preds["combinado"], labels=labels)):
        print(f"  {t:>10}", " ".join(f"{v:3d}" for v in row))


if __name__ == "__main__":
    main()
