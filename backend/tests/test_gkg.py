from datetime import datetime, timezone

import httpx
import pytest
import respx

from app.news.gkg import fetch_gkg, file_url, parse_gkg, slot_floor

FIPS = {"AF": "AFG", "PK": "PAK", "US": "USA", "JA": "JPN", "SP": "ESP"}


def row(url, title, locations, date="20261027161500", domain="x.com", lang="", image=""):
    fields = [""] * 27
    fields[1], fields[3], fields[4], fields[9], fields[25] = date, domain, url, locations, lang
    fields[18] = image
    fields[26] = f"<PAGE_LINKS>a</PAGE_LINKS><PAGE_TITLE>{title}</PAGE_TITLE>"
    return "\t".join(fields)


AF = "1#Afghanistan#AF#AF#33#65#AF"
KABUL = "4#Kabul, Kabul, Afghanistan#AF#AF13#34.5#69.2#-3378435"
PK = "1#Pakistan#PK#PK#30#70#PK"
US = "1#United States#US#US#39#-98#US"


def test_assigns_article_to_main_countries():
    text = row("https://a/1", "Kabul talks", f"{AF};{KABUL};{PK}")
    arts, counts, *_ = parse_gkg(text, FIPS)
    # Afganistán aparece en 2 lugares y Pakistán en 1: ambos pasan el umbral de la mitad
    assert set(arts) == {"AFG", "PAK"}
    assert counts == {"AFG": 1, "PAK": 1}
    a = arts["AFG"][0]
    assert a.title == "Kabul talks"
    assert a.language == "en"
    assert a.seen_at == datetime(2026, 10, 27, 16, 15, tzinfo=timezone.utc).timestamp()


def test_minor_mention_is_ignored():
    locs = ";".join([AF, KABUL, "4#Herat, Afghanistan#AF#AF11#34#62#x", "4#Mazar#AF#AF30#36#67#y", US])
    arts, *_ = parse_gkg(row("https://a/1", "t", locs), FIPS)
    assert set(arts) == {"AFG"}


def test_at_most_three_countries():
    locs = ";".join(f"1#C{i}#{c}#{c}#0#0#{c}" for i, c in enumerate(["AF", "PK", "US", "JA", "SP"]))
    arts, *_ = parse_gkg(row("https://a/1", "t", locs), FIPS)
    assert len(arts) == 3


def test_skips_rows_without_title_or_location_and_unknown_codes():
    text = "\n".join([
        row("https://a/1", "", AF),
        row("https://a/2", "t", ""),
        row("https://a/3", "t", "1#Oceans#OS#OS#0#0#OS"),
        "broken line",
    ])
    assert parse_gkg(text, FIPS) == ({}, {}, {}, {})


def test_translation_language_and_html_entities():
    arts, *_ = parse_gkg(row("https://a/1", "V&#xEB;llai &amp; co", AF, lang="srclc:sqi;eng:GT-SQI 1.0"), FIPS)
    a = arts["AFG"][0]
    assert a.language == "sq"
    assert a.title == "Vëllai & co"


def test_score_is_number_of_places_in_that_country():
    arts, *_ = parse_gkg(row("https://a/1", "t", f"{AF};{KABUL};{PK}"), FIPS)
    assert arts["AFG"][0].score == 2
    assert arts["PAK"][0].score == 1


def test_cap_keeps_most_relevant():
    many = ";".join(f"4#P{i}#US#US0{i}#0#0#{i}" for i in range(4))
    text = "\n".join([row(f"https://a/{i}", f"t{i}", US) for i in range(6)] + [row("https://a/best", "best", many)])
    arts, *_ = parse_gkg(text, FIPS, per_country_cap=5)
    assert arts["USA"][0].url == "https://a/best"


def test_caps_articles_per_country_but_counts_all():
    text = "\n".join(row(f"https://a/{i}", f"t{i}", US) for i in range(8))
    arts, counts, *_ = parse_gkg(text, FIPS, per_country_cap=5)
    assert len(arts["USA"]) == 5
    assert counts == {"USA": 8}


