import base64
import json
import math
import os
import re
import tempfile
from datetime import datetime
from urllib.parse import quote

import requests

ARCHIVE_FILE = "archive_data.json"
PENDING_FILE = "pending_data.json"
PUBLISH_LOG_FILE = "publish_log.json"
SUBSCRIBERS_FILE = "subscribers.json"

VALID_CATEGORIES = ("fortress", "capital", "cave", "zenata")
MAX_LOG_ENTRIES = 500


def canonicalize_toponyms(text_val):
    if not isinstance(text_val, str) or not text_val:
        return ""
    cleaned = re.sub(r"\bAmj(?:aw|ou|او)?\b", "Amejjaou", text_val, flags=re.IGNORECASE)
    return cleaned.replace("Amjاو", "Amejjaou").strip()


def _title_fingerprint(title_val):
    s = canonicalize_toponyms(str(title_val or "")).lower()
    s = re.sub(r"[^\w\u0600-\u06FF\u2D30-\u2D7F]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _sanitize_coords(lat_val, lon_val):
    try:
        lat_f = float(lat_val)
        lon_f = float(lon_val)
        if math.isfinite(lat_f) and math.isfinite(lon_f):
            if -90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0:
                return round(lat_f, 6), round(lon_f, 6)
    except (TypeError, ValueError):
        pass
    return 35.0650, -3.4950


def _default_secret_lookup(key_name):
    return os.environ.get(key_name, "").strip()


def _github_config(secret_fn=None):
    lookup = secret_fn or _default_secret_lookup
    token = (lookup("GITHUB_TOKEN") or "").strip()
    repo = (lookup("GITHUB_REPO") or "").strip()
    branch = (lookup("GITHUB_BRANCH") or "main").strip() or "main"
    base_dir = (lookup("GITHUB_DATA_DIR") or "").strip().strip("/")
    return token, repo, branch, base_dir


def _repo_path(filename, base_dir=""):
    safe_name = os.path.basename(str(filename or "")).strip()
    if not safe_name:
        return "data.json"
    return f"{base_dir}/{safe_name}" if base_dir else safe_name


def _write_local_json(path, payload):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_engine_", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)


def _read_local_json(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _github_get_file(token, repo, repo_path, branch):
    url = f"https://api.github.com/repos/{repo}/contents/{quote(repo_path)}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GreaterRifAutonomousEngine/1.0",
    }
    resp = requests.get(url, headers=headers, params={"ref": branch}, timeout=10)
    if resp.status_code == 404:
        return None, None
    resp.raise_for_status()
    body = resp.json()
    sha = body.get("sha")
    content_b64 = body.get("content", "")
    if not content_b64:
        return [], sha
    decoded = base64.b64decode(content_b64).decode("utf-8")
    parsed = json.loads(decoded)
    return (parsed if isinstance(parsed, list) else []), sha


def _github_put_file(token, repo, repo_path, branch, payload, message, sha=None):
    url = f"https://api.github.com/repos/{repo}/contents/{quote(repo_path)}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GreaterRifAutonomousEngine/1.0",
    }
    serialized = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    data = {
        "message": message[:120] or f"Update {repo_path}",
        "content": base64.b64encode(serialized).decode("ascii"),
        "branch": branch,
    }
    if sha:
        data["sha"] = sha
    resp = requests.put(url, headers=headers, json=data, timeout=12)
    if resp.status_code == 409:
        _, latest_sha = _github_get_file(token, repo, repo_path, branch)
        if latest_sha and latest_sha != sha:
            data["sha"] = latest_sha
            resp = requests.put(url, headers=headers, json=data, timeout=12)
    resp.raise_for_status()


def check_persistence_status(secret_fn=None):
    token, repo, branch, _ = _github_config(secret_fn)
    if token and repo and "/" in repo:
        return True, f"GitHub sync enabled ({repo}@{branch})"
    return False, "Local storage active (set GITHUB_TOKEN and GITHUB_REPO for cloud persistence)"


