import datetime
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

# النطاق الجغرافي المعتمد للريف الكبير وشمال المغرب
LAT_MIN = 33.40
LAT_MAX = 36.00
LON_MIN = -6.50
LON_MAX = -1.00

# ترتيب الحقول العشرة الإلزامية لكل إدخال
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

# إحداثيات مرجعية دقيقة لبعض المواقع الشهيرة في الريف الكبير لضبط الدقة عند التطابق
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

    # تصحيح في حال تم عكس خط العرض وخط الطول (مثلاً lon موجبة قريبة من 35 وlat سالبة قريبة من -3)
    if lat is not None and lon is not None:
        if -7.0 <= lat <= 0.0 and 33.0 <= lon <= 36.5:
            lat, lon = lon, lat

    # إذا كانت إحدى القيمتين مفقودة أو غير صالحة، نضع نقطة افتراضية داخل الريف الأوسط/الشرقي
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


def normalize_entry(raw_entry: Dict[str, Any], default_topic: str = "Greater Rif Heritage") -> Dict[str, Any]:
    """
    توحيد أي إدخال جديد ليحتوي على الحقول الـ 10 بنفس الترتيب وبإحداثيات دقيقة ضمن الريف الكبير.
    """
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

    # التحقق من صيغة التاريخ YYYY-MM-DD
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_added):
        date_added = today_str

    ordered_entry: Dict[str, Any] = {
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
    return ordered_entry


def normalize_archive_list(entries: List[Dict[str, Any]], default_topic: str = "Greater Rif Heritage") -> List[Dict[str, Any]]:
    """
    توحيد قائمة كاملة من السجلات وإزالة التكرار المعتمد على العنوان أو الإحداثيات المتطابقة جداً.
    """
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
    """
    دمج السجلات الجديدة الموحّدة مع الأرشيف الحالي، وتحديث الملف المحلي إذا أمكن، وإرجاع القائمة الموحّدة وعدد الإضافات الفعلية.
    """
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
        # في بيئات القراءة فقط أو عند الاعتماد على مزامنة GitHub المباشرة يتم تمرير القائمة الموحّدة مباشرة
        pass

    return final_clean, added_count
