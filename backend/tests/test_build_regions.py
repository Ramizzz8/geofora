from scripts.build_regions import fips_codes, group_regions, to_geojson


def square(x, y):
    return {"type": "Polygon", "coordinates": [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]]}


def province(adm0, code, name, fips, region=None, x=0):
    return {
        "type": "Feature",
        "properties": {"adm0_a3": adm0, "adm1_code": code, "name": name, "name_es": name, "name_en": name,
                       "fips": fips, "fips_alt": None, "region": region},
        "geometry": square(x, 0),
    }


def test_fips_codes_ignore_placeholders():
    assert fips_codes({"fips": "SP29", "fips_alt": "SP31|SP00"}) == ["SP29", "SP31"]
    assert fips_codes({"fips": "SP00", "fips_alt": None}) == []


def test_spanish_provinces_merge_into_autonomous_communities():
    out = group_regions([
        province("ESP", "ESP-1", "Madrid", "SP29", region="Madrid", x=0),
        province("ESP", "ESP-2", "Barcelona", "SP56", region="Cataluña", x=2),
        province("ESP", "ESP-3", "Girona", "SP56", region="Cataluña", x=3),
    ])
    names = {r["name_es"]: r for r in out["ESP"]}
    assert set(names) == {"Madrid", "Cataluña"}
    assert len(names["Cataluña"]["geometries"]) == 2
    assert names["Cataluña"]["codes"] == ["SP56"]


def test_other_countries_keep_their_first_level_and_kosovo_uses_our_code():
    out = group_regions([
        province("COL", "COL-1", "Antioquia", "CO02", region=None, x=0),
        province("COL", "COL-2", "Boyacá", "CO36", region=None, x=2),
        province("KOS", "KOS-1", "Prizren", "KV01", region="Prizren"),
    ])
    assert [r["name_es"] for r in out["COL"]] == ["Antioquia", "Boyacá"]
    assert "UNK" in out and "KOS" not in out


def test_merged_regions_become_one_feature_with_properties():
    regions = group_regions([
        province("ESP", "ESP-2", "Barcelona", "SP56", region="Cataluña", x=2),
        province("ESP", "ESP-3", "Girona", "SP56", region="Cataluña", x=3),
    ])["ESP"]
    geo = to_geojson(regions)
    (f,) = geo["features"]
    assert f["properties"] == {"id": "ESP-1", "name_es": "Cataluña", "name_en": "Cataluña", "codes": ["SP56"]}
    assert f["geometry"]["type"] == "Polygon"  # las dos provincias contiguas quedan unidas


def test_shared_code_goes_to_the_region_where_it_ranks_best():
    cantabria = province("ESP", "ESP-4", "Cantabria", "SP85", region="Cantabria")
    cantabria["properties"]["fips_alt"] = "SP39"
    leon = province("ESP", "ESP-5", "León", "SP85", region="Castilla y León", x=2)
    leon["properties"]["fips_alt"] = "SP55|SP39"
    burgos = province("ESP", "ESP-6", "Burgos", "SP85", region="Castilla y León", x=3)
    burgos["properties"]["fips_alt"] = "SP55|SP39"
    codes = {r["name_es"]: r["codes"] for r in group_regions([cantabria, leon, burgos])["ESP"]}
    assert codes == {"Cantabria": ["SP39"], "Castilla y León": ["SP55", "SP85"]}


def test_corrections_fix_names_and_codes():
    (canarias,) = group_regions([province("ESP", "ESP-7", "Las Palmas", None, region="Canary Is.")])["ESP"]
    assert (canarias["name_es"], canarias["codes"]) == ("Canarias", ["SP53"])


def test_disputed_areas_without_name_are_skipped():
    nameless = province("COL", "COL-9", None, None)
    nameless["properties"].update(name_es=None, name_en=None)
    assert group_regions([nameless, province("COL", "COL-1", "Antioquia", "CO02")])["COL"][0]["name_es"] == "Antioquia"


def test_us_states_use_the_postal_code_like_gdelt():
    texas = province("USA", "USA-1", "Texas", "US48")
    texas["properties"]["postal"] = "TX"
    assert fips_codes(texas["properties"]) == ["USTX", "US48"]


def test_corrections_can_add_gdelt_codes():
    (dublin,) = group_regions([province("IRL", "IRL-1", "Dublin", "EI33")])["IRL"]
    assert dublin["codes"] == ["EI07", "EI33"]
