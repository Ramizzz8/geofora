"""Genera frontend/public/data/regions/{ISO3}.geojson: la división interna de cada país.

Se ejecuta a mano (python -m scripts.build_regions) y su salida se versiona.
Necesita shapely (pip install -e .[scripts]).

Cada región lleva los códigos FIPS con los que GDELT la identifica en las noticias.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

import httpx
from shapely.geometry import Polygon, mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.validation import make_valid

from scripts.build_countries import ALIASES

ADMIN1_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/"
    "geojson/ne_10m_admin_1_states_provinces.geojson"
)
ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "frontend" / "public" / "data" / "regions"

# Natural Earth divide estos países por provincias o municipios; se unen en su primer
# nivel real (comunidades autónomas, regiones…), que es el que se usa en las noticias
MERGE_BY_REGION = {"ESP", "FRA", "ITA", "GBR", "PHL", "SVN", "MKD", "KOS"}

FIPS_RE = re.compile(r"^[A-Z]{2}[0-9A-Z]{2}$")


# Natural Earth deja sin nombre o sin el código que usa GDELT algunas regiones que salen
# en las noticias (comprobado con archivos GKG reales). Clave: país y nombre original en Natural Earth.
CORRECTIONS = {
    ("ESP", "Canary Is."): {"name_es": "Canarias", "name_en": "Canary Islands", "codes": ["SP53"]},
    ("GBR", "Greater London"): {"name_es": "Gran Londres", "extra_codes": ["UKH9"]},
    ("IRL", "Dublin"): {"extra_codes": ["EI07"]},
}


def fips_codes(props: dict) -> list[str]:
    """Códigos FIPS de una división, del más fiable (el principal) al menos."""
    raw = [props.get("fips"), *(props.get("fips_alt") or "").split("|")]
    if props.get("adm0_a3") == "USA" and props.get("postal"):
        raw.insert(0, f"US{props['postal']}")  # GDELT usa el código postal del estado: USCA, USTX…
    # «SP00» y similares marcan que no tiene código propio
    return [c for c in raw if c and FIPS_RE.match(c) and not c.endswith("00")]


def _assign_codes(regions: list[dict]) -> None:
    # Natural Earth repite a veces un código en varias regiones (SP39 es Cantabria, pero
    # también aparece como código alternativo de Castilla y León). Cada código se queda en
    # la región donde aparece en mejor posición y, si empatan, donde más divisiones lo usan.
    best: dict[str, tuple] = {}
    for i, r in enumerate(regions):
        for code, (pos, uses) in r["candidates"].items():
            rank = (pos, -uses, i)
            if code not in best or rank < best[code][0]:
                best[code] = (rank, i)
    for i, r in enumerate(regions):
        r["codes"] = sorted(code for code in r.pop("candidates") if best[code][1] == i)


def group_regions(features: list[dict]) -> dict[str, list[dict]]:
    """Agrupa las divisiones de Natural Earth en las regiones que se dibujan, por país."""
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for f in features:
        p = f["properties"]
        iso3 = ALIASES.get(p["adm0_a3"], p["adm0_a3"])
        key = p.get("region") if iso3 in MERGE_BY_REGION and p.get("region") else p["adm1_code"]
        groups[(iso3, key)].append(f)

    out: dict[str, list[dict]] = defaultdict(list)
    for (iso3, key), members in sorted(groups.items()):
        p = members[0]["properties"]
        merged = len(members) > 1 or iso3 in MERGE_BY_REGION
        name_es = key if merged else (p.get("name_es") or p.get("name"))
        if not name_es:  # zonas en disputa sin nombre
            continue
        candidates: dict[str, tuple[int, int]] = {}
        for m in members:
            for pos, code in enumerate(fips_codes(m["properties"])):
                old_pos, uses = candidates.get(code, (pos, 0))
                candidates[code] = (min(pos, old_pos), uses + 1)
        out[iso3].append({
            "id": f"{iso3}-{len(out[iso3]) + 1}",
            "name_es": name_es,
            "name_en": key if merged else (p.get("name_en") or p.get("name")),
            "candidates": candidates,
            "geometries": [m["geometry"] for m in members],
            "fixed": CORRECTIONS.get((iso3, key if merged else p.get("name")), {}),
        })
    for regions in out.values():
        _assign_codes(regions)
        for r in regions:
            fixed = dict(r.pop("fixed"))
            r["codes"] = sorted(set(r["codes"]) | set(fixed.pop("extra_codes", [])))
            r.update(fixed)
    return out


def _round(coords, ndigits: int):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], ndigits), round(coords[1], ndigits)]
    return [_round(c, ndigits) for c in coords]


def clean_geometry(geometry: dict) -> dict | None:
    """Deja cada anillo exterior en sentido horario (y los huecos al revés) y quita los
    anillos sin área.

    Tras simplificar y redondear, algunos islotes quedan como triángulos casi planos con
    los vértices al revés. d3-geo (lo que usa el globo) entiende un anillo al revés como
    «toda la Tierra menos este trozo», y la región acababa cubriendo el planeta entero
    (pasó con Nunavut el 9/12/2026)."""
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    kept = []
    for rings in polygons:
        poly = Polygon(rings[0], rings[1:])
        if Polygon(rings[0]).area == 0:
            continue
        kept.append(mapping(orient(poly, sign=-1.0))["coordinates"])
    if not kept:
        return None
    lists = [[[list(pt) for pt in ring] for ring in rings] for rings in kept]
    if len(lists) == 1:
        return {"type": "Polygon", "coordinates": lists[0]}
    return {"type": "MultiPolygon", "coordinates": lists}


def to_geojson(regions: list[dict]) -> dict:
    shapes = [unary_union([make_valid(shape(g)) for g in r["geometries"]]) for r in regions]
    # cuanto más grande es el país, más se simplifica: en el globo no se aprecia el detalle
    minx, miny, maxx, maxy = unary_union(shapes).bounds
    tolerance = max(0.01, ((maxx - minx) * (maxy - miny)) ** 0.5 * 0.004)
    features = []
    for r, geom in zip(regions, shapes):
        simple = geom.simplify(tolerance, preserve_topology=True)
        polys = [g for g in getattr(simple, "geoms", [simple]) if g.geom_type in ("Polygon", "MultiPolygon")]
        if not polys or simple.is_empty:
            continue
        geometry = mapping(unary_union(polys))
        geometry = clean_geometry({"type": geometry["type"], "coordinates": _round(geometry["coordinates"], 3)})
        if geometry is None:
            continue
        features.append({
            "type": "Feature",
            "properties": {k: r[k] for k in ("id", "name_es", "name_en", "codes")},
            "geometry": geometry,
        })
    return {"type": "FeatureCollection", "features": features}


def main() -> None:
    with httpx.Client(timeout=120, follow_redirects=True) as client:
        admin1 = client.get(ADMIN1_URL).raise_for_status().json()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for iso3, regions in group_regions(admin1["features"]).items():
        if len(regions) < 2:  # sin división interna que mostrar
            continue
        geo = to_geojson(regions)
        (OUT_DIR / f"{iso3}.geojson").write_text(json.dumps(geo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        total += 1
    print(f"{total} países con regiones en {OUT_DIR}")


if __name__ == "__main__":
    main()
