import gzip
import json

import pytest

from app.topics import TOPICS, Model, classify, classify_by_rules, features, normalize, parse_themes, rule_scores


def test_parse_themes_counts_and_first_position():
    assert parse_themes("ELECTION,120;KILL,40;ELECTION,300;;BAD") == {
        "ELECTION": [2, 120], "KILL": [1, 40], "BAD": [1, 10**9]}


def test_rules_pick_the_strongest_topic():
    themes = {"ELECTION": [3, 10], "TAX_FNCACT_ACTOR": [1, 5000]}
    assert classify_by_rules(themes) == "politica"


def test_exact_rule_beats_its_prefix():
    exact = rule_scores({"ECON_STOCKMARKET": [1, 10**9]})["economia"]
    prefix = rule_scores({"ECON_SOMETHING": [1, 10**9]})["economia"]
    assert exact > prefix


def test_weak_or_unknown_themes_give_no_topic():
    assert classify_by_rules({}) is None
    assert classify_by_rules({"UNGP_FORESTS_RIVERS_OCEANS": [9, 0]}) is None
    assert classify_by_rules({"GENERAL_HEALTH": [1, 10**9]}) is None


def test_features_are_characters_and_words_in_any_script():
    assert normalize("  Hola   MUNDO ") == "hola mundo"
    f = features("Paz 和平")
    assert "w:paz" in f and " pa" in f and "和平" in f


def _sklearn_model(tmp_path):
    """Entrena un modelo diminuto con scikit-learn y lo exporta como el script real."""
    pytest.importorskip("sklearn")
    from scripts.topics_train import export, train

    examples = {
        "politica": ["election vote parliament", "president wins election"],
        "conflicto": ["army attack on the border", "missile strike kills soldiers"],
        "economia": ["stock market falls", "inflation and prices rise"],
        "sociedad": ["police arrest a thief", "court sentences the killer"],
        "salud": ["hospital doctors and vaccine", "new cancer treatment"],
        "clima": ["floods after heavy rain", "climate change and drought"],
        "tecnologia": ["new smartphone with ai", "rocket launch to space"],
        "cultura": ["goal match football", "singer releases new album"],
    }
    titles = [t for items in examples.values() for t in items] * 3
    labels = [topic for topic, items in examples.items() for _ in items] * 3
    vec, clf = train(titles, labels, min_df=1)
    path = tmp_path / "m.json.gz"
    export(vec, clf, path)
    return vec, clf, Model.load(path)


def test_exported_model_matches_scikit_learn(tmp_path):
    vec, clf, model = _sklearn_model(tmp_path)
    for title in ("the election in parliament", "a football goal", "Prices on the market"):
        expected = dict(zip(clf.classes_, clf.predict_proba(vec.transform([title]))[0]))
        got = model.probabilities(title)
        for topic in ("politica", "cultura", "economia"):
            assert got[topic] == pytest.approx(expected[topic], abs=0.01)
    assert model.classify("the election in parliament") == "politica"


def _tiny_model(tmp_path, min_prob):
    data = {"topics": list(TOPICS), "min_prob": min_prob, "intercept": [0.0] * 8,
            "features": [["w:goal", 1.0, [0, 0, 0, 0, 0, 0, 0, 5.0]]]}
    path = tmp_path / "tiny.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    return Model.load(path)


def test_classify_uses_the_model_and_falls_back_to_rules_when_unsure(tmp_path):
    model = _tiny_model(tmp_path, min_prob=0.5)
    election = {"ELECTION": [3, 10]}
    assert classify(model, "Late goal", election) == "cultura"  # el modelo está seguro
    assert classify(model, "Something else", election) == "politica"  # duda: reglas
    assert classify(model, "Something else", {}) is None
    assert classify(None, "Late goal", election) == "politica"  # sin modelo, solo reglas


def test_bundled_model_loads_and_classifies():
    from app.config import Settings

    model = Model.load(__import__("pathlib").Path(Settings().topics_model_path))
    assert model.topics == list(TOPICS)
    assert model.classify("Real Madrid wins the Champions League final") == "cultura"
