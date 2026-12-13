import base64
import datetime
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

ARCHIVE_FILE = "archive_data.json"
PENDING_FILE = "pending_archive.json"
SUBSCRIBERS_FILE = "subscribers.json"
PUBLISH_LOG_FILE = "publish_log.json"

LAT_MIN = 33.40
LAT_MAX = 36.00
LON_MIN = -6.50
LON_MAX = -1.00

REQUIRED_FIELDS: List[str] = [
    "title",
    "tifinagh",
    "category",
    "img_query",
    "fact",
    "tarifit",
    "sources",
    "lat",
    "lon",
    "date_added",
]

KNOWN_RIF_COORDINATES: Dict[str, Tuple[float, float]] = {
    "badis": (35.1667, -4.2833),
    "bades": (35.1667, -4.2833),
    "qalat sanhaja": (35.1500, -3.9000),
    "midar": (35.1667, -3.5500),
    "oued kert": (35.1667, -3.5500),
    "amejjaou": (35.0650, -3.4950),
    "nador": (35.1681, -2.9335),
    "al hoceima": (35.2517, -3.9372),
    "ifri n ammar": (34.8667, -3.6500),
    "tafoughalt": (34.8167, -2.4167),
    "volubilis": (34.0726, -5.5542),
    "walili": (34.0726, -5.5542),
    "lixus": (35.1997, -6.1106),
}


def _get_gh_config(get_secret_fn: Optional[Callable[[str], str]] = None) -> Tuple[bool, str, str, str]:
    def _read(k: str) -> str:
        if callable(get_secret_fn):
            try:
                v = get_secret_fn(k)
                if v:
                    return str(v).strip()
            except Exception:
                pass
        return str(os.environ.get(k, "")).strip()

    token = _read("GITHUB_TOKEN")
    repo = _read("GITHUB_REPO")
    branch = _read("GITHUB_BRANCH") or "main"
    return bool(token and repo), token, repo, branch


def check_persistence_status(get_secret_fn: Optional[Callable[[str], str]] = None) -> Tuple[bool, str]:
    active, _, repo, branch = _get_gh_config(get_secret_fn)
    if active:
        return True, f"GitHub Sync Active ({repo} @ {branch})"
    return False, "Local Session Only (configure GITHUB_TOKEN & GITHUB_REPO in Secrets)"


def _clamp_coord(val: float, low: float, high: float) -> float:
    return round(max(low, min(high, val)), 4)


def _to_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(str(val).strip().replace(",", "."))
        if num != num or num in (float("inf"), float("-inf")):
            return None
        return num
    except (ValueError, TypeError):
        return None


def _resolve_rif_coords(entry: Dict[str, Any]) -> Tuple[float, float]:
    haystack = f"{entry.get('title', '')} {entry.get('fact', '')}".lower()
    for key, coords in KNOWN_RIF_COORDINATES.items():
        if re.search(rf"\b{re.escape(key)}\b", haystack):
            return coords[0], coords[1]

    lat = _to_float(entry.get("lat"))
    lon = _to_float(entry.get("lon"))

    if lat is not None and lon is not None:
        if -7.0 <= lat <= 0.0 and 33.0 <= lon <= 36.5:
            lat, lon = lon, lat

    if lat is None:
        lat = 35.1500
    if lon is None:
        lon = -3.6500

    return _clamp_coord(lat, LAT_MIN, LAT_MAX), _clamp_coord(lon, LON_MIN, LON_MAX)


def _clean_str(val: Any, fallback: str) -> str:
    if val is None:
        return fallback
    txt = " ".join(str(val).strip().split())
    return txt if txt else fallback