def normalize_entry(raw_entry):
    if not isinstance(raw_entry, dict):
        return {
            "category": "zenata",
            "title": "Untitled Greater Rif Heritage Entry",
            "tifinagh": "",
            "img_query": "Central Rif mountains",
            "fact": "",
            "tarifit": "",
            "sources": "INSAP / Greater Rif Archive",
            "date_added": datetime.now().strftime("%Y-%m-%d"),
            "lat": 35.0650,
            "lon": -3.4950,
        }

    cat = str(raw_entry.get("category", "zenata")).strip().lower()
    if cat not in VALID_CATEGORIES:
        cat = "zenata"

    title = canonicalize_toponyms(str(raw_entry.get("title", "")))[:200]
    if not title:
        title = "Amejjaou & Greater Rif Site"

    tifinagh = str(raw_entry.get("tifinagh", "")).strip()[:240]

    img_query = canonicalize_toponyms(str(raw_entry.get("img_query", "")))[:100]
    if not img_query:
        img_query = title

    fact = canonicalize_toponyms(str(raw_entry.get("fact", "")))[:800]
    tarifit = canonicalize_toponyms(str(raw_entry.get("tarifit", "")))[:800]
    sources = canonicalize_toponyms(str(raw_entry.get("sources", "")))[:240]
    if not sources:
        sources = "INSAP / Archaeological & Historical Archive"

    date_added = str(raw_entry.get("date_added") or datetime.now().strftime("%Y-%m-%d")).strip()[:30]
    lat_f, lon_f = _sanitize_coords(raw_entry.get("lat"), raw_entry.get("lon"))

    return {
        "category": cat,
        "title": title,
        "tifinagh": tifinagh,
        "img_query": img_query,
        "fact": fact,
        "tarifit": tarifit,
        "sources": sources,
        "date_added": date_added,
        "lat": lat_f,
        "lon": lon_f,
    }


def load_json_list(path, secret_fn=None):
    local_items = _read_local_json(path)
    token, repo, branch, base_dir = _github_config(secret_fn)
    if token and repo and "/" in repo:
        try:
            remote_items, _ = _github_get_file(token, repo, _repo_path(path, base_dir), branch)
            if isinstance(remote_items, list):
                _write_local_json(path, remote_items)
                return remote_items
        except Exception:
            pass
    return local_items


def save_json_list(path, data, msg="", secret_fn=None):
    safe_list = data if isinstance(data, list) else []
    _write_local_json(path, safe_list)

    token, repo, branch, base_dir = _github_config(secret_fn)
    if token and repo and "/" in repo:
        try:
            r_path = _repo_path(path, base_dir)
            _, sha = _github_get_file(token, repo, r_path, branch)
            commit_msg = msg.strip() or f"Update {r_path} ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
            _github_put_file(token, repo, r_path, branch, safe_list, commit_msg, sha=sha)
            return len(safe_list), "github_synced"
        except Exception:
            return len(safe_list), "local_fallback"
    return len(safe_list), "local_only"


def commit_archive_entries(items, secret_fn=None):
    incoming = items if isinstance(items, list) else []
    existing = load_json_list(ARCHIVE_FILE, secret_fn)
    seen_fingerprints = {
        _title_fingerprint(x.get("title", ""))
        for x in existing
        if isinstance(x, dict) and _title_fingerprint(x.get("title", ""))
    }
    added_count = 0
    for raw in incoming:
        norm = normalize_entry(raw)
        fp = _title_fingerprint(norm["title"])
        if not norm["fact"] or not fp or fp in seen_fingerprints:
            continue
        existing.append(norm)
        seen_fingerprints.add(fp)
        added_count += 1

    _, mode = save_json_list(
        ARCHIVE_FILE,
        existing,
        f"Commit {added_count} archive entries ({datetime.now().strftime('%Y-%m-%d')})",
        secret_fn,
    )
    return added_count, mode


