import base64
import json
import os
from datetime import datetime
import requests

ARCHIVE_FILE = "archive_data.json"
PENDING_FILE = "pending_archive.json"
SUBSCRIBERS_FILE = "subscribers.json"
PUBLISH_LOG_FILE = "publish_log.json"
VALID_CATEGORIES = ("fortress", "cave", "capital", "zenata")

# النطاق الجغرافي للريف الكبير وشمال المغرب لضمان دقة المواقع المولّدة ذاتياً
RIF_NORTH_LAT_MIN = 33.40
RIF_NORTH_LAT_MAX = 36.00
RIF_NORTH_LON_MIN = -6.50
RIF_NORTH_LON_MAX = -1.00


def _get_gh_config(secret_getter):
    if not secret_getter:
        return "", "", "main"
    token = (secret_getter("GITHUB_TOKEN") or "").strip()
    repo = (secret_getter("GITHUB_REPO") or "").strip()
    branch = (secret_getter("GITHUB_BRANCH") or "main").strip()
    return token, repo, branch


def _gh_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def check_persistence_status(secret_getter=None):
    token, repo, branch = _get_gh_config(secret_getter)
    if token and repo:
        return True, f"GitHub Sync Active ({repo} @ {branch})"
    return False, "Local Session Only (Configure GITHUB_TOKEN & GITHUB_REPO in Secrets)"


def load_json_list(filepath, secret_getter=None):
    token, repo, branch = _get_gh_config(secret_getter)
    if token and repo:
        url = f"https://api.github.com/repos/{repo}/contents/{filepath}"
        try:
            resp = requests.get(url, headers=_gh_headers(token), params={"ref": branch}, timeout=10)
            if resp.status_code == 200:
                content_b64 = resp.json().get("content", "")
                decoded = base64.b64decode(content_b64).decode("utf-8")
                data = json.loads(decoded)
                return data if isinstance(data, list) else []
            if resp.status_code == 404:
                return []
        except Exception:
            pass

    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_json_list(filepath, items, commit_message, secret_getter=None):
    serialized = json.dumps(items, ensure_ascii=False, indent=2)
    saved_local = False
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(serialized)
        saved_local = True
    except Exception:
        saved_local = False

    token, repo, branch = _get_gh_config(secret_getter)
    if token and repo:
        url = f"https://api.github.com/repos/{repo}/contents/{filepath}"
        sha = None
        try:
            get_resp = requests.get(url, headers=_gh_headers(token), params={"ref": branch}, timeout=10)
            if get_resp.status_code == 200:
                sha = get_resp.json().get("sha")
        except Exception:
            sha = None

        payload = {
            "message": commit_message[:120],
            "content": base64.b64encode(serialized.encode("utf-8")).decode("ascii"),
            "branch": branch,
        }
        if sha:
            payload["sha"] = sha

        try:
            put_resp = requests.put(url, headers=_gh_headers(token), json=payload, timeout=12)
            if put_resp.status_code in (200, 201):
                return True, "github+local" if saved_local else "github"
        except Exception:
            pass

    return saved_local, "local_only"


def _is_valid_entry(item, existing_titles):
    if not isinstance(item, dict):
        return False
    title = str(item.get("title", "")).strip()
    fact = str(item.get("fact", "")).strip()
    cat = str(item.get("category", "")).strip()
    try:
        lat = float(item.get("lat"))
        lon = float(item.get("lon"))
    except (TypeError, ValueError):
        return False
    if len(title) < 3 or len(fact) < 15 or cat not in VALID_CATEGORIES:
        return False
    if not (RIF_NORTH_LAT_MIN <= lat <= RIF_NORTH_LAT_MAX and RIF_NORTH_LON_MIN <= lon <= RIF_NORTH_LON_MAX):
        return False
    if title.lower() in existing_titles:
        return False
    return True


def _normalize_entry(item):
    return {
        "category": str(item["category"]).strip(),
        "title": str(item["title"]).strip()[:200],
        "img_query": str(item.get("img_query") or item["title"]).strip()[:100],
        "tifinagh": str(item.get("tifinagh", "")).strip()[:200],
        "fact": str(item["fact"]).strip()[:600],
        "tarifit": str(item.get("tarifit", "")).strip()[:400],
        "sources": str(item.get("sources", "Archaeological & Historical Archive")).strip()[:200],
        "date_added": datetime.now().strftime("%Y-%m-%d"),
        "lat": round(float(item["lat"]), 6),
        "lon": round(float(item["lon"]), 6),
    }


