import datetime
import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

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
}


def _clamp_coordinate(value: float, min_val: float, max_val: float) -> float:
    return round(max(min_val, min(max_val, value)), 4)


def _parse_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(str(val).strip().replace(",", "."))
        if num != num or num in (float("inf"), float("-inf")):
            return None
        return num
    except (ValueError, TypeError):
        return None


def _resolve_coordinates(entry: Dict[str, Any]) -> Tuple[float, float]:
    title_text = str(entry.get("title", "")).lower()
    fact_text = str(entry.get("fact", "")).lower()
    combined = f"{title_text} {fact_text}"

    for key, coords in KNOWN_RIF_COORDINATES.items():
        if re.search(rf"\b{re.escape(key)}\b", combined):
            return coords[0], coords[1]

    lat = _parse_float(entry.get("lat"))
    lon = _parse_float(entry.get("lon"))

    if lat is not None and lon is not None:
        if -7.0 <= lat <= 0.0 and 33.0 <= lon <= 36.5:
            lat, lon = lon, lat

    if lat is None:
        lat = 35.1500
    if lon is None:
        lon = -3.6500

    return (
        _clamp_coordinate(lat, LAT_MIN, LAT_MAX),
        _clamp_coordinate(lon, LON_MIN, LON_MAX),
    )


def _clean_text(val: Any, fallback: str) -> str:
    if val is None:
        return fallback
    text = " ".join(str(val).strip().split())
    return text if text else fallback


def normalize_entry(
    raw_entry: Dict[str, Any], default_topic: str = "Greater Rif Heritage"
) -> Dict[str, Any]:
    entry = raw_entry if isinstance(raw_entry, dict) else {}
    today_str = datetime.date.today().isoformat()

    title = _clean_text(entry.get("title"), f"Rif Heritage Site ({default_topic})")
    tifinagh = _clean_text(entry.get("tifinagh"), "ⴰⴷⵔⴰⵙ ⴰⵎⴰⵣⵉⵖ")
    category = _clean_text(entry.get("category"), "heritage_site").lower().replace(" ", "_")
    img_query = _clean_text(
        entry.get("img_query"),
        f"{title} Rif Morocco northern Morocco heritage landscape",
    )
    fact = _clean_text(
        entry.get("fact"),
        f"Historical and cultural heritage record associated with {title} in the Greater Rif and northern Morocco.",
    )
    tarifit = _clean_text(
        entry.get("tarifit"),
        f"Adras amaziɣ n {title} deg Arrif ameqqran",
    )
    sources = _clean_text(
        entry.get("sources"),
        "Historical and archaeological documentation of the Greater Rif and northern Morocco",
    )
    lat, lon = _resolve_coordinates(entry)
    date_added = _clean_text(entry.get("date_added"), today_str)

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


def normalize_archive_list(
    entries: List[Dict[str, Any]], default_topic: str = "Greater Rif Heritage"
) -> List[Dict[str, Any]]:
    normalized_list: List[Dict[str, Any]] = []
    seen_keys = set()

    for item in entries or []:
        norm = normalize_entry(item, default_topic=default_topic)
        dedup_key = (
            norm["title"].strip().lower(),
            round(norm["lat"], 3),
            round(norm["lon"], 3),
        )
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        normalized_list.append(norm)

    return normalized_list


def merge_and_save_archive(
    existing_entries: List[Dict[str, Any]],
    new_entries: List[Dict[str, Any]],
    json_path: str = "archive_data.json",
    default_topic: str = "Greater Rif Heritage",
) -> Tuple[List[Dict[str, Any]], int]:
    base_clean = normalize_archive_list(existing_entries or [], default_topic=default_topic)
    existing_titles = {e["title"].strip().lower() for e in base_clean}

    added_count = 0
    for raw in new_entries or []:
        candidate = normalize_entry(raw, default_topic=default_topic)
        norm_title = candidate["title"].strip().lower()
        if norm_title in existing_titles:
            continue
        base_clean.append(candidate)
        existing_titles.add(norm_title)
        added_count += 1

    final_clean = normalize_archive_list(base_clean, default_topic=default_topic)

    try:
        parent_dir = os.path.dirname(os.path.abspath(json_path))
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(final_clean, f, ensure_ascii=False, indent=2)
    except OSError:
        pass

    return final_clean, added_count