def append_publish_log(title, channel, pack, secret_fn=None):
    logs = load_json_list(PUBLISH_LOG_FILE, secret_fn)
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "title": canonicalize_toponyms(str(title or ""))[:200],
        "channel": str(channel or "manual")[:60],
        "pack": canonicalize_toponyms(str(pack or ""))[:3000],
    }
    logs.append(entry)
    if len(logs) > MAX_LOG_ENTRIES:
        logs = logs[-MAX_LOG_ENTRIES:]
    return save_json_list(PUBLISH_LOG_FILE, logs, f"Log publish: {entry['title'][:60]}", secret_fn)


def _extract_json_payload(raw_text):
    if not raw_text:
        return None
    txt = raw_text.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
        txt = re.sub(r"\s*```$", "", txt).strip()
    try:
        return json.loads(txt)
    except Exception:
        pass
    for pattern in (r"\{.*\}", r"\[.*\]"):
        match = re.search(pattern, txt, flags=re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                continue
    return None


def generate_new_knowledge(topic, count, ask_fn, api_key, kb):
    if not api_key or not callable(ask_fn):
        return []
    safe_count = max(1, min(int(count or 1), 5))
    clean_topic = canonicalize_toponyms(str(topic or "Greater Rif & Amazigh Heritage"))[:200]
    existing_titles = [
        canonicalize_toponyms(str(item.get("title", "")))
        for item in (kb or [])
        if isinstance(item, dict) and item.get("title")
    ][-30:]

    prompt = (
        f"Generate {safe_count} new, historically and archaeologically grounded heritage entries about: {clean_topic}.\n"
        "Focus on Greater Rif, Amejjaou, Oued Kert, Mauri kingdoms, Nekor, or Zenata domains.\n"
        "Always spell the place name as Amejjaou. Do not repeat titles already in this list:\n"
        f"{json.dumps(existing_titles, ensure_ascii=False)}\n\n"
        "Return ONLY a JSON object with a single key 'entries' containing a list of objects with keys:\n"
        "'category' (one of: fortress, capital, cave, zenata), 'title', 'tifinagh', 'img_query', 'fact', 'tarifit', 'sources', 'lat' (float), 'lon' (float)."
    )
    raw_out = ask_fn(prompt, api_key)
    parsed = _extract_json_payload(raw_out)

    raw_items = []
    if isinstance(parsed, dict) and isinstance(parsed.get("entries"), list):
        raw_items = parsed["entries"]
    elif isinstance(parsed, list):
        raw_items = parsed

    normalized_items = []
    seen_local = {_title_fingerprint(t) for t in existing_titles if _title_fingerprint(t)}
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        norm = normalize_entry(item)
        fp = _title_fingerprint(norm["title"])
        if norm["fact"] and fp and fp not in seen_local:
            normalized_items.append(norm)
            seen_local.add(fp)
        if len(normalized_items) >= safe_count:
            break

    return normalized_items


def generate_publish_pack(item, lang_name, url, ask_fn, api_key):
    norm = normalize_entry(item if isinstance(item, dict) else {})
    safe_lang = str(lang_name or "English")[:50]
    safe_url = str(url or "[https://tamazight-rif.streamlit.app](https://tamazight-rif.streamlit.app)")[:250]

    fallback_pack = (
        f"{norm['title']} ({norm['category'].upper()})\n"
        f"{norm['fact']}\n"
        f"Sources: {norm['sources']}\n"
        f"Portal: {safe_url}"
    )

    if not api_key or not callable(ask_fn):
        return fallback_pack

    prompt = (
        f"Create a concise, structured social and institutional publication pack in {safe_lang} for this heritage entry:\n"
        f"Title: {norm['title']}\n"
        f"Category: {norm['category']}\n"
        f"Fact: {norm['fact']}\n"
        f"Sources: {norm['sources']}\n"
        f"Link: {safe_url}\n"
        "Always spell Amejjaou as Amejjaou and include the link at the end."
    )
    generated = ask_fn(prompt, api_key)
    if generated and generated.strip():
        return canonicalize_toponyms(generated.strip())
    return fallback_pack