def test_file_urls_and_slots():
    ts = datetime(2026, 10, 27, 16, 7, tzinfo=timezone.utc)
    assert slot_floor(ts) == datetime(2026, 10, 27, 16, 0, tzinfo=timezone.utc)
    assert file_url(slot_floor(ts), translation=False) == "http://data.gdeltproject.org/gdeltv2/20261027160000.gkg.csv.zip"
    assert file_url(slot_floor(ts), translation=True) == "http://data.gdeltproject.org/gdeltv2/20261027160000.translation.gkg.csv.zip"


@respx.mock
async def test_fetch_gkg_unzips_in_memory_and_404_is_none():
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.gkg.csv", "hola")
    respx.get("http://data.gdeltproject.org/gdeltv2/ok.zip").mock(return_value=httpx.Response(200, content=buf.getvalue()))
    respx.get("http://data.gdeltproject.org/gdeltv2/missing.zip").mock(return_value=httpx.Response(404))
    async with httpx.AsyncClient() as client:
        assert await fetch_gkg(client, "http://data.gdeltproject.org/gdeltv2/ok.zip") == "hola"
        assert await fetch_gkg(client, "http://data.gdeltproject.org/gdeltv2/missing.zip") is None


def test_share_image_only_https():
    text = "\n".join([
        row("https://a/1", "con foto", AF, image="https://img.x/1.jpg"),
        row("https://a/2", "foto http", AF, image="http://img.x/2.jpg"),
        row("https://a/3", "sin foto", AF),
    ])
    arts, *_ = parse_gkg(text, FIPS)
    assert {a.url: a.image for a in arts["AFG"]} == {
        "https://a/1": "https://img.x/1.jpg", "https://a/2": None, "https://a/3": None}


MADRID = "4#Madrid, Madrid, Spain#SP#SP29#40.4#-3.7#-390625"
BARNA = "4#Barcelona, Catalonia, Spain#SP#SP56#41.4#2.2#-372490"
SPAIN = "1#Spain#SP#SP#40#-4#SP"


def test_records_the_regions_each_article_mentions():
    text = "\n".join([
        row("https://a/1", "Madrid y Barcelona", f"{SPAIN};{MADRID};{BARNA}"),
        row("https://a/2", "Madrid", f"{MADRID};{MADRID}"),
        row("https://a/3", "España", SPAIN),
    ])
    arts, counts, regions, _ = parse_gkg(text, FIPS)
    assert counts == {"ESP": 3}
    assert regions == {("ESP", "SP29"): 2, ("ESP", "SP56"): 1}
    by_url = {a.url: a.regions for a in arts["ESP"]}
    assert by_url == {"https://a/1": ("SP29", "SP56"), "https://a/2": ("SP29",), "https://a/3": ()}


def test_regions_of_other_countries_and_unknown_regions_are_ignored():
    text = row("https://a/1", "t", f"{AF};{KABUL};{KABUL};4#Somewhere#AF#AF00#0#0#z;4#Peshawar#PK#PK03#34#71#p")
    arts, _, regions, _ = parse_gkg(text, FIPS)
    assert arts["AFG"][0].regions == ("AF13",)
    assert regions == {("AFG", "AF13"): 1}


def test_keeps_the_best_article_of_each_region_beyond_the_country_cap():
    text = "\n".join(
        [row(f"https://a/{i}", f"Madrid {i}", ";".join([MADRID] * 3)) for i in range(3)]
        + [row("https://a/bcn", "Barcelona", BARNA), row("https://a/m2", "Madrid otra", MADRID)]
    )
    arts, *_ = parse_gkg(text, FIPS, per_country_cap=2)
    assert [a.url for a in arts["ESP"]] == ["https://a/0", "https://a/1", "https://a/bcn"]


def test_each_article_gets_a_topic_and_topics_are_counted():
    election = row("https://a/1", "t", AF)
    fields = election.split("\t")
    fields[8] = "ELECTION,10;ELECTION,90;ELECTION,200"
    text = "\n".join(["\t".join(fields), row("https://a/2", "t2", AF)])
    arts, counts, _, topics = parse_gkg(text, FIPS)
    assert {a.url: a.topic for a in arts["AFG"]} == {"https://a/1": "politica", "https://a/2": ""}
    assert topics == {("AFG", "politica"): 1}
