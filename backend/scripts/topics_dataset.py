"""Descarga titulares de GDELT para entrenar y evaluar el clasificador de temas.

Uso: python -m scripts.topics_dataset SALIDA_DIR [--days 14]

Baja una tanda de 15 minutos cada 3 horas (las dos corrientes: inglés y traducida)
y guarda una línea JSON por noticia con su título, idioma, URL y las etiquetas de
temas de GDELT con cuántas veces aparecen y en qué posición del texto la primera vez.

- train.jsonl: los días anteriores a ayer.
- test_pool.jsonl: el último día completo, del que se eligen los titulares que
  Andrés etiqueta a mano. Al ser días distintos, el modelo no ve nunca noticias del
  día con el que se evalúa.

Los datos no se suben al repositorio (son de GDELT y ocupan mucho).
"""
import argparse
import html
import io
import json
import re
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.news.gkg import LANG3, file_url, slot_floor
from app.topics import parse_themes

TITLE_RE = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", re.S)
LANG_RE = re.compile(r"srclc:(\w+)")
STEP = timedelta(hours=3)



def parse_rows(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        f = line.split("\t")
        if len(f) < 27 or not f[9]:  # como en la web: solo noticias que sitúan algún lugar
            continue
        m = TITLE_RE.search(f[26])
        title = html.unescape(m.group(1)).strip() if m else ""
        if not title:
            continue
        lang = LANG_RE.match(f[25])
        rows.append({
            "title": title,
            "lang": LANG3.get(lang.group(1), "und") if lang else "en",
            "url": f[4],
            "date": f[1],
            "themes": parse_themes(f[8]),
        })
    return rows


def fetch(url: str) -> list[dict]:
    try:
        data = urllib.request.urlopen(url, timeout=120).read()
    except Exception as e:  # archivos que GDELT no publicó: se saltan
        print("  sin datos:", url, e, file=sys.stderr)
        return []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return parse_rows(z.read(z.namelist()[0]).decode("utf-8", "replace"))


def slots(start: datetime, end: datetime) -> list[datetime]:
    out, t = [], start
    while t < end:
        out.append(t)
        t += STEP
    return out


def download(path: Path, when: list[datetime]) -> int:
    urls = [file_url(t, tr) for t in when for tr in (False, True)]
    seen, n = set(), 0
    with path.open("w", encoding="utf-8") as out, ThreadPoolExecutor(6) as pool:
        for i, rows in enumerate(pool.map(fetch, urls), 1):
            for r in rows:
                key = r["title"].lower()
                if key in seen:  # la misma noticia en varios medios
                    continue
                seen.add(key)
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += 1
            print(f"  {i}/{len(urls)} archivos, {n} titulares", file=sys.stderr)
    return n


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--days", type=int, default=14)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    today = slot_floor(datetime.now(timezone.utc)).replace(hour=0, minute=0)
    test_day = today - timedelta(days=1)
    # la prueba usa otras horas (+1 h 30) para no coincidir con el patrón de entrenamiento
    print("prueba:", download(a.out / "test_pool.jsonl", slots(test_day + timedelta(minutes=90), today)))
    print("entrenamiento:", download(a.out / "train.jsonl", slots(test_day - timedelta(days=a.days), test_day)))


if __name__ == "__main__":
    main()