def normalize_entry(raw: Dict[str, Any], default_topic: str = "Greater Rif Heritage") -> Dict[str, Any]:
    item = raw if isinstance(raw, dict) else {}
    today_str = datetime.date.today().isoformat()

    raw_cat = _clean_str(item.get("category"), "zenata").lower().replace(" ", "_")
    valid_cats = {"fortress", "cave", "capital", "zenata"}
    category = raw_cat if raw_cat in valid_cats else "zenata"

    title = _clean_str(item.get("title"), f"Greater Rif Site ({default_topic})")
    tifinagh = _clean_str(item.get("tifinagh"), "ⴰⴷⵔⴰⵙ ⴰⵎⴰⵣⵉⵖ")
    img_query = _clean_str(item.get("img_query"), f"{title} Rif Morocco")
    fact = _clean_str(
        item.get("fact"),
        f"Historical and cultural heritage entry in the Greater Rif: {title}.",
    )
    tarifit = _clean_str(item.get("tarifit"), f"Adras amaziɣ n {title} deg Arrif.")
    sources = _clean_str(item.get("sources"), "INSAP; Historical Archives of the Greater Rif")
    lat, lon = _resolve_rif_coords(item)
    date_added = _clean_str(item.get("date_added"), today_str)
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_added):
        date_added = today_str

    return {
        "title": title,
        "tifinagh": tifinagh,
        "category": category,
        "img_query": img_query,
        "fact": fact,
        "tarifit": tarifit,
        "sources": sources,
        "lat": lat,
        "lon": lon,
        "date_added": date_added,
    }


def normalize_archive_entries(
    entries: List[Dict[str, Any]], default_topic: str = "Greater Rif Heritage"
) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    seen = set()
    for raw in entries or []:
        norm = normalize_entry(raw, default_topic=default_topic)
        key = (norm["title"].strip().lower(), round(norm["lat"], 3), round(norm["lon"], 3))
        if key in seen:
            continue
        seen.add(key)
        result.append(norm)
    return result


def _github_get_file(
    file_path: str, get_secret_fn: Optional[Callable[[str], str]] = None
) -> Tuple[bool, Any, Optional[str]]:
    active, token, repo, branch = _get_gh_config(get_secret_fn)
    if not active:
        return False, None, None

    enc_path = urllib.parse.quote(file_path)
    enc_branch = urllib.parse.quote(branch)
    url = f"https://api.github.com/repos/{repo}/contents/{enc_path}?ref={enc_branch}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "Greater-Rif-Autonomous-Engine",
    }
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            sha = payload.get("sha") if isinstance(payload, dict) else None
            content_b64 = str(payload.get("content", "")).replace("\n", "") if isinstance(payload, dict) else ""
            if content_b64:
                decoded = json.loads(base64.b64decode(content_b64).decode("utf-8"))
                return True, decoded, sha
            return True, [], sha
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return True, [], None
        return False, None, None
    except Exception:
        return False, None, None


def _github_put_file(
    file_path: str,
    data_obj: Any,
    commit_msg: str,
    get_secret_fn: Optional[Callable[[str], str]] = None,
) -> Tuple[bool, str]:
    active, token, repo, branch = _get_gh_config(get_secret_fn)
    if not active:
        return False, "local_only"

    _, _, existing_sha = _github_get_file(file_path, get_secret_fn)
    enc_path = urllib.parse.quote(file_path)
    url = f"https://api.github.com/repos/{repo}/contents/{enc_path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "Greater-Rif-Autonomous-Engine",
    }
    serialized = json.dumps(data_obj, ensure_ascii=False, indent=2)
    b64 = base64.b64encode(serialized.encode("utf-8")).decode("ascii")
    body: Dict[str, Any] = {
        "message": commit_msg,
        "content": b64,
        "branch": branch,
    }
    if existing_sha:
        body["sha"] = existing_sha

    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers=headers, method="PUT"
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            if resp.status in (200, 201):
                return True, "synced"
            return False, "local_only"
    except Exception:
        return False, "local_only"


def load_json_list(
    file_path: str, get_secret_fn: Optional[Callable[[str], str]] = None
) -> List[Dict[str, Any]]:
    gh_ok, gh_data, _ = _github_get_file(file_path, get_secret_fn)
    if gh_ok and isinstance(gh_data, list):
        return gh_data

    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
    return []


