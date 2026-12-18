import json
import os
import tempfile
from unittest.mock import patch

import autonomous_engine as ae


def _assert(condition, message):
    if not condition:
        raise AssertionError(f"Échec de vérification : {message}")


def test_toponyms_and_normalization():
    _assert(ae.canonicalize_toponyms("Amjاو coast") == "Amejjaou coast", "Correction toponyme Amjاو")
    _assert(ae.canonicalize_toponyms("amjaw fort") == "Amejjaou fort", "Correction toponyme amjaw")
    _assert(ae._title_fingerprint("  Amejjaou — Fortress!! ") == "amejjaou fortress", "Empreinte titre")

    lat_ok, lon_ok = ae._sanitize_coords("35.065", "-3.495")
    _assert((lat_ok, lon_ok) == (35.065, -3.495), "Coordonnées valides")

    lat_bad, lon_bad = ae._sanitize_coords("999.0", "invalid")
    _assert((lat_bad, lon_bad) == (35.065, -3.495), "Repli coordonnées invalides")

    entry = ae.normalize_entry({
        "category": "unknown_cat",
        "title": " Amjاو Coastal Watch ",
        "fact": " Ancient site overlooking the Alboran sea. ",
        "sources": "",
        "lat": "bad",
        "lon": -3.495,
    })
    _assert(entry["category"] == "zenata", "Catégorie par défaut")
    _assert(entry["title"] == "Amejjaou Coastal Watch", "Titre normalisé")
    _assert(entry["lat"] == 35.065 and entry["lon"] == -3.495, "Coordonnées repliées")


def test_local_persistence_dedup_and_logs(tmp_dir):
    orig_archive = ae.ARCHIVE_FILE
    orig_pending = ae.PENDING_FILE
    orig_log = ae.PUBLISH_LOG_FILE
    orig_subs = ae.SUBSCRIBERS_FILE

    try:
        ae.ARCHIVE_FILE = os.path.join(tmp_dir, "archive_data.json")
        ae.PENDING_FILE = os.path.join(tmp_dir, "pending_data.json")
        ae.PUBLISH_LOG_FILE = os.path.join(tmp_dir, "publish_log.json")
        ae.SUBSCRIBERS_FILE = os.path.join(tmp_dir, "subscribers.json")

        empty_secret_fn = lambda _k: ""
        ok_status, msg_status = ae.check_persistence_status(empty_secret_fn)
        _assert(ok_status is False and "Local storage" in msg_status, "Statut persistance locale")

        items = [
            {
                "category": "fortress",
                "title": "Amejjaou Historical Fortress",
                "fact": "Coastal stronghold in Amejjaou.",
                "sources": "Al-Bakri (1068)",
                "lat": 35.065,
                "lon": -3.495,
            },
            {
                "category": "fortress",
                "title": "  amejjaou historical fortress  ",
                "fact": "Duplicate entry should be skipped.",
                "sources": "Duplicate source",
                "lat": 35.065,
                "lon": -3.495,
            },
        ]

        added_1, mode_1 = ae.commit_archive_entries(items, empty_secret_fn)
        _assert(added_1 == 1 and mode_1 == "local_only", "Ajout initial sans doublon")

        loaded = ae.load_json_list(ae.ARCHIVE_FILE, empty_secret_fn)
        _assert(len(loaded) == 1 and loaded[0]["title"] == "Amejjaou Historical Fortress", "Lecture archive")

        added_2, _ = ae.commit_archive_entries(items, empty_secret_fn)
        _assert(added_2 == 0, "Dédoublonnage lors d'un second commit")

        ae.append_publish_log("Amejjaou Historical Fortress", "local_only", "Pack test", empty_secret_fn)
        logs = ae.load_json_list(ae.PUBLISH_LOG_FILE, empty_secret_fn)
        _assert(len(logs) == 1 and logs[0]["title"] == "Amejjaou Historical Fortress", "Journalisation")

    finally:
        ae.ARCHIVE_FILE = orig_archive
        ae.PENDING_FILE = orig_pending
        ae.PUBLISH_LOG_FILE = orig_log
        ae.SUBSCRIBERS_FILE = orig_subs


def test_generation_and_publish_pack_with_mock():
    fake_llm_response = json.dumps({
        "entries": [
            {
                "category": "cave",
                "title": "Ifri Oudadane — Amjاو",
                "img_query": "Ifri Oudadane",
                "fact": "Early Neolithic domesticated lentils in Amejjaou.",
                "sources": "Morales et al. (2013)",
                "lat": 35.065,
                "lon": -3.495,
            }
        ]
    })

    def fake_ask(_prompt, _key):
        return fake_llm_response

    generated = ae.generate_new_knowledge("Amejjaou", 2, fake_ask, "DUMMY_KEY", [])
    _assert(len(generated) == 1, "Nombre d'entrées générées")
    _assert(generated[0]["title"] == "Ifri Oudadane — Amejjaou", "Canonisation dans génération")

    pack = ae.generate_publish_pack(
        generated[0],
        "Français",
        "[https://tamazight-rif.streamlit.app/?lang=fr](https://tamazight-rif.streamlit.app/?lang=fr)",
        lambda _p, _k: "Pack Amjاو prêt",
        "DUMMY_KEY",
    )
    _assert("Amejjaou" in pack, "Canonisation dans pack de publication")


def test_github_409_conflict_retry(tmp_dir):
    target_path = os.path.join(tmp_dir, "archive_data.json")
    calls = {"get": 0, "put": 0}

    class DummyResp:
        def __init__(self, status_code, payload=None):
            self.status_code = status_code
            self._payload = payload or {}

        def json(self):
            return self._payload

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

    def fake_get(url, headers=None, params=None, timeout=10):
        calls["get"] += 1
        sha = "sha_v1" if calls["get"] == 1 else "sha_v2"
        return DummyResp(200, {"sha": sha, "content": ""})

    def fake_put(url, headers=None, json=None, timeout=12):
        calls["put"] += 1
        if calls["put"] == 1:
            return DummyResp(409)
        return DummyResp(200)

    gh_secrets = lambda k: {
        "GITHUB_TOKEN": "ghp_test_token",
        "GITHUB_REPO": "owner/repo",
        "GITHUB_BRANCH": "main",
    }.get(k, "")

    with patch("autonomous_engine.requests.get", side_effect=fake_get), patch(
        "autonomous_engine.requests.put", side_effect=fake_put
    ):
        count, mode = ae.save_json_list(target_path, [{"title": "Test"}], "Test commit", gh_secrets)
        _assert(count == 1 and mode == "github_synced", "Succès après reprise 409")
        _assert(calls["put"] == 2, "Deux tentatives PUT attendues sur conflit 409")


def run_all_checks():
    test_toponyms_and_normalization()
    with tempfile.TemporaryDirectory() as tmp_dir:
        test_local_persistence_dedup_and_logs(tmp_dir)
        test_github_409_conflict_retry(tmp_dir)
    test_generation_and_publish_pack_with_mock()
    print("OK : Toutes les vérifications de autonomous_engine.py ont réussi.")


if __name__ == "__main__":
    run_all_checks()
