"""Elige los titulares que Andrés etiqueta a mano para evaluar los clasificadores.

Uso: python -m scripts.topics_gold_sample DATOS_DIR [--n 300]

Salen al azar del día de prueba (test_pool.jsonl), que el modelo no ha visto. Se
reparten por idioma como en la web: más o menos un tercio en inglés, un quinto en
español y el resto en otros idiomas. No se eligen por tema para no favorecer a
ningún clasificador.
"""
import argparse
import json
import random
from pathlib import Path

SEED = 2026
SHARE = {"en": 0.37, "es": 0.2}  # el resto, otros idiomas
CJK = ("zh", "ja", "ko", "th")


def usable(row: dict) -> bool:
    title = row["title"]
    if row["lang"] in CJK:
        return len(title) >= 8
    return len(title.split()) >= 4  # «Inicio», «Noticias de hoy»… no son titulares


def pick(rows: list[dict], n: int) -> list[dict]:
    rng = random.Random(SEED)
    rows = [r for r in rows if usable(r)]
    rng.shuffle(rows)
    want = {lang: round(n * share) for lang, share in SHARE.items()}
    chosen, others = [], []
    for r in rows:
        if r["lang"] in want:
            if want[r["lang"]] > 0:
                chosen.append(r)
                want[r["lang"]] -= 1
        else:
            others.append(r)
    chosen += others[: n - len(chosen)]
    rng.shuffle(chosen)
    return [{"id": i + 1, **r} for i, r in enumerate(chosen)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("--n", type=int, default=300)
    a = p.parse_args()
    rows = [json.loads(line) for line in (a.data / "test_pool.jsonl").open(encoding="utf-8")]
    out = a.data / "gold_todo.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for r in pick(rows, a.n):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("titulares:", a.n, "en", out)


if __name__ == "__main__":
    main()