def save_json_list(
    file_path: str,
    data_list: List[Dict[str, Any]],
    commit_msg: str = "Update JSON data",
    get_secret_fn: Optional[Callable[[str], str]] = None,
) -> Tuple[bool, str]:
    clean_list = list(data_list) if isinstance(data_list, list) else []
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(clean_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    ok, mode = _github_put_file(file_path, clean_list, commit_msg, get_secret_fn)
    return ok, mode


def _parse_json_items(raw_text: str) -> List[Dict[str, Any]]:
    if not raw_text:
        return []
    txt = raw_text.strip()
    txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*```$", "", txt)
    try:
        parsed = json.loads(txt)
        if isinstance(parsed, list):
            return [x for x in parsed if isinstance(x, dict)]
        if isinstance(parsed, dict):
            for k in ("entries", "items", "sites", "data"):
                if isinstance(parsed.get(k), list):
                    return [x for x in parsed[k] if isinstance(x, dict)]
            return [parsed]
    except Exception:
        pass
    match = re.search(r"\[[\s\S]*\]", txt)
    if match:
        try:
            arr = json.loads(match.group(0))
            if isinstance(arr, list):
                return [x for x in arr if isinstance(x, dict)]
        except Exception:
            pass
    return []


def generate_new_knowledge(
    topic: str,
    count: int,
    ask_gemini_fn: Callable[[str, str], Optional[str]],
    api_key: str,
    existing_kb: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    safe_n = max(1, min(10, int(count)))
    today_str = datetime.date.today().isoformat()
    existing_titles = {
        str(x.get("title", "")).strip().lower()
        for x in (existing_kb or [])
        if isinstance(x, dict)
    }

    prompt = (
        f"Generate a JSON array of {safe_n} distinct historical, archaeological, or cultural heritage entries "
        f"strictly in the Greater Rif and Northern Morocco (lat between 33.40 and 36.00, lon between -6.50 and -1.00). "
        f"Topic: {topic}. "
        f"Each object must use these exact 10 keys: "
        f"title, tifinagh, category (fortress|cave|capital|zenata), img_query, fact, tarifit, sources, lat, lon, date_added ('{today_str}'). "
        f"Return ONLY valid JSON."
    )
    raw = ask_gemini_fn(prompt, api_key)
    parsed_items = _parse_json_items(raw or "")

    unique_new: List[Dict[str, Any]] = []
    for raw_item in parsed_items:
        norm = normalize_entry(raw_item, default_topic=topic)
        t_key = norm["title"].strip().lower()
        if t_key in existing_titles:
            continue
        existing_titles.add(t_key)
        unique_new.append(norm)
    return unique_new


def commit_archive_entries(
    new_entries: List[Dict[str, Any]],
    get_secret_fn: Optional[Callable[[str], str]] = None,
) -> Tuple[int, str]:
    current = load_json_list(ARCHIVE_FILE, get_secret_fn)
    norm_current = normalize_archive_entries(current)
    existing_keys = {
        (x["title"].strip().lower(), round(x["lat"], 3), round(x["lon"], 3))
        for x in norm_current
    }

    added = 0
    for raw in new_entries or []:
        norm = normalize_entry(raw)
        k = (norm["title"].strip().lower(), round(norm["lat"], 3), round(norm["lon"], 3))
        if k in existing_keys:
            continue
        norm_current.append(norm)
        existing_keys.add(k)
        added += 1

    final_list = normalize_archive_entries(norm_current)
    _, mode = save_json_list(
        ARCHIVE_FILE,
        final_list,
        f"Update {ARCHIVE_FILE} (+{added} entries)",
        get_secret_fn,
    )
    return added, mode


def generate_publish_pack(
    entry: Dict[str, Any],
    lang_name: str,
    site_url: str,
    ask_gemini_fn: Callable[[str, str], Optional[str]],
    api_key: str,
) -> str:
    norm = normalize_entry(entry)
    fallback_pack = (
        f"{norm['title']} ({norm['tifinagh']}) — {norm['fact']} "
        f"[{norm['lat']}, {norm['lon']}] | {site_url}"
    )
    if not api_key:
        return fallback_pack
    prompt = (
        f"Create a concise academic & social dissemination pack in {lang_name} for this Greater Rif heritage entry:\n"
        f"{json.dumps(norm, ensure_ascii=False)}\n"
        f"Include key historical fact, Tarifit/Tifinagh reference, and portal link: {site_url}"
    )
    res = ask_gemini_fn(prompt, api_key)
    return res.strip() if res and res.strip() else fallback_pack


def append_publish_log(
    title: str,
    channel: str,
    pack: str,
    get_secret_fn: Optional[Callable[[str], str]] = None,
) -> Tuple[bool, str]:
    logs = load_json_list(PUBLISH_LOG_FILE, get_secret_fn)
    logs.append(
        {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "title": str(title or "")[:200],
            "channel": str(channel or "")[:80],
            "pack": str(pack or "")[:1500],
        }
    )
    logs = logs[-100:]
    return save_json_list(
        PUBLISH_LOG_FILE,
        logs,
        f"Log publication: {str(title or '')[:80]}",
        get_secret_fn,
    )