def generate_new_knowledge(topic_hint, count, ask_gemini_fn, api_key, current_kb):
    if not api_key:
        return []
    existing_titles = {str(s.get("title", "")).strip().lower() for s in current_kb}
    known_titles = ", ".join(sorted({str(s.get("title", "")).strip() for s in current_kb if s.get("title")}))[:1600]

    prompt = (
        f"You are an autonomous historical & archaeological archive curator for the Greater Rif, Amejjaou, Mauri kingdoms, and Amazigh heritage.\n"
        f"Generate {count} new, accurate, non-duplicated entries about: {topic_hint.strip()}.\n"
        f"CRITICAL COORDINATE RULE: Every entry MUST be a real archaeological, historical, or heritage site in the Greater Rif or Northern Morocco "
        f"(latitude strictly between 33.40 and 36.00, longitude strictly between -6.50 and -1.00). Do NOT invent coordinates outside this region.\n"
        f"Avoid duplicating any existing entry: {known_titles}\n"
        f"Categories allowed strictly: fortress, cave, capital, zenata.\n"
        f"Return ONLY a valid JSON array of objects with exact keys:\n"
        f'[{{"category":"...","title":"...","img_query":"...","tifinagh":"...","fact":"...","tarifit":"...","sources":"...","lat":35.1,"lon":-3.8}}]'
    )
    raw = ask_gemini_fn(prompt, api_key)
    if not raw:
        return []
    txt = raw.strip()
    if txt.startswith("```"):
        txt = txt.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        parsed = json.loads(txt)
    except Exception:
        return []
    if not isinstance(parsed, list):
        return []

    accepted = []
    seen = set(existing_titles)
    for row in parsed:
        if _is_valid_entry(row, seen):
            norm = _normalize_entry(row)
            accepted.append(norm)
            seen.add(norm["title"].lower())
    return accepted


def commit_archive_entries(new_entries, secret_getter=None):
    if not new_entries:
        return 0, "none"
    archive = load_json_list(ARCHIVE_FILE, secret_getter)
    existing = {str(x.get("title", "")).strip().lower() for x in archive}
    added = 0
    for item in new_entries:
        t = str(item.get("title", "")).strip().lower()
        if t and t not in existing:
            archive.append(item)
            existing.add(t)
            added += 1
    if added == 0:
        return 0, "duplicates"
    ok, mode = save_json_list(
        ARCHIVE_FILE,
        archive,
        f"Auto-update archive (+{added} entries) [{datetime.now().strftime('%Y-%m-%d')}]",
        secret_getter,
    )
    return (added if ok else 0), mode


def generate_publish_pack(entry, target_lang_name, site_url, ask_gemini_fn, api_key):
    base_pack = (
        f"📍 {entry.get('title', '')}\n"
        f"ⵣ {entry.get('tifinagh', '')}\n"
        f"{entry.get('fact', '')}\n"
        f"Tarifit: {entry.get('tarifit', '')}\n"
        f"📚 {entry.get('sources', '')}\n"
        f"🔗 {site_url}"
    )
    if not api_key:
        return base_pack

    prompt = (
        f"Create a ready-to-publish dissemination pack in {target_lang_name} based on this verified archive entry:\n"
        f"{json.dumps(entry, ensure_ascii=False)}\n"
        f"Include:\n"
        f"1. Short social post (X / WhatsApp / Facebook) with link {site_url}.\n"
        f"2. Concise academic & cultural summary in {target_lang_name}.\n"
        f"3. Closing line in Tarifit & Tifinagh."
    )
    generated = ask_gemini_fn(prompt, api_key)
    return generated.strip() if generated else base_pack


def append_publish_log(title, channel, pack_text, secret_getter=None):
    logs = load_json_list(PUBLISH_LOG_FILE, secret_getter)
    logs.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "title": str(title)[:200],
        "channel": str(channel)[:80],
        "pack": str(pack_text)[:1200],
    })
    return save_json_list(
        PUBLISH_LOG_FILE,
        logs[-200:],
        f"Log autonomous publish: {str(title)[:60]}",
        secret_getter,
    )
