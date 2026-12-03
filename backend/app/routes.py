import logging
import re
import time
from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.countries import Country
from app.culture import get_culture
from app.economy import get_economy
from app.music import fresh_preview, get_music
from app.photos import get_photos
from app.news.store import heatmap, last_seen, recent_articles, region_heatmap, topic_breakdown
from app.topics import TOPICS
from app.translate import translate_titles

log = logging.getLogger(__name__)

LANGUAGES = {"es", "en"}

# todos los endpoints son async: la conexión SQLite se usa solo desde el event loop
router = APIRouter(prefix="/api")


def _lang(lang: str) -> str:
    return lang if lang in LANGUAGES else "es"


def get_country_or_404(request: Request, slug: str) -> Country:
    country = request.app.state.countries.by_slug(slug)
    if country is None:
        raise HTTPException(status_code=404, detail="País no encontrado")
    return country


@router.get("/countries")
async def list_countries(request: Request):
    return [
        {"iso3": c.iso3, "slug": c.slug, "name_es": c.name_es, "name_en": c.name_en}
        for c in request.app.state.countries.all_sorted()
    ]


@router.get("/country/{slug}")
async def get_country(request: Request, slug: str):
    return get_country_or_404(request, slug).to_dict()


@router.get("/organizations")
async def list_organizations(request: Request):
    return request.app.state.organizations


def _topic(topic: str | None) -> str | None:
    if topic is not None and topic not in TOPICS:
        raise HTTPException(status_code=422, detail="Tema no válido")
    return topic


@router.get("/heatmap")
async def get_heatmap(request: Request, topic: str | None = None):
    """topic: solo las noticias de ese tema (politica, economia…)."""
    db = request.app.state.db
    return {"counts": heatmap(db, time.time(), _topic(topic)), "updated_at": last_seen(db)}


REGION_CODES = re.compile(r"^[A-Z]{2}[0-9A-Z]{2}(,[A-Z]{2}[0-9A-Z]{2}){0,49}$")


@router.get("/country/{slug}/regions")
async def get_regions(request: Request, slug: str):
    country = get_country_or_404(request, slug)
    return {"counts": region_heatmap(request.app.state.db, country.iso3, time.time())}


@router.get("/country/{slug}/topics")
async def get_topics(request: Request, slug: str):
    country = get_country_or_404(request, slug)
    return {"counts": topic_breakdown(request.app.state.db, country.iso3, time.time())}


@router.get("/country/{slug}/news")
async def get_news(request: Request, slug: str, lang: str = "es", region: str | None = None, topic: str | None = None):
    """region: códigos FIPS de una región separados por comas (SP29 o FRA8,FRA1)."""
    country = get_country_or_404(request, slug)
    if region is not None and not REGION_CODES.match(region):
        raise HTTPException(status_code=422, detail="Región no válida")
    db = request.app.state.db
    articles, rng = recent_articles(
        db, country.iso3, time.time(), regions=region.split(",") if region else None, topic=_topic(topic))
    out = await translate_titles(db, request.app.state.translator, articles, target=_lang(lang))
    return {"range": rng, "articles": [asdict(a) for a in out], "updated_at": last_seen(db)}


def unavailable(section: str) -> HTTPException:
    return HTTPException(status_code=503, detail=f"{section} no disponible ahora mismo")


@router.get("/country/{slug}/music")
async def get_country_music(request: Request, slug: str):
    country = get_country_or_404(request, slug)
    state = request.app.state
    try:
        result = await get_music(state.db, state.http, country)
    except Exception:
        log.warning("music unavailable for %s", country.iso3, exc_info=True)
        raise unavailable("Música")
    body = result.to_response()
    body["items"] = [
        {**item, "preview_url": f"/api/music/preview/{item['deezer_id']}" if item.get("deezer_id") else None}
        for item in body["items"]
    ]
    return body


@router.get("/music/preview/{deezer_id}")
async def music_preview(request: Request, deezer_id: int):
    try:
        url = await fresh_preview(request.app.state.http, deezer_id)
    except Exception:
        log.warning("deezer preview unavailable for %s", deezer_id, exc_info=True)
        raise unavailable("Música")
    if not url:
        raise HTTPException(status_code=404, detail="Esta canción no tiene fragmento")
    # sin caché: el enlace de Deezer caduca y siempre hay que pedir uno nuevo
    return RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})


@router.get("/country/{slug}/culture")
async def get_country_culture(request: Request, slug: str, lang: str = "es"):
    country = get_country_or_404(request, slug)
    state = request.app.state
    try:
        result = await get_culture(state.db, state.http, country, lang=_lang(lang))
    except Exception:
        log.warning("culture unavailable for %s", country.iso3, exc_info=True)
        raise unavailable("Cultura")
    return result.to_response()


@router.get("/country/{slug}/photos")
async def get_country_photos(request: Request, slug: str):
    country = get_country_or_404(request, slug)
    state = request.app.state
    try:
        result = await get_photos(state.db, state.http, country)
    except Exception:
        log.warning("photos unavailable for %s", country.iso3, exc_info=True)
        raise unavailable("Fotos")
    return result.to_response()


@router.get("/country/{slug}/economy")
async def get_country_economy(request: Request, slug: str):
    country = get_country_or_404(request, slug)
    state = request.app.state
    try:
        result = await get_economy(state.db, state.http, country)
    except Exception:
        log.warning("economy unavailable for %s", country.iso3, exc_info=True)
        raise unavailable("Economía")
    return result.to_response()