def append_publish_log(
    log_entries: List[Dict[str, Any]],
    topic: str,
    added_count: int,
    total_count: int,
    sync_status: str,
    log_path: str = "publish_log.json",
) -> List[Dict[str, Any]]:
    updated_log = list(log_entries or [])
    record = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "topic": topic,
        "added_count": int(added_count),
        "total_count": int(total_count),
        "sync_status": sync_status,
    }
    updated_log.insert(0, record)
    updated_log = updated_log[:100]

    try:
        parent_dir = os.path.dirname(os.path.abspath(log_path))
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(updated_log, f, ensure_ascii=False, indent=2)
    except OSError:
        pass

    return updated_log


def _extract_json_array(raw_text: str) -> List[Dict[str, Any]]:
    if not raw_text:
        return []

    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            for key in ("entries", "items", "sites", "data", "results"):
                if isinstance(parsed.get(key), list):
                    return [item for item in parsed[key] if isinstance(item, dict)]
            return [parsed]
    except json.JSONDecodeError:
        pass

    match = re.search(r"\[[\s\S]*\]", cleaned)
    if match:
        try:
            parsed_arr = json.loads(match.group(0))
            if isinstance(parsed_arr, list):
                return [item for item in parsed_arr if isinstance(item, dict)]
        except json.JSONDecodeError:
            pass

    return []


def _call_gemini_generate_entries(
    topic: str,
    count: int = 1,
    api_key: Optional[str] = None,
    model: str = "gemini-2.5-flash",
) -> List[Dict[str, Any]]:
    key = (api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        raise ValueError("GEMINI_API_KEY غير متوفر في البيئة أو إعدادات Secrets.")

    safe_count = max(1, min(10, int(count)))
    today_str = datetime.date.today().isoformat()

    prompt = f"""
You are an academic archivist and historian dedicated to Amazigh identity, Mauri and Zenata heritage,
and the Greater Rif and Northern Morocco (latitude between 33.40 and 36.00, longitude between -6.50 and -1.00).
Generate a JSON array of exactly {safe_count} distinct, rigorous historical, archaeological, or cultural heritage entries
strictly located in the Greater Rif and Northern Morocco.
Focus topic: {topic}.

Each object in the JSON array MUST contain ONLY these exact 10 keys:
- "title": string (clear place/heritage name)
- "tifinagh": string (Neo-Tifinagh script)
- "category": string (e.g. "coastal_settlement", "fortress", "archaeological_site", "cultural_heritage", "mauri_zenata_history")
- "img_query": string (concise English search query for landscape/heritage photography)
- "fact": string (accurate, concise factual summary defending indigenous Amazigh/Rifian historical continuity in English)
- "tarifit": string (Tarifit Amazigh summary in Latin script)
- "sources": string (credible historical or scholarly sources)
- "lat": number (float between 33.40 and 36.00)
- "lon": number (float between -6.50 and -1.00)
- "date_added": string ("{today_str}")

Return ONLY valid JSON without markdown fences or extra commentary.
""".strip()

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.35,
            "responseMimeType": "application/json",
        },
    }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"فشل طلب Gemini API ({exc.code}): {err_detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"تعذر الاتصال بـ Gemini API: {exc.reason}") from exc

    candidates = body.get("candidates") or []
    if not candidates:
        return []

    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    combined_text = "\n".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
    return _extract_json_array(combined_text)


def generate_and_merge_with_gemini(
    topic: str = "Greater Rif, Amejjaou, Oued Kert, Mauri Kingdoms & Zenata",
    count: int = 1,
    existing_entries: Optional[List[Dict[str, Any]]] = None,
    json_path: str = "archive_data.json",
    api_key: Optional[str] = None,
    model: str = "gemini-2.5-flash",
) -> Tuple[List[Dict[str, Any]], int]:
    if existing_entries is not None:
        current_entries = existing_entries
    elif os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                current_entries = loaded if isinstance(loaded, list) else []
        except (OSError, json.JSONDecodeError):
            current_entries = []
    else:
        current_entries = []

    raw_generated = _call_gemini_generate_entries(
        topic=topic,
        count=count,
        api_key=api_key,
        model=model,
    )

    return merge_and_save_archive(
        existing_entries=current_entries,
        new_entries=raw_generated,
        json_path=json_path,
        default_topic=topic,
    )
