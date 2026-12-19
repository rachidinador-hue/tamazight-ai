import csv
import hashlib
import html
import io
import json
import math
import os
import re
import time
from datetime import datetime

import folium
from google import genai
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

try:
    from docx import Document as DocxDocument
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    DOCX_AVAILABLE = True
except Exception:
    DOCX_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    PDF_AVAILABLE = True
except Exception:
    PDF_AVAILABLE = False

try:
    from autonomous_engine import (
        ARCHIVE_FILE as _AE_ARCHIVE,
        PENDING_FILE as _AE_PENDING,
        PUBLISH_LOG_FILE as _AE_LOG,
        SUBSCRIBERS_FILE as _AE_SUBS,
        append_publish_log as _ae_append_log,
        check_persistence_status as _ae_check_persist,
        commit_archive_entries as _ae_commit_archive,
        generate_new_knowledge as _ae_gen_knowledge,
        generate_publish_pack as _ae_gen_pack,
        load_json_list as _ae_load_list,
        normalize_entry as _ae_normalize,
        save_json_list as _ae_save_list,
    )
    AUTONOMOUS_ENGINE_AVAILABLE = True
except Exception as exc:
    AUTONOMOUS_ENGINE_AVAILABLE = False
    AUTONOMOUS_ENGINE_ERR = str(exc)
    _AE_ARCHIVE = "archive_data.json"
    _AE_PENDING = "pending_data.json"
    _AE_LOG = "publish_log.json"
    _AE_SUBS = "subscribers.json"
    _ae_append_log = None
    _ae_check_persist = None
    _ae_commit_archive = None
    _ae_gen_knowledge = None
    _ae_gen_pack = None
    _ae_load_list = None
    _ae_normalize = None
    _ae_save_list = None

ARCHIVE_FILE = _AE_ARCHIVE
PENDING_FILE = _AE_PENDING
PUBLISH_LOG_FILE = _AE_LOG
SUBSCRIBERS_FILE = _AE_SUBS
SAT_SURVEY_FILE = "rif_sat_survey_candidates.json"

st.set_page_config(
    page_title="Rif & Amazigh Heritage Portal",
    page_icon="ⵣ",
    layout="wide",
)

LANG_PIPELINE_VERSION = "v60_strict_per_language_isolation"
NEUTRAL_FALLBACK_LAT = 35.1681
NEUTRAL_FALLBACK_LON = -2.9335

RIF_SURVEY_SECTORS = (
    {
        "id": "amejjaou_coast",
        "name_ar": "ساحل أمجاو وإفري أودادان (آيت سعيد)",
        "name_en": "Amejjaou & Ifri Oudadane Coast (Ait Said)",
        "name_fr": "Côte d'Amejjaou et Ifri Oudadane (Aït Saïd)",
        "name_es": "Costa de Amejjaou e Ifri Oudadane (Ait Said)",
        "name_nl": "Kust van Amejjaou en Ifri Oudadane (Ait Said)",
        "name_de": "Küste von Amejjaou und Ifri Oudadane (Ait Said)",
        "lat": 35.0665,
        "lon": -3.4920,
        "span": 0.045,
    },
    {
        "id": "oued_kert_basin",
        "name_ar": "حوض واد كرت والمدافن الصخرية",
        "name_en": "Oued Kert Basin & Tumuli Zone",
        "name_fr": "Bassin de l'Oued Kert et zone des tumulus",
        "name_es": "Cuenca del Uadi Kert y zona de túmulos",
        "name_nl": "Bekken van de Oued Kert en tumuli-zone",
        "name_de": "Becken des Oued Kert und Tumuli-Zone",
        "lat": 35.1450,
        "lon": -3.5450,
        "span": 0.055,
    },
    {
        "id": "afsou_ifri_nammar",
        "name_ar": "هضبة أفسو ومحيط إفري ن عمار",
        "name_en": "Afsou Plateau & Ifri n'Ammar Surroundings",
        "name_fr": "Plateau d'Afsou et environs d'Ifri n'Ammar",
        "name_es": "Meseta de Afsou y alrededores de Ifri n'Ammar",
        "name_nl": "Plateau van Afsou en omgeving van Ifri n'Ammar",
        "name_de": "Plateau von Afsou und Umgebung von Ifri n'Ammar",
        "lat": 34.8750,
        "lon": -3.6450,
        "span": 0.050,
    },
    {
        "id": "nekor_ajdir",
        "name_ar": "سهل ومرتفعات نكور وأجدير",
        "name_en": "Nekor Valley & Ajdir Highlands",
        "name_fr": "Vallée du Nekor et hauteurs d'Ajdir",
        "name_es": "Valle del Nekor y alturas de Ajdir",
        "name_nl": "Nekor-vallei en hoogland van Ajdir",
        "name_de": "Nekor-Tal und Hochland von Ajdir",
        "lat": 35.1750,
        "lon": -3.8550,
        "span": 0.055,
    },
    {
        "id": "gourougou_tazuda",
        "name_ar": "كتلة غوروغو وتازودا ومحيطها",
        "name_en": "Gourougou & Tazuda Massif",
        "name_fr": "Massif du Gourougou et Tazuda",
        "name_es": "Macizo del Gurugú y Tazuda",
        "name_nl": "Massief van Gourougou en Tazuda",
        "name_de": "Massiv von Gourougou und Tazuda",
        "lat": 35.2450,
        "lon": -2.9850,
        "span": 0.050,
    },
    {
        "id": "beni_bouayach_targuist",
        "name_ar": "مرتفعات الريف الأوسط والممرات الجبلية",
        "name_en": "Central Rif Mountain Corridors",
        "name_fr": "Couloirs montagneux du Rif central",
        "name_es": "Corredores montañosos del Rif central",
        "name_nl": "Bergcorridors van de Centrale Rif",
        "name_de": "Gebirgskorridore des Zentralen Rif",
        "lat": 34.9600,
        "lon": -3.9200,
        "span": 0.060,
    },
    {
        "id": "east_oran_trara",
        "name_ar": "الامتداد الشرقي شرق وهران وترارة",
        "name_en": "Eastern Arc East of Oran & Trara",
        "name_fr": "Arc oriental à l'est d'Oran et Trara",
        "name_es": "Arco oriental al este de Orán y Trara",
        "name_nl": "Oostelijke boog ten oosten van Oran en Trara",
        "name_de": "Östlicher Bogen östlich von Oran und Trara",
        "lat": 35.6900,
        "lon": -0.6300,
        "span": 0.140,
    },
    {
        "id": "south_fes_meknes",
        "name_ar": "الامتداد الجنوبي جنوب فاس ومكناس",
        "name_en": "Southern Arc South of Fez & Meknes",
        "name_fr": "Arc méridional au sud de Fès et de Meknès",
        "name_es": "Arco meridional al sur de Fez y Mequínez",
        "name_nl": "Zuidelijke boog ten zuiden van Fez en Meknes",
        "name_de": "Südlicher Bogen südlich von Fès und Meknès",
        "lat": 33.7800,
        "lon": -5.3200,
        "span": 0.140,
    },
    {
        "id": "atlantic_rif_lixus",
        "name_ar": "الواجهة الأطلسية ليكسوس والعرائش",
        "name_en": "Atlantic Rim Lixus & Larache",
        "name_fr": "Façade atlantique de Lixus et Larache",
        "name_es": "Frente atlántico de Lixus y Larache",
        "name_nl": "Atlantische zone van Lixus en Larache",
        "name_de": "Atlantischer Raum von Lixus und Larache",
        "lat": 35.1997,
        "lon": -6.1106,
        "span": 0.080,
    },
)

CATEGORY_ORDER = ("fortress", "capital", "cave", "zenata")
GEMINI_MODELS = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
)

_MODEL_DISCOVERY_CACHE = {"ts": 0.0, "sig": "", "models": []}

TIFINAGH_TO_LATIN = {
    "ⴰ": "a", "ⴱ": "b", "ⴳ": "g", "ⴳⵯ": "gʷ", "ⴷ": "d", "ⴹ": "ḍ",
    "ⴻ": "e", "ⴼ": "f", "ⴽ": "k", "ⴽⵯ": "kʷ", "ⵀ": "h", "ⵃ": "ḥ",
    "ⵄ": "ɛ", "ⵅ": "x", "ⵇ": "q", "ⵉ": "i", "ⵊ": "j", "ⵍ": "l",
    "ⵎ": "m", "ⵏ": "n", "ⵓ": "u", "ⵔ": "r", "ⵕ": "ṛ", "ⵖ": "ɣ",
    "ⵙ": "s", "ⵚ": "ṣ", "ⵛ": "c", "ⵜ": "t", "ⵟ": "ṭ", "ⵡ": "w",
    "ⵢ": "y", "ⵣ": "z", "ⵥ": "ẓ",
}

LATIN_TO_TIFINAGH_MULTI = {
    "gʷ": "ⴳⵯ", "kʷ": "ⴽⵯ",
    "ch": "ⵛ", "sh": "ⵛ", "gh": "ⵖ", "kh": "ⵅ",
    "th": "ⵜ", "dh": "ⴷ", "dz": "ⵣ", "ts": "ⵜⵙ",
}

LATIN_TO_TIFINAGH_SINGLE = {
    "a": "ⴰ", "b": "ⴱ", "c": "ⵛ", "ç": "ⵙ", "d": "ⴷ", "ḍ": "ⴹ",
    "e": "ⴻ", "ɛ": "ⵄ", "f": "ⴼ", "g": "ⴳ", "ɣ": "ⵖ",
    "h": "ⵀ", "ḥ": "ⵃ", "i": "ⵉ", "j": "ⵊ", "k": "ⴽ", "l": "ⵍ",
    "m": "ⵎ", "n": "ⵏ", "o": "ⵓ", "p": "ⴱ", "q": "ⵇ", "r": "ⵔ",
    "ṛ": "ⵕ", "s": "ⵙ", "ṣ": "ⵚ", "t": "ⵜ", "ṭ": "ⵟ", "u": "ⵓ",
    "v": "ⴼ", "w": "ⵡ", "x": "ⵅ", "y": "ⵢ", "z": "ⵣ", "ẓ": "ⵥ",
}

_MULTI_KEYS_SORTED = sorted(LATIN_TO_TIFINAGH_MULTI.keys(), key=lambda x: -len(x))
_MULTI_TOKEN_RE = re.compile(
    "|".join(re.escape(k) for k in _MULTI_KEYS_SORTED),
    flags=re.IGNORECASE,
)


def latin_to_tifinagh(text):
    if not isinstance(text, str) or not text:
        return ""
    s = text.lower()
    placeholders = {}

    def _multi_repl(match):
        tok = match.group(0).lower()
        glyph = LATIN_TO_TIFINAGH_MULTI.get(tok, tok)
        key = f"\x00{len(placeholders)}\x00"
        placeholders[key] = glyph
        return key

    s = _MULTI_TOKEN_RE.sub(_multi_repl, s)
    out_chars = [LATIN_TO_TIFINAGH_SINGLE.get(ch, ch) for ch in s]
    res = "".join(out_chars)
    for ph, gl in placeholders.items():
        res = res.replace(ph, gl)
    return res


def tifinagh_to_latin(text):
    if not isinstance(text, str) or not text:
        return ""
    s = text
    for t, l in sorted(TIFINAGH_TO_LATIN.items(), key=lambda x: -len(x[0])):
        s = s.replace(t, l)
    return s


def transliterate_latin_runs_to_tifinagh(text_val):
    if not isinstance(text_val, str) or not text_val:
        return ""
    return re.sub(
        r"[A-Za-zÀ-ÿɛɣḥṛṣṭḍẓʷ]+",
        lambda m: latin_to_tifinagh(m.group(0)),
        text_val,
    )


def get_sector_label(sec_dict, lang_c):
    if not isinstance(sec_dict, dict):
        return ""
    if lang_c == "ar":
        return sec_dict.get("name_ar") or sec_dict.get("name_fr") or sec_dict.get("name_en") or ""
    if lang_c == "fr":
        return sec_dict.get("name_fr") or sec_dict.get("name_ar") or sec_dict.get("name_en") or ""
    if lang_c == "es":
        return sec_dict.get("name_es") or sec_dict.get("name_fr") or sec_dict.get("name_en") or ""
    if lang_c == "nl":
        return sec_dict.get("name_nl") or sec_dict.get("name_en") or sec_dict.get("name_fr") or ""
    if lang_c == "de":
        return sec_dict.get("name_de") or sec_dict.get("name_fr") or sec_dict.get("name_en") or ""
    if lang_c == "zgh":
        return transliterate_latin_runs_to_tifinagh(sec_dict.get("name_en") or sec_dict.get("name_fr") or "")
    return sec_dict.get("name_en") or sec_dict.get("name_fr") or ""


UI = {
    "ar": {
        "name": "العربية",
        "tts": "ar",
        "dir": "rtl",
        "cal_prefix": "التقويم الأمازيغي",
        "months": {
            1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل",
            5: "ماي", 6: "يونيو", 7: "يوليوز", 8: "غشت",
            9: "شتنبر", 10: "أكتوبر", 11: "نونبر", 12: "دجنبر",
        },
        "menu_lbl": "القائمة الرئيسية",
        "lang_lbl": "اللغة",
        "quick_jump_lbl": "انتقال سريع للقسم",
        "spotlight_badge": "ملف مختار",
        "clear_spot": "عرض الكل",
        "refresh_lbl": "تحديث موجز اليوم",
        "hero": "البوابة العالمية للهوية الأمازيغية وتاريخ الريف الكبير والمور",
        "sub": "منظومة أكاديمية ودبلوماسية ذاتية التوسع لتوثيق الريف وأمجاو والمور من شرق وهران مروراً بجنوب فاس ومكناس إلى الأطلسي عبر المسح الفضائي",
        "support_btn": "دعم الأرشيف",
        "nl_ph": "بريدك الإلكتروني للنشرة",
        "nl_btn": "اشتراك",
        "s1_t": "175,000 سنة",
        "s1_d": "إفري ن عمار (أفسو)",
        "s2_t": "15,000 سنة",
        "s2_d": "تافوغالت (الحمض النووي)",
        "s3_t": "7,600 سنة",
        "s3_d": "إفري أودادان وأمجاو",
        "s4_t": "موقعاً موثقاً",
        "s4_d": "الخريطة والأرشيف",
        "nav": (
            "خريطة القمر الاصطناعي والصور",
            "المدافع الأكاديمي (صوت ونص)",
            "رادار كشف التضليل والتزوير",
            "مولّد ملفات اليونسكو والأمم المتحدة",
            "مخرج الأفلام الوثائقية",
            "درع الذاكرة (دحض الأساطير)",
            "الاقتباسات الأكاديمية (APA)",
            "اختبار الذاكرة التفاعلي",
            "الخط الزمني الحضاري",
            "المرصد اليومي والمترجم",
            "الإدارة والنشر الذاتي (AI)",
            "المسح الفضائي التلقائي للريف",
        ),
        "chat_ph": "اسأل عن الريف، أمجاو، المور، وليلي، وهران، فاس ومكناس، الأطلسي...",
        "search_ph": "ابحث (أمجاو، وليلي، تافوغالت، نكور، وهران، مكناس، العرائش)...",
        "cat_filter": "تصنيف المواقع حسب الطبيعة:",
        "cat_all": "جميع الفئات",
        "cats": {
            "fortress": "قلاع وحصون دفاعية",
            "capital": "حواضر وعواصم المور والإمارات",
            "cave": "مغارات ومواقع ما قبل التاريخ",
            "zenata": "مدافن ميغاليتية ومجالات زناتية",
        },
        "map_layer": "نوع الخريطة:",
        "map_sat": "قمر اصطناعي عالي الدقة",
        "map_str": "خريطة التضاريس والطرق",
        "sources_lbl": "المصادر",
        "tarifit_lbl": "الريفية",
        "loc_prec_lbl": "دقة الموقع",
        "unverified_coords_lbl": "غير مؤكد / مفقود",
        "prec_map": {
            "exact": "إحداثيات موقع محددة",
            "local_area": "نطاق محلي موثّق",
            "regional_zone": "مجال إقليمي تقديري",
        },
        "myth_lbl": "الادعاء أو الأسطورة",
        "fact_lbl": "الحقيقة العلمية الموثقة",
        "audit_label": "الصق الادعاء أو النص المراد فحصه وتدقيقه:",
        "audit_btn": "تدقيق وتفكيك المغالطات",
        "quiz_gen_btn": "توليد سؤال تحدٍ جديد",
        "quiz_verify_btn": "تحقق من الإجابة",
        "quiz_opt_lbl": "اختر إجابة",
        "tr_btn": "ترجمة",
        "tr_ph": "أدخل النص المراد ترجمته...",
        "tif_lbl": "حروف تيفيناغ",
        "lat_lbl": "حروف لاتينية",
        "adm_topic_lbl": "موضوع التوسع المعرفي",
        "adm_count_lbl": "عدد العناصر",
        "adm_mins_lbl": "الفاصل بالدقائق",
        "adm_auto_lbl": "نشر تلقائي فوري",
        "adm_cycle_lbl": "تفعيل الدورة التلقائية أثناء الجلسة",
        "adm_run_lbl": "توليد وتحديث المعرفة",
        "upd_tag_prefix": "تحديث مقترح لموضوع منشور",
        "new_tag": "موضوع جديد",
        "no_logs": "لا يوجد سجل نشر متاح حالياً.",
        "no_new_items": "لم يتم توليد عناصر جديدة حالياً.",
        "added_prefix": "تمت الإضافة",
        "approve_btn": "اعتماد ونشر",
        "discard_btn": "حذف",
        "invalid_email": "بريد إلكتروني غير صحيح.",
        "exists_email": "أنت مشترك بالفعل في النشرة.",
        "sub_ok": "تم تسجيل اشتراكك بنجاح.",
        "api_missing": "الخدمة غير متاحة حالياً بسبب نقص إعدادات الربط (GEMINI_API_KEY).",
        "req_error": "تعذّر إتمام الطلب حالياً. يرجى المحاولة لاحقاً.",
        "loading_lbl": "جارٍ المعالجة...",
        "prev_page": "السابق ▶",
        "next_page": "◀ التالي",
        "site_of": "موقع {cur} من {tot}",
        "only_new_lbl": "الإضافات الجديدة فقط",
        "compare_title": "مقارنة سريعة بين موقعين",
        "cite_site_btn": "توليد اقتباس للموقع المحدد",
        "export_lbl": "تصدير النتائج",
        "download_lbl": "تحميل الملف الكامل",
        "share_toggle_btn": "مشاركة",
        "audio_btn": "استماع صوتي",
        "dossier_types": (
            "ملف ترشيح للتراث العالمي لليونسكو",
            "ملف التراث الثقافي غير المادي لليونسكو",
            "مذكرة سياسات ثقافية ولغوية للأمم المتحدة",
            "رد أكاديمي علمي للمجلات والمتاحف الدولية",
        ),
        "dossier_langs": ("العربية", "الفرنسية", "الإنجليزية", "الإسبانية"),
        "durations": ("60 ثانية", "5 دقائق"),
        "top_btn": "⬆️ الأعلى",
    },
    "en": {
        "name": "English",
        "tts": "en",
        "dir": "ltr",
        "cal_prefix": "Amazigh Calendar",
        "months": {
            1: "Yennayer", 2: "Furar", 3: "Meɣres", 4: "Ibrir",
            5: "Mayyu", 6: "Yunyu", 7: "Yulyuz", 8: "Ɣuct",
            9: "Cutanbir", 10: "Ktuber", 11: "Nuwanbir", 12: "Dujanbir",
        },
        "menu_lbl": "Main Menu",
        "lang_lbl": "Language",
        "quick_jump_lbl": "Quick section jump",
        "spotlight_badge": "Featured Dossier",
        "clear_spot": "Show All",
        "refresh_lbl": "Refresh today's briefing",
        "hero": "Global Portal of Amazigh Identity, the Mauri, and Greater Rif History",
        "sub": "Self-expanding system documenting Rif, Amejjaou, and Mauri heritage from east of Oran via south of Fez and Meknes to the Atlantic via continuous satellite survey",
        "support_btn": "Support Archive",
        "nl_ph": "Your email for the newsletter",
        "nl_btn": "Subscribe",
        "s1_t": "175,000 Years",
        "s1_d": "Ifri n'Ammar (Afsou)",
        "s2_t": "15,000 Years",
        "s2_d": "Tafoughalt (Ancient DNA)",
        "s3_t": "7,600 Years",
        "s3_d": "Ifri Oudadane & Amejjaou",
        "s4_t": "Documented Sites",
        "s4_d": "Map & Archive",
        "nav": (
            "Satellite Map & Photo Archive",
            "Academic Defender (Audio & Text)",
            "Misinformation & Distortion Radar",
            "UNESCO & UN Dossier Generator",
            "Documentary Director",
            "Memory Shield (Debunking Myths)",
            "Academic Citations",
            "Interactive Heritage Quiz",
            "Civilizational Timeline",
            "Daily Observatory & Translator",
            "Autonomous Management & Publishing",
            "Continuous Rif Satellite Survey",
        ),
        "chat_ph": "Ask about the Rif, Amejjaou, the Mauri, Oran, Fez, Meknes, Atlantic...",
        "search_ph": "Search (Amejjaou, Volubilis, Oran, Meknes, Fez, Lixus, Nekor)...",
        "cat_filter": "Filter sites by nature:",
        "cat_all": "All Categories",
        "cats": {
            "fortress": "Fortresses & Defensive Strongholds",
            "capital": "Mauri Capitals, Cities & Emirates",
            "cave": "Prehistoric Caves & Sites",
            "zenata": "Megalithic Tombs & Zenata Domains",
        },
        "map_layer": "Map Layer:",
        "map_sat": "High-Resolution Satellite",
        "map_str": "Terrain & Road Map",
        "sources_lbl": "Sources",
        "tarifit_lbl": "Tarifit",
        "loc_prec_lbl": "Location Precision",
        "unverified_coords_lbl": "Unverified / missing",
        "prec_map": {
            "exact": "Verified point coordinates",
            "local_area": "Documented local area",
            "regional_zone": "Estimated regional zone",
        },
        "myth_lbl": "Claim or Myth",
        "fact_lbl": "Verified Scientific Fact",
        "audit_label": "Paste the claim or text to audit and verify:",
        "audit_btn": "Audit & Dismantle Distortions",
        "quiz_gen_btn": "Generate New Challenge Question",
        "quiz_verify_btn": "Verify Answer",
        "quiz_opt_lbl": "Select an option",
        "tr_btn": "Translate",
        "tr_ph": "Enter text to translate...",
        "tif_lbl": "Tifinagh",
        "lat_lbl": "Latin",
        "adm_topic_lbl": "Knowledge Expansion Topic",
        "adm_count_lbl": "Count",
        "adm_mins_lbl": "Minutes",
        "adm_auto_lbl": "Immediate Auto-Publish",
        "adm_cycle_lbl": "Enable periodic cycle during session",
        "adm_run_lbl": "Generate & Update Knowledge",
        "upd_tag_prefix": "Proposed update for published topic",
        "new_tag": "New topic",
        "no_logs": "No publication log available yet.",
        "no_new_items": "No new items generated yet.",
        "added_prefix": "Added",
        "approve_btn": "Approve & Publish",
        "discard_btn": "Discard",
        "invalid_email": "Invalid email address.",
        "exists_email": "You are already subscribed to the newsletter.",
        "sub_ok": "Your subscription has been recorded.",
        "api_missing": "Service temporarily unavailable due to missing API credentials.",
        "req_error": "Unable to process the request right now. Please try again later.",
        "loading_lbl": "Processing...",
        "prev_page": "◀ Previous",
        "next_page": "Next ▶",
        "site_of": "Site {cur} of {tot}",
        "only_new_lbl": "New additions only",
        "compare_title": "Quick comparison between two sites",
        "cite_site_btn": "Generate citation for selected site",
        "export_lbl": "Export results",
        "download_lbl": "Download complete file",
        "share_toggle_btn": "Share",
        "audio_btn": "Listen audio",
        "dossier_types": (
            "UNESCO World Heritage Tentative Nomination",
            "UNESCO Intangible Cultural Heritage Dossier",
            "UN Cultural & Linguistic Policy Brief",
            "Academic Rebuttal Brief for International Journals & Museums",
        ),
        "dossier_langs": ("English", "French", "Arabic", "Spanish"),
        "durations": ("60 seconds", "5 minutes"),
        "top_btn": "⬆️ Top",
    },
    "fr": {
        "name": "Français",
        "tts": "fr",
        "dir": "ltr",
        "cal_prefix": "Calendrier amazigh",
        "months": {
            1: "Yennayer", 2: "Furar", 3: "Meɣres", 4: "Ibrir",
            5: "Mayyu", 6: "Yunyu", 7: "Yulyuz", 8: "Ɣuct",
            9: "Cutanbir", 10: "Ktuber", 11: "Nuwanbir", 12: "Dujanbir",
        },
        "menu_lbl": "Menu principal",
        "lang_lbl": "Langue",
        "quick_jump_lbl": "Accès rapide à la section",
        "spotlight_badge": "Dossier sélectionné",
        "clear_spot": "Tout afficher",
        "refresh_lbl": "Actualiser le briefing du jour",
        "hero": "Portail Mondial de l'Identité Amazighe, des Maures et du Grand Rif",
        "sub": "Système autonome documentant le Rif, Amejjaou et les Maures de l'est d'Oran via le sud de Fès et de Meknès jusqu'à l'Atlantique par prospection satellitaire",
        "support_btn": "Soutenir l'archive",
        "nl_ph": "Votre adresse e-mail pour le bulletin",
        "nl_btn": "S'inscrire",
        "s1_t": "175 000 ans",
        "s1_d": "Ifri n'Ammar (Afsou)",
        "s2_t": "15 000 ans",
        "s2_d": "Tafoughalt (ADN ancien)",
        "s3_t": "7 600 ans",
        "s3_d": "Ifri Oudadane et Amejjaou",
        "s4_t": "Sites documentés",
        "s4_d": "Carte et archive",
        "nav": (
            "Carte satellite et archive photo",
            "Défenseur académique (audio et texte)",
            "Radar anti-désinformation",
            "Générateur de dossiers UNESCO et ONU",
            "Réalisateur de documentaires",
            "Bouclier de la mémoire",
            "Citations académiques",
            "Quiz interactif du patrimoine",
            "Chronologie civilisationnelle",
            "Observatoire quotidien et traducteur",
            "Gestion et publication autonome",
            "Prospection satellitaire continue du Rif",
        ),
        "chat_ph": "Posez une question sur le Rif, Amejjaou, les Maures, Oran, Fès, Meknès, l'Atlantique...",
        "search_ph": "Rechercher (Amejjaou, Volubilis, Oran, Meknès, Fès, Lixus, Nekor)...",
        "cat_filter": "Classer les sites selon leur nature :",
        "cat_all": "Toutes les catégories",
        "cats": {
            "fortress": "Forteresses et places défensives",
            "capital": "Cités, capitales maures et émirats",
            "cave": "Grottes et sites préhistoriques",
            "zenata": "Tumulus mégalithiques et espaces zénètes",
        },
        "map_layer": "Type de carte :",
        "map_sat": "Imagerie satellite haute résolution",
        "map_str": "Carte topographique et routes",
        "sources_lbl": "Sources",
        "tarifit_lbl": "Tarifit",
        "loc_prec_lbl": "Précision de localisation",
        "unverified_coords_lbl": "Non confirmée / manquante",
        "prec_map": {
            "exact": "Coordonnées ponctuelles vérifiées",
            "local_area": "Zone locale documentée",
            "regional_zone": "Périmètre régional estimé",
        },
        "myth_lbl": "Allégation ou mythe",
        "fact_lbl": "Fait scientifique établi",
        "audit_label": "Collez l'affirmation ou le texte à vérifier et analyser :",
        "audit_btn": "Auditer et réfuter les distorsions",
        "quiz_gen_btn": "Générer une nouvelle question",
        "quiz_verify_btn": "Vérifier la réponse",
        "quiz_opt_lbl": "Choisir une réponse",
        "tr_btn": "Traduire",
        "tr_ph": "Saisissez le texte à traduire...",
        "tif_lbl": "Tifinagh",
        "lat_lbl": "Latin",
        "adm_topic_lbl": "Thème d'expansion des connaissances",
        "adm_count_lbl": "Nombre d'éléments",
        "adm_mins_lbl": "Intervalle en minutes",
        "adm_auto_lbl": "Publication automatique immédiate",
        "adm_cycle_lbl": "Activer le cycle automatique pendant la session",
        "adm_run_lbl": "Générer et mettre à jour les connaissances",
        "upd_tag_prefix": "Mise à jour proposée pour un sujet publié",
        "new_tag": "Nouveau sujet",
        "no_logs": "Aucun journal de publication disponible pour le moment.",
        "no_new_items": "Aucun nouvel élément généré pour le moment.",
        "added_prefix": "Ajouté",
        "approve_btn": "Approuver et publier",
        "discard_btn": "Supprimer",
        "invalid_email": "Adresse e-mail invalide.",
        "exists_email": "Vous êtes déjà inscrit au bulletin.",
        "sub_ok": "Votre inscription a bien été enregistrée.",
        "api_missing": "Service indisponible pour le moment : clé API manquante.",
        "req_error": "Impossible de traiter la demande pour le moment. Réessayez plus tard.",
        "loading_lbl": "Traitement en cours...",
        "prev_page": "◀ Précédent",
        "next_page": "Suivant ▶",
        "site_of": "Site {cur} sur {tot}",
        "only_new_lbl": "Ajouts récents uniquement",
        "compare_title": "Comparaison rapide entre deux sites",
        "cite_site_btn": "Générer une citation pour le site sélectionné",
        "export_lbl": "Exporter les résultats",
        "download_lbl": "Télécharger le document",
        "share_toggle_btn": "Partager",
        "audio_btn": "Écouter l'audio",
        "dossier_types": (
            "Proposition d'inscription sur la liste indicative du patrimoine mondial de l'UNESCO",
            "Dossier du patrimoine culturel immatériel de l'UNESCO",
            "Note de politique culturelle et linguistique pour l'ONU",
            "Argumentaire académique pour revues et musées internationaux",
        ),
        "dossier_langs": ("Français", "Arabe", "Anglais", "Espagnol"),
        "durations": ("60 secondes", "5 minutes"),
        "top_btn": "⬆️ Haut",
    },
    "zgh": {
        "name": "ⵜⴰⵎⴰⵣⵉⵖⵜ (ⵜⵉⴼⵉⵏⴰⵖ)",
        "tts": "fr",
        "dir": "ltr",
        "cal_prefix": "ⴰⵙⴳⴳⵯⴰⵙ ⴰⵎⴰⵣⵉⵖ",
        "months": {
            1: "ⵉⵏⵏⴰⵢⵔ", 2: "ⴱⵕⴰⵢⵕ", 3: "ⵎⴰⵕⵚ", 4: "ⵉⴱⵔⵉⵔ",
            5: "ⵎⴰⵢⵢⵓ", 6: "ⵢⵓⵏⵢⵓ", 7: "ⵢⵓⵍⵢⵓⵣ", 8: "ⵖⵓⵛⵜ",
            9: "ⵛⵓⵜⴰⵏⴱⵉⵔ", 10: "ⴽⵜⵓⴱⵔ", 11: "ⵏⵓⵡⴰⵏⴱⵉⵔ", 12: "ⴷⵓⵊⴰⵏⴱⵉⵔ",
        },
        "menu_lbl": "ⵓⵎⵓⵖ ⴰⴷⵙⵍⴰⵏ",
        "lang_lbl": "ⵜⵓⵜⵍⴰⵢⵜ",
        "quick_jump_lbl": "ⴰⵣⵣⵔⴰⵢ ⴰⵔⵓⵔⴰⴷ",
        "spotlight_badge": "ⴰⴼⴰⵢⵍⵓ ⵉⵜⵜⵓⵙⵜⴰⵢⵏ",
        "clear_spot": "ⵙⴽⵏ ⴽⵓⵍⵍⵓ",
        "refresh_lbl": "ⴰⵙⵎⴰⵢⵏⵓ ⵏ ⵡⴰⵙⵙ",
        "hero": "ⴰⴳⴰⴷⵉⵔ ⴰⵎⴰⴹⵍⴰⵏ ⵏ ⵜⵎⴰⴳⵉⵜ ⵜⴰⵎⴰⵣⵉⵖⵜ ⴷ ⵓⵎⵣⵔⵓⵢ ⵏ ⴰⵔⵔⵉⴼ ⴰⵎⵇⵇⵔⴰⵏ ⴷ ⵉⵎⵓⵔⵉⵢⵏ",
        "sub": "ⴰⵏⴳⵔⴰⵡ ⴰⵙⵉⵍⴰⵏ ⴰⴷⵙⵍⴰⵏ ⵉⵜⵜⴰⵔⴰⵏ ⴰⵔⵔⵉⴼ ⴷ ⴰⵎⴻⵊⵊⴰⵓ ⴷ ⵉⵎⵓⵔⵉⵢⵏ ⵙⴳ ⵓⴳⵎⵎⵓⴹ ⵏ ⵡⴰⵀⵔⴰⵏ ⴰⵔ ⴰⵏⵥⵓⵍ ⵏ ⴼⴰⵙ ⴷ ⵎⴽⵏⴰⵙ ⴰⵔ ⴰⵏⴰⵟⵍⴰⵏⵜⵉ ⵙ ⵓⵙⵉⴳⴳⵍ ⵙ ⵉⴳⵏⵏⴰ",
        "support_btn": "ⴰⵙⴷⵓⵙ ⵏ ⵓⵙⵖⵍ",
        "nl_ph": "ⵉⵎⴰⵢⵍ ⵏⵏⴽ ⵉ ⵜⴱⵔⴰⵜ",
        "nl_btn": "ⴰⵣⵎⵎⴻⵎ",
        "s1_t": "175,000 ⵏ ⵓⵙⴳⴳⵯⴰⵙ",
        "s1_d": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ (ⴰⴼⵙⵓ)",
        "s2_t": "15,000 ⵏ ⵓⵙⴳⴳⵯⴰⵙ",
        "s2_d": "ⵜⴰⴼⵓⵖⴰⵍⵜ (ADN)",
        "s3_t": "7,600 ⵏ ⵓⵙⴳⴳⵯⴰⵙ",
        "s3_d": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷ ⴰⵎⴻⵊⵊⴰⵓ",
        "s4_t": "ⵉⵙⵉⵜⵏ ⵉⵜⵜⵓⵙⵏⵎⴰⵍⵏ",
        "s4_d": "ⵜⴰⴽⴰⵕⴹⴰ ⴷ ⵓⵙⵖⵍ",
        "nav": (
            "ⵜⴰⴽⴰⵕⴹⴰ ⵏ ⵓⵊⵏⵏⴰ ⴷ ⵜⵡⵍⴰⴼⵉⵏ",
            "ⴰⵎⴰⴷⴼⴰⵄ ⴰⵙⵉⵍⴰⵏ (ⵉⵎⵙⵍⵉ ⴷ ⵓⴹⵕⵉⵚ)",
            "ⴰⵔⴰⴷⴰⵔ ⵏ ⵓⵙⵎⴰⵏ ⵏ ⵜⵙⴽⴽⵉⵔⵉⵏ",
            "ⴰⵎⵙⴽⴰⵔ ⵏ ⵉⴼⴰⵢⵍⴰⵜⵏ ⵏ UNESCO ⴷ ONU",
            "ⴰⵎⵙⵓⴼⵖ ⵏ ⵉⴼⵉⵍⵎⵏ ⵉⵎⵣⵔⵓⵢⴰⵏ",
            "ⴰⴳⴰⵎⵎⴰⵢ ⵏ ⵜⴽⵜⵉⵜ",
            "ⵜⵉⵏⴰⵡⵉⵏ ⵜⵉⵙⵉⵍⴰⵏⵉⵏ",
            "ⴰⵙⴽⴽⵉⴷ ⴰⵎⵣⵔⵓⵢⴰⵏ",
            "ⴰⵣⵎⵣ ⴰⵖⵔⵎⴰⵏ",
            "ⴰⵎⴰⵥⴰⵢ ⵏ ⴽⵓⵢⴰⵙⵙ ⴷ ⵓⵙⵓⵖⵍ",
            "ⴰⵙⵡⵓⴷⴷⵓ ⴷ ⵓⴼⵙⵙⴰⵔ ⴰⵙⵉⵍⴰⵏ",
            "ⴰⵙⵉⴳⴳⵍ ⵙ ⵉⴳⵏⵏⴰ ⵏ ⴰⵔⵔⵉⴼ",
        ),
        "chat_ph": "ⵙⵇⵙⵉ ⵖⴼ ⴰⵔⵔⵉⴼ، ⴰⵎⴻⵊⵊⴰⵓ، ⵉⵎⵓⵔⵉⵢⵏ، ⵡⴰⵀⵔⴰⵏ، ⴼⴰⵙ، ⵎⴽⵏⴰⵙ، ⴰⵏⴰⵟⵍⴰⵏⵜⵉ...",
        "search_ph": "ⵔⵣⵓ (ⴰⵎⴻⵊⵊⴰⵓ، ⵡⴰⵍⵉⵍⵉ، ⵡⴰⵀⵔⴰⵏ، ⵎⴽⵏⴰⵙ، ⴼⴰⵙ، ⵍⵉⴽⵙⵓⵙ، ⵏⴽⵓⵔ)...",
        "cat_filter": "ⴰⵙⵙⵓⵎⵔ ⵏ ⵉⵙⵉⵜⵏ:",
        "cat_all": "ⴽⵓⵍⵍⵓ ⵜⴰⴳⴳⴰⵢⵉⵏ",
        "cats": {
            "fortress": "ⵜⵉⵖⵔⵎⴰⵜⵉⵏ ⴷ ⵉⵖⵔⵎⴰⵏ",
            "capital": "ⵜⵉⵖⵔⵎⴰⵜⵉⵏ ⴷ ⵜⵎⴰⵣⵉⵖⵜ ⵜⴰⵎⵇⵇⵔⴰⵏⵜ",
            "cave": "ⵉⴼⵔⴰⵏ ⵉⵎⵣⵡⵓⵔⴰ",
            "zenata": "ⵉⵙⵎⴹⴰⵍ ⴷ ⵣⵏⴰⵜⴰ",
        },
        "map_layer": "ⴰⵏⴰⵡ ⵏ ⵜⴽⴰⵕⴹⴰ:",
        "map_sat": "ⴰⵊⵏⵏⴰ ⵉⵜⵜⴱⴰⵢⵏ",
        "map_str": "ⵜⴰⴽⴰⵕⴹⴰ ⵏ ⵉⴱⵔⵉⴷⵏ",
        "sources_lbl": "ⵉⵙⴰⵖⵓⵍⵏ",
        "tarifit_lbl": "ⵜⴰⵔⵉⴼⵉⵜ",
        "loc_prec_lbl": "ⵜⴰⵎⵍⴷⴰ ⵏ ⵓⴷⵖⴰⵔ",
        "unverified_coords_lbl": "ⵓⵔ ⵉⵜⵜⵓⵙⵖⵍ / ⵉⵖⴰⴱ",
        "prec_map": {
            "exact": "ⵉⵙⵓⵖⴰⵍ ⵉⵜⵜⵓⵙⵏⵎⴰⵍⵏ",
            "local_area": "ⵜⴰⵎⵏⴰⴹⵜ ⵜⴰⴷⵖⵔⴰⵏⵜ",
            "regional_zone": "ⵜⴰⵎⵏⴰⴹⵜ ⵜⴰⵎⴰⵜⴰⵢⵜ",
        },
        "myth_lbl": "ⴰⵙⵓⵎⵔ ⵏⵖ ⵜⴰⵏⴼⵓⵙⵜ",
        "fact_lbl": "ⵜⵉⴷⵜ ⵜⴰⵎⴰⵙⵙⴰⵏⵜ",
        "audit_label": "ⵙⵙⴽⵛⵎ ⴰⴹⵕⵉⵚ ⴰⴷ ⵉⵜⵜⵓⵙⵎⴰⵏ:",
        "audit_btn": "ⴰⵙⵎⴰⵏ ⴷ ⵓⵙⵙⵔⵖ",
        "quiz_gen_btn": "ⵙⴽⵔ ⴰⵙⵇⵙⵉ ⴰⵎⴰⵢⵏⵓ",
        "quiz_verify_btn": "ⵙⵙⵏ ⵜⵉⵔⵉⵔⵉⵜ",
        "quiz_opt_lbl": "ⵙⵜⴰⵢ ⵜⵉⵔⵉⵔⵉⵜ",
        "tr_btn": "ⵙⵓⵖⵍ",
        "tr_ph": "ⴰⵔⴰ ⴰⴹⵕⵉⵚ ⴰⴷ ⵉⵜⵜⵓⵙⵓⵖⵍⵏ...",
        "tif_lbl": "ⵜⵉⴼⵉⵏⴰⵖ",
        "lat_lbl": "ⴰⵍⴰⵜⵉⵏ",
        "adm_topic_lbl": "ⴰⵙⵏⵜⵍ ⵏ ⵓⵙⵖⵍ",
        "adm_count_lbl": "ⴰⵎⴹⴰⵏ",
        "adm_mins_lbl": "ⵜⵉⵎⵉⴽⵉⵏ",
        "adm_auto_lbl": "ⴰⴼⵙⵙⴰⵔ ⴰⵙⵉⵍⴰⵏ",
        "adm_cycle_lbl": "ⵙⵡⵓⵔⵉ ⵜⴰⵡⴰⵍⴰ ⵜⴰⵙⵉⵍⴰⵏⵜ",
        "adm_run_lbl": "ⵙⴽⵔ ⴷ ⵙⵎⴰⵢⵏⵓ ⵜⴰⵎⴰⵙⵙⴰⵏⵜ",
        "upd_tag_prefix": "ⴰⵙⵎⴰⵢⵏⵓ ⵉⵜⵜⵓⵙⵓⵎⵔⵏ",
        "new_tag": "ⴰⵙⵏⵜⵍ ⴰⵎⴰⵢⵏⵓ",
        "no_logs": "ⵓⵔ ⵉⵍⵍⵉ ⵓⵖⵍⴰⵍ ⵏ ⵓⴼⵙⵙⴰⵔ ⴰⵔ ⴷⴰⵖ.",
        "no_new_items": "ⵓⵔ ⵜⵜⵓⵙⴽⴰⵔⵏⵜ ⵜⵖⴰⵡⵙⵉⵡⵉⵏ ⵜⵉⵎⴰⵢⵏⵓⵜⵉⵏ ⴰⵔ ⴷⴰⵖ.",
        "added_prefix": "ⵉⵜⵜⵓⵔⵏⴰ",
        "approve_btn": "ⵇⴱⵍ ⴷ ⴼⵙⵙⵔ",
        "discard_btn": "ⴽⴽⵙ",
        "invalid_email": "ⵉⵎⴰⵢⵍ ⵓⵔ ⵉⵖⵉⵢⵏ.",
        "exists_email": "ⵜⵣⵎⵎⴻⵎⴷ ⵢⴰⴷ ⴳ ⵜⴱⵔⴰⵜ.",
        "sub_ok": "ⵉⵜⵜⵓⵣⵎⵎⴻⵎ ⵓⵣⵎⵎⴻⵎ ⵏⵏⴽ ⵙ ⵓⵎⵓⵔⵙ.",
        "api_missing": "ⴰⵎⴰⴹⴰⵍ ⵓⵔ ⵉⵍⵍⵉ ⴰⵔ ⴷⴰⵖ.",
        "req_error": "ⵓⵔ ⵏⵣⵎⵉⵔ ⴰⴷ ⵏⵙⵡⵓⵔⵉ ⴰⵙⵓⵜⵔ ⴰⵔ ⴷⴰⵖ.",
        "loading_lbl": "ⵉⵜⵜⵓⵙⵡⵓⵔⴰ...",
        "prev_page": "◀ ⴰⵣⵡⴰⵔ",
        "next_page": "ⴰⴹⴼⴰⵔ ▶",
        "site_of": "ⴰⵙⵉⵜ {cur} ⵙⴳ {tot}",
        "only_new_lbl": "ⵜⵉⵎⵔⵏⴰⵡⵉⵏ ⵜⵉⵎⴰⵢⵏⵓⵜⵉⵏ ⴽⴰ",
        "compare_title": "ⴰⵙⵎⵣⴰⵣⴰⵍ ⴳⵔ ⵙⵉⵏ ⵉⵙⵉⵜⵏ",
        "cite_site_btn": "ⵙⴽⵔ ⵜⵉⵏⴰⵡⵜ ⵉ ⵓⵙⵉⵜ",
        "export_lbl": "ⴰⵙⵙⵓⴼⵖ ⵏ ⵜⵢⴰⴼⵓⵜⵉⵏ",
        "download_lbl": "ⴰⴳⵎ ⴰⴼⴰⵢⵍⵓ",
        "share_toggle_btn": "ⴱⴹⵓ",
        "audio_btn": "ⵙⵙⴼⵍⴷ ⵉ ⵉⵎⵙⵍⵉ",
        "dossier_types": (
            "ⴰⵙⵓⵎⵔ ⵏ UNESCO ⵉ ⵜⴰⵢⵙⵉ ⵜⴰⵎⴰⴹⵍⴰⵏⵜ",
            "ⴰⴼⴰⵢⵍⵓ ⵏ UNESCO ⵉ ⵜⴰⵢⵙⵉ ⵜⴰⴷⵍⵙⴰⵏⵜ",
            "ⵜⴰⴱⵔⴰⵜ ⵏ ONU ⵉ ⵜⵓⵜⵍⴰⵢⵉⵏ",
            "ⵜⵉⵏⴰⵡⵜ ⵜⴰⵙⵉⵍⴰⵏⵜ ⵉ ⵜⵖⵎⵙⴰ ⴷ ⵉⵙⴰⵍⴰⵢⵏ",
        ),
        "dossier_langs": ("ⵜⴰⵎⴰⵣⵉⵖⵜ", "ⵜⴰⴼⵔⴰⵏⵙⵉⵙⵜ", "ⵜⴰⵄⵕⴰⴱⵜ", "ⵜⴰⵏⴳⵍⵉⵣⵜ"),
        "durations": ("60 ⵏ ⵜⵙⵉⵏⵜ", "5 ⵏ ⵜⵎⵉⴽⵉⵏ"),
        "top_btn": "⬆️ ⴰⴼⵍⵍⴰ",
    },
    "es": {
        "name": "Español",
        "tts": "es",
        "dir": "ltr",
        "cal_prefix": "Calendario amazigh",
        "months": {
            1: "Yennayer", 2: "Furar", 3: "Meɣres", 4: "Ibrir",
            5: "Mayyu", 6: "Yunyu", 7: "Yulyuz", 8: "Ɣuct",
            9: "Cutanbir", 10: "Ktuber", 11: "Nuwanbir", 12: "Dujanbir",
        },
        "menu_lbl": "Menú principal",
        "lang_lbl": "Idioma",
        "quick_jump_lbl": "Acceso rápido",
        "spotlight_badge": "Expediente destacado",
        "clear_spot": "Mostrar todo",
        "refresh_lbl": "Actualizar informe diario",
        "hero": "Portal Mundial de la Identidad Amazigh, los Mauros y el Gran Rif",
        "sub": "Sistema autónomo que documenta el Rif, Amejjaou y los Mauros desde el este de Orán vía sur de Fez y Meknes hasta el Atlántico mediante prospección satelital",
        "support_btn": "Apoyar el archivo",
        "nl_ph": "Tu correo para el boletín",
        "nl_btn": "Suscribirse",
        "s1_t": "175.000 años",
        "s1_d": "Ifri n'Ammar (Afsou)",
        "s2_t": "15.000 años",
        "s2_d": "Tafoughalt (ADN antiguo)",
        "s3_t": "7.600 años",
        "s3_d": "Ifri Oudadane y Amejjaou",
        "s4_t": "Sitios documentados",
        "s4_d": "Mapa y archivo",
        "nav": (
            "Mapa satelital y archivo fotográfico",
            "Defensor académico (audio y texto)",
            "Radar contra la desinformación",
            "Generador de expedientes UNESCO y ONU",
            "Director de documentales",
            "Escudo de la memoria",
            "Citas académicas",
            "Cuestionario del patrimonio",
            "Cronología civilizacional",
            "Observatorio diario y traductor",
            "Gestión y publicación autónoma",
            "Prospección satelital continua del Rif",
        ),
        "chat_ph": "Pregunta sobre el Rif, Amejjaou, los Mauros, Orán, Fez, Meknes, Atlántico...",
        "search_ph": "Buscar (Amejjaou, Volubilis, Orán, Meknes, Fez, Lixus, Nekor)...",
        "cat_filter": "Clasificar sitios por naturaleza:",
        "cat_all": "Todas las categorías",
        "cats": {
            "fortress": "Fortalezas y plazas defensivas",
            "capital": "Ciudades, capitales mauras y emiratos",
            "cave": "Cuevas y yacimientos prehistóricos",
            "zenata": "Túmultos megalíticos y espacios zenatas",
        },
        "map_layer": "Tipo de mapa:",
        "map_sat": "Imágenes satelitales de alta resolución",
        "map_str": "Mapa topográfico y de rutas",
        "sources_lbl": "Fuentes",
        "tarifit_lbl": "Tarifit",
        "loc_prec_lbl": "Precisión de ubicación",
        "unverified_coords_lbl": "No confirmada / ausente",
        "prec_map": {
            "exact": "Coordenadas puntuales verificadas",
            "local_area": "Zona local documentada",
            "regional_zone": "Perímetro regional estimado",
        },
        "myth_lbl": "Afirmación o mito",
        "fact_lbl": "Hecho científico comprobado",
        "audit_label": "Pega la afirmación o texto a auditar y verificar:",
        "audit_btn": "Auditar y refutar distorsiones",
        "quiz_gen_btn": "Generar nueva pregunta",
        "quiz_verify_btn": "Verificar respuesta",
        "quiz_opt_lbl": "Elige una respuesta",
        "tr_btn": "Traducir",
        "tr_ph": "Escribe el texto a traducir...",
        "tif_lbl": "Tifinagh",
        "lat_lbl": "Latín",
        "adm_topic_lbl": "Tema de expansión del conocimiento",
        "adm_count_lbl": "Cantidad",
        "adm_mins_lbl": "Intervalo en minutos",
        "adm_auto_lbl": "Publicación automática inmediata",
        "adm_cycle_lbl": "Activar ciclo automático durante la sesión",
        "adm_run_lbl": "Generar y actualizar conocimiento",
        "upd_tag_prefix": "Actualización propuesta para tema publicado",
        "new_tag": "Tema nuevo",
        "no_logs": "No hay registro de publicación disponible aún.",
        "no_new_items": "No se han generado elementos nuevos aún.",
        "added_prefix": "Añadido",
        "approve_btn": "Aprobar y publicar",
        "discard_btn": "Descartar",
        "invalid_email": "Correo electrónico no válido.",
        "exists_email": "Ya estás suscrito al boletín.",
        "sub_ok": "Tu suscripción se ha registrado correctamente.",
        "api_missing": "Servicio no disponible temporalmente por falta de clave API.",
        "req_error": "No se puede procesar la solicitud ahora. Inténtalo más tarde.",
        "loading_lbl": "Procesando...",
        "prev_page": "◀ Anterior",
        "next_page": "Siguiente ▶",
        "site_of": "Sitio {cur} de {tot}",
        "only_new_lbl": "Solo novedades recientes",
        "compare_title": "Comparación rápida entre dos sitios",
        "cite_site_btn": "Generar cita para el sitio seleccionado",
        "export_lbl": "Exportar resultados",
        "download_lbl": "Descargar documento",
        "share_toggle_btn": "Compartir",
        "audio_btn": "Escuchar audio",
        "dossier_types": (
            "Propuesta de candidatura a Patrimonio Mundial de la UNESCO",
            "Expediente de Patrimonio Cultural Inmaterial de la UNESCO",
            "Nota de política cultural y lingüística para la ONU",
            "Argumentario académico para revistas y museos internacionales",
        ),
        "dossier_langs": ("Español", "Francés", "Árabe", "Inglés"),
        "durations": ("60 segundos", "5 minutos"),
        "top_btn": "⬆️ Arriba",
    },
    "nl": {
        "name": "Nederlands",
        "tts": "nl",
        "dir": "ltr",
        "cal_prefix": "Amazigh-kalender",
        "months": {
            1: "Yennayer", 2: "Furar", 3: "Meɣres", 4: "Ibrir",
            5: "Mayyu", 6: "Yunyu", 7: "Yulyuz", 8: "Ɣuct",
            9: "Cutanbir", 10: "Ktuber", 11: "Nuwanbir", 12: "Dujanbir",
        },
        "menu_lbl": "Hoofdmenu",
        "lang_lbl": "Taal",
        "quick_jump_lbl": "Snelle navigatie",
        "spotlight_badge": "Uitgelicht dossier",
        "clear_spot": "Alles tonen",
        "refresh_lbl": "Dagelijks overzicht vernieuwen",
        "hero": "Wereldwijd Portaal voor Amazigh-identiteit, de Mauren en de Grote Rif",
        "sub": "Zelflerend systeem dat de Rif, Amejjaou en de Mauren documenteert van ten oosten van Oran via ten zuiden van Fez en Meknes tot de Atlantische Oceaan via satellietonderzoek",
        "support_btn": "Steun het archief",
        "nl_ph": "Je e-mailadres voor de nieuwsbrief",
        "nl_btn": "Inschrijven",
        "s1_t": "175.000 jaar",
        "s1_d": "Ifri n'Ammar (Afsou)",
        "s2_t": "15.000 jaar",
        "s2_d": "Tafoughalt (Oud DNA)",
        "s3_t": "7.600 jaar",
        "s3_d": "Ifri Oudadane en Amejjaou",
        "s4_t": "Gedocumenteerde locaties",
        "s4_d": "Kaart en archief",
        "nav": (
            "Satellietkaart en fotoarchief",
            "Academische verdediger (audio en tekst)",
            "Radar tegen desinformatie",
            "UNESCO- en VN-dossiersgenerator",
            "Documentaireregisseur",
            "Schild van het geheugen",
            "Academische citaties",
            "Interactieve erfgoedquiz",
            "Beschavingstijdlijn",
            "Dagelijks observatorium en vertaler",
            "Autonoom beheer en publicatie",
            "Continue satellietverkenning van de Rif",
        ),
        "chat_ph": "Vraag over de Rif, Amejjaou, de Mauren, Oran, Fez, Meknes, Atlantische Oceaan...",
        "search_ph": "Zoeken (Amejjaou, Volubilis, Oran, Meknes, Fez, Lixus, Nekor)...",
        "cat_filter": "Classificeer locaties op aard:",
        "cat_all": "Alle categorieën",
        "cats": {
            "fortress": "Vestingen en verdedigingswerken",
            "capital": "Maurische steden, hoofdsteden en emiraten",
            "cave": "Grotten en prehistorische vindplaatsen",
            "zenata": "Megalithische grafheuvels en Zenata-gebieden",
        },
        "map_layer": "Kaartlaag:",
        "map_sat": "Satellietbeelden met hoge resolutie",
        "map_str": "Topografische en wegenkaart",
        "sources_lbl": "Bronnen",
        "tarifit_lbl": "Tarifit",
        "loc_prec_lbl": "Locatienauwkeurigheid",
        "unverified_coords_lbl": "Niet bevestigd / ontbreekt",
        "prec_map": {
            "exact": "Geverifieerde puntcoördinaten",
            "local_area": "Gedocumenteerde lokale zone",
            "regional_zone": "Geschat regionaal gebied",
        },
        "myth_lbl": "Bewering of mythe",
        "fact_lbl": "Vastgesteld wetenschappelijk feit",
        "audit_label": "Plak de bewering of tekst om te controleren en analyseren:",
        "audit_btn": "Controleren en verdraaiingen weerleggen",
        "quiz_gen_btn": "Nieuwe vraag genereren",
        "quiz_verify_btn": "Antwoord controleren",
        "quiz_opt_lbl": "Kies een antwoord",
        "tr_btn": "Vertalen",
        "tr_ph": "Voer de te vertalen tekst in...",
        "tif_lbl": "Tifinagh",
        "lat_lbl": "Latijn",
        "adm_topic_lbl": "Onderwerp voor kennisuitbreiding",
        "adm_count_lbl": "Aantal",
        "adm_mins_lbl": "Interval in minuten",
        "adm_auto_lbl": "Direct automatisch publiceren",
        "adm_cycle_lbl": "Automatische cyclus activeren tijdens sessie",
        "adm_run_lbl": "Kennis genereren en bijwerken",
        "upd_tag_prefix": "Voorgestelde update voor gepubliceerd onderwerp",
        "new_tag": "Nieuw onderwerp",
        "no_logs": "Nog geen publicatielogboek beschikbaar.",
        "no_new_items": "Nog geen nieuwe items gegenereerd.",
        "added_prefix": "Toegevoegd",
        "approve_btn": "Goedkeuren en publiceren",
        "discard_btn": "Verwijderen",
        "invalid_email": "Ongeldig e-mailadres.",
        "exists_email": "Je bent al ingeschreven voor de nieuwsbrief.",
        "sub_ok": "Je inschrijving is succesvol vastgelegd.",
        "api_missing": "Dienst tijdelijk niet beschikbaar door ontbrekende API-sleutel.",
        "req_error": "Kan het verzoek nu niet verwerken. Probeer het later opnieuw.",
        "loading_lbl": "Bezig met verwerken...",
        "prev_page": "◀ Vorige",
        "next_page": "Volgende ▶",
        "site_of": "Locatie {cur} van {tot}",
        "only_new_lbl": "Alleen recente toevoegingen",
        "compare_title": "Snelle vergelijking tussen twee locaties",
        "cite_site_btn": "Citaat genereren voor geselecteerde locatie",
        "export_lbl": "Resultaten exporteren",
        "download_lbl": "Document downloaden",
        "share_toggle_btn": "Delen",
        "audio_btn": "Audio beluisteren",
        "dossier_types": (
            "UNESCO Werelderfgoed-nominatiedossier",
            "UNESCO Immaterieel Cultureel Erfgoed-dossier",
            "VN-beleidsnota over cultuur en taal",
            "Academisch weerleggingsdossier voor tijdschriften en musea",
        ),
        "dossier_langs": ("Nederlands", "Frans", "Arabisch", "Engels"),
        "durations": ("60 seconden", "5 minuten"),
        "top_btn": "⬆️ Omhoog",
    },
    "de": {
        "name": "Deutsch",
        "tts": "de",
        "dir": "ltr",
        "cal_prefix": "Amazigh-Kalender",
        "months": {
            1: "Yennayer", 2: "Furar", 3: "Meɣres", 4: "Ibrir",
            5: "Mayyu", 6: "Yunyu", 7: "Yulyuz", 8: "Ɣuct",
            9: "Cutanbir", 10: "Ktuber", 11: "Nuwanbir", 12: "Dujanbir",
        },
        "menu_lbl": "Hauptmenü",
        "lang_lbl": "Sprache",
        "quick_jump_lbl": "Schnellzugriff",
        "spotlight_badge": "Ausgewähltes Dossier",
        "clear_spot": "Alles anzeigen",
        "refresh_lbl": "Tagesbericht aktualisieren",
        "hero": "Weltweites Portal für Amazigh-Identität, die Mauren und den Großen Rif",
        "sub": "Autonomes System zur Dokumentation des Rif, von Amejjaou und der Mauren von östlich von Oran über südlich von Fès und Meknès bis zum Atlantik durch Satellitenerkundung",
        "support_btn": "Archiv unterstützen",
        "nl_ph": "Deine E-Mail für den Newsletter",
        "nl_btn": "Abonnieren",
        "s1_t": "175.000 Jahre",
        "s1_d": "Ifri n'Ammar (Afsou)",
        "s2_t": "15.000 Jahre",
        "s2_d": "Tafoughalt (Alte DNA)",
        "s3_t": "7.600 Jahre",
        "s3_d": "Ifri Oudadane und Amejjaou",
        "s4_t": "Dokumentierte Stätten",
        "s4_d": "Karte und Archiv",
        "nav": (
            "Satellitenkarte und Fotoarchiv",
            "Akademischer Verteidiger (Audio und Text)",
            "Radar gegen Desinformation",
            "UNESCO- und UN-Dossier-Generator",
            "Dokumentarfilm-Regisseur",
            "Schild der Erinnerung",
            "Akademische Zitate",
            "Interaktives Kulturerbe-Quiz",
            "Zivilisationschronik",
            "Tägliches Observatorium und Übersetzer",
            "Autonome Verwaltung und Veröffentlichung",
            "Kontinuierliche Satellitenerkundung des Rif",
        ),
        "chat_ph": "Frage zu Rif, Amejjaou, den Mauren, Oran, Fès, Meknès, Atlantik...",
        "search_ph": "Suchen (Amejjaou, Volubilis, Oran, Meknès, Fès, Lixus, Nekor)...",
        "cat_filter": "Stätten nach Art klassifizieren:",
        "cat_all": "Alle Kategorien",
        "cats": {
            "fortress": "Festungen und Verteidigungsanlagen",
            "capital": "Maurische Städte, Hauptstädte und Emirate",
            "cave": "Höhlen und prähistorische Stätten",
            "zenata": "Megalithische Grabhügel und Zenata-Räume",
        },
        "map_layer": "Kartentyp:",
        "map_sat": "Hochauflösende Satellitenbilder",
        "map_str": "Topografische und Straßenkarte",
        "sources_lbl": "Quellen",
        "tarifit_lbl": "Tarifit",
        "loc_prec_lbl": "Ortungsgenauigkeit",
        "unverified_coords_lbl": "Nicht bestätigt / fehlt",
        "prec_map": {
            "exact": "Geprüfte Punktkoordinaten",
            "local_area": "Dokumentiertes Lokalgebiet",
            "regional_zone": "Geschätzter Regionalraum",
        },
        "myth_lbl": "Behauptung oder Mythos",
        "fact_lbl": "Gesicherte wissenschaftliche Tatsache",
        "audit_label": "Behauptung oder Text zur Prüfung einfügen:",
        "audit_btn": "Prüfen und Verzerrungen widerlegen",
        "quiz_gen_btn": "Neue Frage generieren",
        "quiz_verify_btn": "Antwort prüfen",
        "quiz_opt_lbl": "Antwort wählen",
        "tr_btn": "Übersetzen",
        "tr_ph": "Text zum Übersetzen eingeben...",
        "tif_lbl": "Tifinagh",
        "lat_lbl": "Latein",
        "adm_topic_lbl": "Thema zur Wissenserweiterung",
        "adm_count_lbl": "Anzahl",
        "adm_mins_lbl": "Intervall in Minuten",
        "adm_auto_lbl": "Sofortige automatische Veröffentlichung",
        "adm_cycle_lbl": "Automatischen Zyklus während der Sitzung aktivieren",
        "adm_run_lbl": "Wissen generieren und aktualisieren",
        "upd_tag_prefix": "Vorgeschlagene Aktualisierung für veröffentlichtes Thema",
        "new_tag": "Neues Thema",
        "no_logs": "Noch kein Veröffentlichungsprotokoll vorhanden.",
        "no_new_items": "Noch keine neuen Einträge generiert.",
        "added_prefix": "Hinzugefügt",
        "approve_btn": "Genehmigen und veröffentlichen",
        "discard_btn": "Verwerfen",
        "invalid_email": "Ungültige E-Mail-Adresse.",
        "exists_email": "Du bist bereits für den Newsletter angemeldet.",
        "sub_ok": "Deine Anmeldung wurde erfolgreich gespeichert.",
        "api_missing": "Dienst vorübergehend nicht verfügbar (fehlender API-Schlüssel).",
        "req_error": "Anfrage kann derzeit nicht bearbeitet werden. Bitte später erneut versuchen.",
        "loading_lbl": "Wird verarbeitet...",
        "prev_page": "◀ Zurück",
        "next_page": "Weiter ▶",
        "site_of": "Stätte {cur} von {tot}",
        "only_new_lbl": "Nur neue Einträge",
        "compare_title": "Schnellvergleich zwischen zwei Stätten",
        "cite_site_btn": "Zitat für ausgewählte Stätte erstellen",
        "export_lbl": "Ergebnisse exportieren",
        "download_lbl": "Dokument herunterladen",
        "share_toggle_btn": "Teilen",
        "audio_btn": "Audio anhören",
        "dossier_types": (
            "UNESCO-Welterbe-Nominierungsvorschlag",
            "UNESCO-Dossier zum immateriellen Kulturerbe",
            "UN-Grundsatzpapier zu Kultur und Sprache",
            "Wissenschaftliche Erwiderung für Fachzeitschriften und Museen",
        ),
        "dossier_langs": ("Deutsch", "Französisch", "Arabisch", "Englisch"),
        "durations": ("60 Sekunden", "5 Minuten"),
        "top_btn": "⬆️ Nach oben",
    },
}

AR_CANONICAL_REPLACEMENTS = (
    (r"أمجهياو|أمجياو|أمجاو|امجهياو|امجياو|امجاو", "أمجاو"),
    (r"تينجيس", "طنجة"),
    (r"وليلي", "وليلي"),
    (r"ليكسوس", "ليكسوس"),
    (r"روسادير", "روسادير"),
    (r"تافوغالت", "تافوغالت"),
    (r"إفري\s*ن\s*عمار|افري\s*ن\s*عمار", "إفري ن عمار"),
    (r"إفري\s*أودادان|افري\s*اودادان|إفري\s*اودادان", "إفري أودادان"),
    (r"مكناسة", "مكناس"),
)

FR_FOREIGN_REPLACEMENTS = (
    (r"\bGoogle Maps\b", "Carte géographique"),
    (r"\bSatellite Scenes\b", "Scènes satellitaires"),
    (r"\bSpatial Proximity\b", "Proximité spatiale"),
    (r"\bElevation & Slope\b", "Altitude et pente"),
    (r"\bCoordinates\b", "Coordonnées"),
    (r"\bCandidate\b", "Candidat"),
    (r"\bDEM Unavailable\b", "Modèle d'élévation indisponible"),
    (r"\bOpen-Elevation DEM\b", "Modèle d'élévation Open-Elevation"),
    (r"\bOpen-Meteo DEM\b", "Modèle d'élévation Open-Meteo"),
    (r"\bEarth Search STAC\b", "Catalogue satellitaire STAC"),
    (r"\bSentinel-1 SAR\b", "Radar Sentinel-1"),
    (r"\bINSAP\b", "INSAP"),
)

EN_FOREIGN_REPLACEMENTS = (
    (r"\bCarte géographique\b", "Map Link"),
    (r"\bScènes satellitaires\b", "Satellite Scenes"),
    (r"\bProximité spatiale\b", "Spatial Proximity"),
    (r"\bAltitude et pente\b", "Elevation & Slope"),
    (r"\bCoordonnées\b", "Coordinates"),
    (r"\bCandidat\b", "Candidate"),
)

_EN_MARKERS = {
    "the", "and", "of", "in", "to", "for", "with", "from", "by", "on", "at",
    "was", "were", "is", "are", "ancient", "caves", "coast", "mountains",
    "ruins", "fortress", "heartland", "kingdoms", "continuity", "sources",
    "historical", "royal", "capital", "corridor", "estuary", "tumuli",
}

_FR_MARKERS = {
    "le", "la", "les", "des", "du", "de", "et", "en", "dans", "pour", "avec",
    "sur", "au", "aux", "est", "sont", "était", "étaient", "ancienne", "ancien",
    "grotte", "forteresse", "capitale", "royaume", "maures", "rif", "littoral",
}


def _clean_truncate(text_val, max_len):
    s = str(text_val or "")
    if max_len <= 0 or len(s) <= max_len:
        return s
    cut = s[:max_len]
    last_space = cut.rfind(" ")
    if last_space >= int(max_len * 0.7):
        cut = cut[:last_space]
    return cut.rstrip(" ,;:-—")


def _looks_like_untranslated_english(text_val):
    s = str(text_val or "").strip()
    if len(s) < 8:
        return False
    if any(0x2D30 <= ord(ch) <= 0x2D7F for ch in s) or re.search(r"[\u0600-\u06FF]", s):
        return False
    words = re.findall(r"[A-Za-z']+", s.lower())
    if not words:
        return False
    hits = sum(1 for w in words if w in _EN_MARKERS)
    if len(words) < 3:
        return hits >= 1
    return (hits / max(1, len(words))) >= 0.22


def _looks_like_french_in_non_fr(text_val):
    s = str(text_val or "").strip()
    if len(s) < 10:
        return False
    if any(0x2D30 <= ord(ch) <= 0x2D7F for ch in s) or re.search(r"[\u0600-\u06FF]", s):
        return False
    words = re.findall(r"[A-Za-zÀ-ÿ']+", s.lower())
    if not words:
        return False
    hits = sum(1 for w in words if w in _FR_MARKERS)
    return (hits / max(1, len(words))) >= 0.24


def _needs_target_language(text_val, target_lang_code):
    s = str(text_val or "").strip()
    if not s:
        return False
    if target_lang_code == "ar":
        return not bool(re.search(r"[\u0600-\u06FF]", s))
    if target_lang_code == "zgh":
        return not any(0x2D30 <= ord(ch) <= 0x2D7F for ch in s)
    if target_lang_code == "fr":
        return _looks_like_untranslated_english(s)
    if target_lang_code == "en":
        return _looks_like_french_in_non_fr(s)
    if target_lang_code in ("es", "nl", "de"):
        return _looks_like_untranslated_english(s) or _looks_like_french_in_non_fr(s)
    return False


def stable_key_id(parts):
    payload = "|".join(str(p) for p in parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def hard_clean_text(text_val, active_lang_code=None):
    if not isinstance(text_val, str) or not text_val:
        return ""
    s = text_val.strip()
    if s.startswith("[") and s.endswith("]"):
        cleaned_list_items = [
            item.strip(" '\"")
            for item in re.split(r"'\s*,\s*'|\"\s*,\s*\"", s[1:-1])
            if item.strip(" '\"")
        ]
        if cleaned_list_items:
            sep = "؛ " if active_lang_code == "ar" else " ; "
            s = sep.join(cleaned_list_items)
    s = re.sub(r"<\s*(strong|b)\s*>", "**", s, flags=re.IGNORECASE)
    s = re.sub(r"<\s*/\s*(strong|b)\s*>", "**", s, flags=re.IGNORECASE)
    s = re.sub(r"<\s*(em|i)\s*>", "*", s, flags=re.IGNORECASE)
    s = re.sub(r"<\s*/\s*(em|i)\s*>", "*", s, flags=re.IGNORECASE)
    s = re.sub(r"<\s*br\s*/?\s*>", "\n", s, flags=re.IGNORECASE)
    s = re.sub(r"</?[a-zA-Z0-9_-]+[^>]*>", "", s)
    s = html.unescape(s)
    if re.search(r"[\u0600-\u06FF]", s):
        s = re.sub(r"\s*,\s*", "، ", s)
        s = re.sub(r"،\s*،+", "، ", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s


def canonicalize_toponyms(text_val):
    if not isinstance(text_val, str) or not text_val:
        return ""
    s = re.sub(r"(?<!\w)Amj(?:eh|egh|aw|ou|او)?(?!\w)", "Amejjaou", text_val, flags=re.IGNORECASE)
    s = s.replace("Amjاو", "Amejjaou")
    for pat, rep in AR_CANONICAL_REPLACEMENTS:
        s = re.sub(pat, rep, s)
    return s


def purify_for_active_lang(text_val, active_lang_code):
    if not isinstance(text_val, str) or not text_val:
        return ""
    s = canonicalize_toponyms(text_val)
    if active_lang_code == "ar":
        s = re.sub(r"\(\s*Sources[^)]*\)", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\bDossier\b", "ملف", s, flags=re.IGNORECASE)
        s = re.sub(r"\bDEM\b", "الارتفاعات الرقمية", s)
        s = re.sub(r"\bSAR\b", "الرادار", s)
        s = re.sub(r"\s{2,}", " ", s)
    elif active_lang_code == "fr":
        for pat, rep in FR_FOREIGN_REPLACEMENTS:
            s = re.sub(pat, rep, s)
        kept_clauses = []
        for clause in re.split(r"(?<=[!?;:])\s+|\s+—\s+", s):
            c_strip = clause.strip()
            if c_strip and not _looks_like_untranslated_english(c_strip):
                kept_clauses.append(c_strip)
        if kept_clauses:
            s = " ".join(kept_clauses)
        elif _looks_like_untranslated_english(s):
            return ""
        s = re.sub(r"\s{2,}", " ", s)
    elif active_lang_code == "en":
        for pat, rep in EN_FOREIGN_REPLACEMENTS:
            s = re.sub(pat, rep, s)
        kept_clauses = []
        for clause in re.split(r"(?<=[!?;:])\s+|\s+—\s+", s):
            c_strip = clause.strip()
            if c_strip and not _looks_like_french_in_non_fr(c_strip):
                kept_clauses.append(c_strip)
        if kept_clauses:
            s = " ".join(kept_clauses)
        elif _looks_like_french_in_non_fr(s):
            return ""
        s = re.sub(r"\s{2,}", " ", s)
    elif active_lang_code == "zgh":
        s = transliterate_latin_runs_to_tifinagh(s)
    return s.strip()


def normalize_markdown_blocks(text_val):
    if not isinstance(text_val, str) or not text_val:
        return ""
    s = text_val
    s = re.sub(r"\s*---+\s*", "\n\n---\n\n", s)
    s = re.sub(r"(?<!^)(?<!\n)\s*(#{1,4}\s+)", r"\n\n\1", s)
    s = re.sub(r"([.:؛!؟»])\s+([-*•]\s+|\d{1,2}\.\s+)", r"\1\n\2", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def decode_and_clean_text(val, max_len=32000, active_lang_code=None):
    if not isinstance(val, str) or not val:
        return ""
    s = hard_clean_text(val, active_lang_code=active_lang_code)
    s = canonicalize_toponyms(s.strip())
    if active_lang_code:
        s = purify_for_active_lang(s, active_lang_code)
    s = normalize_markdown_blocks(s)
    return _clean_truncate(s, max_len)


def scrub_nested_strings(obj, active_lang_code=None):
    if isinstance(obj, str):
        return decode_and_clean_text(obj, 32000, active_lang_code=active_lang_code)
    if isinstance(obj, list):
        return [scrub_nested_strings(x, active_lang_code=active_lang_code) for x in obj]
    if isinstance(obj, dict):
        return {k: scrub_nested_strings(v, active_lang_code=active_lang_code) for k, v in obj.items()}
    return obj


def _detect_text_lang_bucket(text_str):
    s = str(text_str or "").strip()
    if not s:
        return "neutral"
    if any(0x2D30 <= ord(ch) <= 0x2D7F for ch in s):
        return "zgh"
    ar_chars = len(re.findall(r"[\u0600-\u06FF]", s))
    lat_chars = len(re.findall(r"[A-Za-zÀ-ÿ]", s))
    if ar_chars > lat_chars and ar_chars >= 4:
        return "ar"
    if lat_chars > ar_chars and lat_chars >= 4:
        return "latin"
    return "neutral"


def filter_entries_for_lang(entries, target_lang_code):
    if not isinstance(entries, list):
        return []
    out = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        item_lang = str(item.get("lang") or "").strip().lower()
        if item_lang:
            if item_lang == target_lang_code:
                out.append(item)
            continue

        combined_txt = f"{item.get('title', '')} {item.get('fact', '')}"
        bucket = _detect_text_lang_bucket(combined_txt)

        if target_lang_code == "ar":
            if bucket == "ar":
                out.append(item)
        elif target_lang_code == "zgh":
            if bucket in ("zgh", "latin"):
                out.append(item)
        elif target_lang_code == "en":
            if bucket in ("latin", "neutral") and not _looks_like_french_in_non_fr(combined_txt):
                out.append(item)
        elif target_lang_code == "fr":
            if bucket in ("latin", "neutral") and not _looks_like_untranslated_english(combined_txt):
                out.append(item)
        elif target_lang_code in ("es", "nl", "de"):
            if bucket in ("latin", "neutral") and not _looks_like_untranslated_english(combined_txt) and not _looks_like_french_in_non_fr(combined_txt):
                out.append(item)
    return out


def purge_session_artifacts(current_lang_code="fr"):
    for state_key in (
        "last_dossier_title",
        "last_dossier_body",
        "last_dossier_type",
        "last_audit_txt",
        "last_doc_script",
        "last_doc_title",
        "last_publish_pack",
    ):
        if state_key in st.session_state and isinstance(st.session_state[state_key], str):
            st.session_state[state_key] = decode_and_clean_text(
                st.session_state[state_key], 32000, active_lang_code=current_lang_code
            )
    if "messages" in st.session_state and isinstance(st.session_state["messages"], list):
        cleaned_msgs = []
        for m in st.session_state["messages"]:
            if isinstance(m, dict):
                m_copy = dict(m)
                if isinstance(m_copy.get("content"), str):
                    m_copy["content"] = decode_and_clean_text(
                        m_copy["content"], 12000, active_lang_code=current_lang_code
                    )
                cleaned_msgs.append(m_copy)
        st.session_state["messages"] = cleaned_msgs


def load_json_list(path, secret_fn=None):
    data = None
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_load_list):
        try:
            data = _ae_load_list(path, secret_fn)
        except Exception:
            data = None
    if data is None and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = []
    if not isinstance(data, list):
        return []
    return [scrub_nested_strings(x) for x in data if isinstance(x, dict)]


def save_json_list(path, data, msg="", secret_fn=None):
    cleaned_data = [scrub_nested_strings(x) for x in data] if isinstance(data, list) else []
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_save_list):
        try:
            return _ae_save_list(path, cleaned_data, msg, secret_fn)
        except Exception:
            pass
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        return len(cleaned_data), "local_only"
    except Exception:
        return 0, "local_only"


def normalize_entry(d):
    if not isinstance(d, dict):
        return {}
    base = dict(d)
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_normalize):
        try:
            res = _ae_normalize(d)
            if isinstance(res, dict):
                base = res
        except Exception:
            pass
    return scrub_nested_strings(base)


def check_persistence_status(secret_fn=None):
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_check_persist):
        try:
            return _ae_check_persist(secret_fn)
        except Exception as e:
            return False, str(e)
    return False, "Sauvegarde locale activée"


def commit_archive_entries(items, secret_fn=None):
    clean_items = [scrub_nested_strings(x) for x in items] if isinstance(items, list) else []
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_commit_archive):
        try:
            return _ae_commit_archive(clean_items, secret_fn)
        except Exception:
            pass
    existing = load_json_list(ARCHIVE_FILE, secret_fn)
    existing.extend(clean_items)
    return save_json_list(ARCHIVE_FILE, existing, "Commit archive", secret_fn)


def append_publish_log(title, channel, pack, secret_fn=None):
    c_title = decode_and_clean_text(title, 300)
    c_pack = decode_and_clean_text(pack, 32000)
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_append_log):
        try:
            return _ae_append_log(c_title, channel, c_pack, secret_fn)
        except Exception:
            pass
    logs = load_json_list(PUBLISH_LOG_FILE, secret_fn)
    logs.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "title": c_title,
        "channel": channel,
        "pack": c_pack,
    })
    return save_json_list(PUBLISH_LOG_FILE, logs, "Append log", secret_fn)


def clean_tarifit_value(val):
    if not isinstance(val, str) or not val:
        return ""
    cleaned = re.sub(r"\s*[—–-]\s*Ville d'Amejjaou\s*$", "", val.strip(), flags=re.IGNORECASE)
    return decode_and_clean_text(cleaned, 800, active_lang_code="zgh")


def is_valid_tifinagh(val):
    if not isinstance(val, str):
        return False
    s = val.strip()
    if not s:
        return False
    return any(0x2D30 <= ord(ch) <= 0x2D7F for ch in s)


def sanitize_coords(lat_val, lon_val):
    try:
        if lat_val is None or lon_val is None or lat_val == "" or lon_val == "":
            return None, None
        lat_f = float(lat_val)
        lon_f = float(lon_val)
        if math.isfinite(lat_f) and math.isfinite(lon_f):
            if -90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0:
                if abs(lat_f) > 1e-6 or abs(lon_f) > 1e-6:
                    return lat_f, lon_f
    except (TypeError, ValueError):
        pass
    return None, None


def extract_verified_coords(item):
    if not isinstance(item, dict):
        return None, None
    return sanitize_coords(item.get("lat"), item.get("lon"))


def ensure_display_title(title_val, site_dict=None, active_lang_code="fr", fallback_idx=1):
    d = site_dict if isinstance(site_dict, dict) else {}
    for cand in (
        title_val,
        d.get("title"),
        d.get("name"),
        d.get("titre"),
    ):
        txt = decode_and_clean_text(str(cand or ""), 240, active_lang_code=active_lang_code).strip()
        if txt and not _needs_target_language(txt, active_lang_code):
            return txt

    fact_clean = decode_and_clean_text(str(d.get("fact") or ""), 280, active_lang_code=active_lang_code).strip()
    if fact_clean:
        first_part = re.split(r"[.;،\n]", fact_clean)[0].strip()
        if first_part:
            return _clean_truncate(first_part, 95)

    tif = str(d.get("tifinagh") or "").strip()
    if is_valid_tifinagh(tif):
        return tif[:110]

    lat_v, lon_v = extract_verified_coords(d)
    if lat_v is not None and lon_v is not None:
        if active_lang_code == "ar":
            return f"موقع مرصود ({lat_v:.4f}، {lon_v:.4f})"
        if active_lang_code == "en":
            return f"Documented Site ({lat_v:.4f}, {lon_v:.4f})"
        if active_lang_code == "es":
            return f"Sitio documentado ({lat_v:.4f}, {lon_v:.4f})"
        if active_lang_code == "nl":
            return f"Gedocumenteerde locatie ({lat_v:.4f}, {lon_v:.4f})"
        if active_lang_code == "de":
            return f"Dokumentierte Stätte ({lat_v:.4f}, {lon_v:.4f})"
        return f"Site documenté ({lat_v:.4f}, {lon_v:.4f})"

    if active_lang_code == "ar":
        return f"موقع رقم {fallback_idx}"
    if active_lang_code == "en":
        return f"Site #{fallback_idx}"
    if active_lang_code == "es":
        return f"Sitio n.º {fallback_idx}"
    if active_lang_code == "nl":
        return f"Locatie nr. {fallback_idx}"
    if active_lang_code == "de":
        return f"Stätte Nr. {fallback_idx}"
    return f"Site n° {fallback_idx}"


def normalize_precision(val):
    v = str(val or "").strip().lower()
    if v in ("exact", "local_area", "regional_zone"):
        return v
    return "local_area"


def key_signature(api_key_val):
    if not api_key_val:
        return "no_key"
    return hashlib.sha256(api_key_val.encode("utf-8")).hexdigest()[:10]


def get_secret(key_name):
    try:
        if key_name in st.secrets:
            val = st.secrets[key_name]
            if isinstance(val, str) and val.strip():
                return val.strip()
    except Exception:
        pass
    return os.environ.get(key_name, "").strip()


def _discover_gemini_models(client, sig):
    now_ts = time.time()
    if (
        _MODEL_DISCOVERY_CACHE["sig"] == sig
        and (now_ts - float(_MODEL_DISCOVERY_CACHE["ts"])) < 1800
        and _MODEL_DISCOVERY_CACHE["models"]
    ):
        return list(_MODEL_DISCOVERY_CACHE["models"])

    discovered = []
    try:
        for m in client.models.list():
            m_name = str(getattr(m, "name", "") or "").strip()
            if not m_name:
                continue
            short_name = m_name.split("/")[-1]
            if not short_name.startswith("gemini-"):
                continue
            if any(skip_k in short_name for skip_k in ("embedding", "imagen", "veo", "lyria", "aqa", "tts")):
                continue
            methods = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None)
            if methods and not any("generate" in str(act).lower() for act in methods):
                continue
            if short_name not in discovered:
                discovered.append(short_name)
    except Exception:
        discovered = []

    ordered = list(GEMINI_MODELS)
    for cand in discovered:
        if cand not in ordered:
            ordered.append(cand)

    _MODEL_DISCOVERY_CACHE["ts"] = now_ts
    _MODEL_DISCOVERY_CACHE["sig"] = sig
    _MODEL_DISCOVERY_CACHE["models"] = list(ordered)
    return ordered


def ask_gemini(prompt_text, _api_key, return_error=False):
    if not _api_key:
        return (None, "GEMINI_API_KEY missing") if return_error else None
    safe_prompt = decode_and_clean_text(prompt_text, 28000)
    try:
        client = genai.Client(api_key=_api_key)
    except Exception as conn_err:
        err_msg = f"Client init error: {conn_err}"
        return (None, err_msg) if return_error else None

    sig = key_signature(_api_key)
    candidate_models = _discover_gemini_models(client, sig)
    last_err = ""

    for mdl in candidate_models:
        for attempt in range(2):
            try:
                res = client.models.generate_content(
                    model=mdl,
                    contents=safe_prompt,
                    config={"temperature": 0.25},
                )
                if res and res.text and res.text.strip():
                    cleaned_out = decode_and_clean_text(res.text.strip(), 32000)
                    if mdl != candidate_models[0]:
                        _MODEL_DISCOVERY_CACHE["models"] = [mdl] + [x for x in candidate_models if x != mdl]
                        _MODEL_DISCOVERY_CACHE["sig"] = sig
                        _MODEL_DISCOVERY_CACHE["ts"] = time.time()
                    return (cleaned_out, None) if return_error else cleaned_out
                last_err = f"{mdl}: empty response"
                break
            except Exception as m_err:
                err_s = str(m_err)
                last_err = f"{mdl}: {err_s}"
                if "404" in err_s or "NOT_FOUND" in err_s or "no longer available" in err_s.lower():
                    break
                if ("429" in err_s or "RESOURCE_EXHAUSTED" in err_s or "503" in err_s or "UNAVAILABLE" in err_s) and attempt == 0:
                    time.sleep(0.8)
                    continue
                break

    return (None, last_err or "Unknown Gemini API error") if return_error else None


def parse_json_loose(raw_text):
    if not raw_text:
        return None
    txt = str(raw_text).strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", txt, flags=re.DOTALL | re.IGNORECASE)
    if fenced:
        txt = fenced.group(1).strip()
    try:
        parsed = json.loads(txt)
        if isinstance(parsed, dict):
            return scrub_nested_strings(parsed)
    except Exception:
        pass
    match = re.search(r"\{[\s\S]*\}", txt)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return scrub_nested_strings(parsed)
        except Exception:
            pass
    return None


@st.cache_data(ttl=86400, show_spinner=False)
def resolve_site_coordinates_ai(site_title, site_fact, site_sources, _api_key, _key_sig="no_key", _ver=LANG_PIPELINE_VERSION):
    if not _api_key or not site_title:
        return None, None, "regional_zone"
    prompt = (
        "Estimate the verified geographic coordinates for this North African / Rifian / Mauri / Amazigh heritage site or zone.\n"
        f"Title: {decode_and_clean_text(site_title, 200)}\n"
        f"Context: {decode_and_clean_text(site_fact, 600)}\n"
        f"Sources: {decode_and_clean_text(site_sources, 250)}\n"
        "Return ONLY valid JSON: {\"lat\": float or null, \"lon\": float or null, \"precision\": \"exact|local_area|regional_zone\"}."
    )
    parsed = parse_json_loose(ask_gemini(prompt, _api_key))
    if parsed:
        lat_f, lon_f = sanitize_coords(parsed.get("lat"), parsed.get("lon"))
        prec_s = normalize_precision(parsed.get("precision"))
        return lat_f, lon_f, prec_s
    return None, None, "regional_zone"


def spread_overlapping_markers(items, min_sep=0.0045):
    placed = []
    out = []
    for item in items:
        lat_v, lon_v = sanitize_coords(item.get("lat"), item.get("lon"))
        copy_item = dict(item)
        if lat_v is None or lon_v is None:
            copy_item["raw_lat"] = None
            copy_item["raw_lon"] = None
            copy_item["lat"] = None
            copy_item["lon"] = None
            out.append(copy_item)
            continue

        d_lat, d_lon = lat_v, lon_v
        ring = 0
        while any(((d_lat - p_lat) ** 2 + (d_lon - p_lon) ** 2) < (min_sep ** 2) for p_lat, p_lon in placed) and ring < 16:
            ring += 1
            angle = ring * 2.3999632
            radius = min_sep * (0.75 + 0.35 * ring)
            d_lat = lat_v + radius * math.sin(angle)
            d_lon = lon_v + radius * math.cos(angle)
        placed.append((d_lat, d_lon))
        copy_item["raw_lat"] = lat_v
        copy_item["raw_lon"] = lon_v
        copy_item["lat"] = round(d_lat, 6)
        copy_item["lon"] = round(d_lon, 6)
        out.append(copy_item)
    return out


BASE_KB = (
    {"category": "fortress", "title": "Amejjaou Historical Fortress", "tifinagh": "ⵜⴰⵖⵔⵎⵜ ⵏ ⴰⵎⵊⵊⴰⵡ", "img_query": "Ait Said coast Nador", "fact": "Strategic coastal Rifian stronghold in Amejjaou (Ait Said) overlooking the Alboran Sea, defending maritime trade and Rifian sovereignty across the Nekor and Kert basins.", "tarifit": "ⵜⴰⵖⵔⵎⵜ ⵏ ⴰⵎⴻⵊⵊⴰⵓ ⴷⵉ ⵜⵎⴰⵣⵖⴰ ⵏ ⴰⵔⵔⵉⴼ", "sources": "Al-Bakri (1068); Rifian Archaeological Heritage", "lat": 35.0650, "lon": -3.4950, "loc_precision": "local_area", "date_added": "2026-01-01"},
    {"category": "cave", "title": "Ifri Oudadane Cave (Amejjaou)", "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ", "img_query": "Ifri Oudadane", "fact": "Oldest domesticated lentils in North Africa (7,600 BP) on the Amejjaou coast (Ait Said).", "tarifit": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏⴻ ⴷⵉ ⴰⵎⴻⵊⵊⴰⵓ", "sources": "Linstädter et al. (2012)", "lat": 35.0680, "lon": -3.4910, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "capital", "title": "Volubilis (Walili) — Royal Capital of the Mauri", "tifinagh": "ⵡⴰⵍⵉⵍⵉ", "img_query": "Volubilis ruins", "fact": "Founded by indigenous Mauri (Amazigh) in the 3rd century BCE; royal capital of Kings Juba II and Ptolemy with Libyco-Berber inscriptions.", "tarifit": "ⵡⴰⵍⵉⵍⵉ ⵜⴰⵎⴰⵏⴻⵖⵜ ⵏ ⵉⵎⵓⵔⵉⵢⴻⵏ", "sources": "INSAP / Jodin (1987)", "lat": 34.0726, "lon": -5.5542, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Meknes & Fez Corridor (Meknassa Zenata)", "tifinagh": "ⵎⴽⵏⴰⵙⴰ ⵣⵏⴰⵜⴰ", "img_query": "Bab Mansour Meknes", "fact": "Named after the Zenata Amazigh confederation of Meknassa, historically linked to the Rifian-Zenati continuum across Taza, Fez, Meknes, and southwards.", "tarifit": "ⴰⴱⵔⵉⴷ ⵏ ⵎⴻⴽⵏⴰⵙⴰ ⴷ ⵜⴰⵣⴰ", "sources": "Ibn Khaldun", "lat": 33.8935, "lon": -5.5473, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Southern Fez & Sais Foothills (Rif-Atlas Transition)", "tifinagh": "ⴰⵏⵥⵓⵍ ⵏ ⴼⴰⵙ ⴷ ⵙⴰⵢⵙ", "img_query": "Fez Morocco", "fact": "Historical and geographic southern arc linking the Rifian-Zenati zone through Fez towards its southern foothills.", "tarifit": "ⴰⵏⵥⵓⵍ ⵏ ⴼⴰⵙ", "sources": "Ibn Khaldun; Al-Bakri", "lat": 33.8800, "lon": -4.9800, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Southern Meknes & Zerhoun Rim", "tifinagh": "ⴰⵏⵥⵓⵍ ⵏ ⵎⴽⵏⴰⵙ", "img_query": "Meknes Morocco", "fact": "Southern extension around Meknes and Zerhoun connecting the northern plains with southern heights.", "tarifit": "ⴰⵏⵥⵓⵍ ⵏ ⵎⴽⵏⴰⵙ", "sources": "INSAP; Ibn Khaldun", "lat": 33.7600, "lon": -5.5200, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
    {"category": "capital", "title": "Heartland of the Mauri (Central Rif & Mauretania Tingitana)", "tifinagh": "ⴰⵔⵔⵉⴼ ⴰⵏⴰⵎⵎⴰⵙ", "img_query": "Central Rif mountains", "fact": "The central Rif is the ancestral cradle of the Mauri, the indigenous Amazigh people of Mauretania Tingitana.", "tarifit": "ⴰⵔⵔⵉⴼ ⴰⵏⴰⵎⵎⴰⵙ ⴷ ⵉⵎⵓⵔⵉⵢⴻⵏ", "sources": "Strabo; Gabriel Camps", "lat": 35.0167, "lon": -3.8667, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
    {"category": "cave", "title": "Ifri n'Ammar Cave (Afsou)", "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ", "img_query": "Ifri n Ammar", "fact": "175,000 years of continuous human occupation and 82,000 BP shell beads in Afsou.", "tarifit": "ⵉⴼⵔⵉ ⵏ ⵄⴻⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ", "sources": "INSAP / DAI", "lat": 34.8667, "lon": -3.6500, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Oued Kert Estuary & Mauri Tumuli", "tifinagh": "ⵉⵖⵣⵔ ⵏ ⴽⵔⵜ", "img_query": "Oued Kert", "fact": "Indigenous Mauri megalithic tumuli along Oued Kert.", "tarifit": "ⵉⵖⵣⴻⵔ ⵏ ⴽⴻⵔⵜ ⴷ ⵉⵙⴻⵎⴹⴰⵍ ⵏ ⵉⵎⵓⵔⵉⵢⴻⵏ", "sources": "Youssef Bokbot", "lat": 35.1667, "lon": -3.5500, "loc_precision": "local_area", "date_added": "2026-01-01"},
    {"category": "cave", "title": "Tafoughalt / Taforalt Cave", "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ", "img_query": "Taforalt cave", "fact": "15,000-year-old ancient DNA confirming direct indigenous continuity.", "tarifit": "ⵉⴼⵔⵉ ⵏ ⵜⴰⴼⵓⵖⴰⵍⵜ", "sources": "Science (2018)", "lat": 34.8167, "lon": -2.4167, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "fortress", "title": "Rusaddir & Tazuda Fortress (Gourougou)", "tifinagh": "ⵜⴰⵣⵓⴷⴰ ⴳⵓⵔⵓⴳⵓ", "img_query": "Melilla la Vieja", "fact": "Independent Mauri urban centers and mountain fortress minting native coinage.", "tarifit": "ⵜⴰⵣⵓⴷⴰ ⴷⵉ ⴳⵓⵔⵓⴳⵓ", "sources": "INSAP Reports", "lat": 35.2923, "lon": -2.9381, "loc_precision": "local_area", "date_added": "2026-01-01"},
    {"category": "capital", "title": "Ajdir & Emirate of Nekor (Al Hoceima)", "tifinagh": "ⴰⵊⴷⵉⵔ ⵏⴽⵓⵔ", "img_query": "Al Hoceima", "fact": "Emirate of Nekor (710 CE) and Ajdir, capital of the Confederal Republic of the Rif (1921).", "tarifit": "ⴰⵊⴷⵉⴷ ⴷ ⵜⴳⴻⵍⴷⴰ ⵏ ⵏⴽⵓⵔ", "sources": "Al-Bakri (1068)", "lat": 35.1972, "lon": -3.8614, "loc_precision": "local_area", "date_added": "2026-01-01"},
    {"category": "capital", "title": "Lixus (Larache) — Ancient Mauri Port", "tifinagh": "ⵍⵉⴽⵙⵓⵙ", "img_query": "Lixus ruins", "fact": "Major Mauri royal city and Atlantic port of King Juba II with monumental Amazigh temples.", "tarifit": "ⵍⵉⴽⵙⵓⵙ ⵜⴰⵖⵔⴻⵎⵜ ⵜⴰⵎⵓⵔⵉⵜ", "sources": "INSAP / Tarradell", "lat": 35.1997, "lon": -6.1106, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "capital", "title": "Atlantic Rif Coast & Cap Spartel", "tifinagh": "ⴰⴼⵜⴰⵙ ⴰⵏⴰⵟⵍⴰⵏⵜⵉ", "img_query": "Cap Spartel Tangier", "fact": "Atlantic maritime boundary linking the Strait of Gibraltar with the western and Atlantic Rif coast.", "tarifit": "ⴰⴼⵜⴰⵙ ⵏ ⴰⵔⵔⵉⴼ", "sources": "Strabo; INSAP", "lat": 35.7880, "lon": -5.9230, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Ghomara & Western Rif Mountains", "tifinagh": "ⵉⵖⵎⴰⵔⵏ", "img_query": "Chefchaouen mountains", "fact": "Ancient Amazigh confederation spanning the western Rif mountains.", "tarifit": "ⵉⵖⵎⴰⵔⴻⵏ ⴷⵉ ⴰⵔⵔⵉⴼ ⵓⵜⵔⵉⵎ", "sources": "Ibn Khaldun", "lat": 35.1688, "lon": -5.2636, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
    {"category": "capital", "title": "Tingis (Tangier) & Achakar Caves", "tifinagh": "ⵜⵉⵏⵊⵉⵙ", "img_query": "Cap Spartel Tangier", "fact": "Capital of Mauretania Tingitana and western gateway of the Rifian-Mauri sphere.", "tarifit": "ⵜⵉⵏⵊⵉⵙ ⴷ ⵉⴼⵔⴰⵏ ⵏ ⴰⵛⴰⵇⵇⴰⵔ", "sources": "INSAP / Jodin (1958)", "lat": 35.7747, "lon": -5.9781, "loc_precision": "exact", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Beni Snous, Trara & East of Oran", "tifinagh": "ⴰⵢⵜ ⵙⵏⵓⵙ", "img_query": "Trara mountains", "fact": "Eastern continuum of the Greater Rifian-Zenati sphere extending from Trara and Beni Snous past Oran eastwards.", "tarifit": "ⴰⵢⵜ ⵙⵏⵓⵙ ⴷ ⵜⵔⴰⵔⴰ", "sources": "Edmond Destaing (1907); Ibn Khaldun", "lat": 35.6900, "lon": -0.6300, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
    {"category": "zenata", "title": "Eastern Oran Coastal & Dahra Arc", "tifinagh": "ⴰⴳⵎⵎⵓⴹ ⵏ ⵡⴰⵀⵔⴰⵏ", "img_query": "Oran coast", "fact": "Eastern coastal and highland arc extending east of Oran along the northern Maghrebi continuum.", "tarifit": "ⴰⴳⵎⵎⵓⴹ ⵏ ⵡⴰⵀⵔⴰⵏ", "sources": "Ibn Khaldun", "lat": 35.7500, "lon": 0.1500, "loc_precision": "regional_zone", "date_added": "2026-01-01"},
)

AR_SITE_TRANSLATIONS = {
    "Amejjaou Historical Fortress": {
        "title": "قلعة أمجاو التاريخية",
        "fact": "حصن ريفي ساحلي استراتيجي في أمجاو (آيت سعيد) يطل على بحر البوران، ويدافع عن الملاحة والسيادة الريفية عبر حوضي نكور وكرت.",
        "sources": "البكري (1068)؛ التراث الأثري الريفي",
    },
    "Ifri Oudadane Cave (Amejjaou)": {
        "title": "مغارة إفري أودادان — أمجاو",
        "fact": "أقدم حبوب العدس المدجّنة في شمال إفريقيا (7,600 سنة قبل الحاضر) على ساحل أمجاو (آيت سعيد).",
        "sources": "لينشتادتر وآخرون (2012)",
    },
    "Volubilis (Walili) — Royal Capital of the Mauri": {
        "title": "وليلي — العاصمة الملكية للمور",
        "fact": "أسسها المور الأمازيغ الأصليون في القرن الثالث قبل الميلاد؛ وكانت عاصمة ملكية للملكين يوبا الثاني وبطليموس وتحمل نقوشاً ليبية-بربرية.",
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ جودان (1987)",
    },
    "Meknes & Fez Corridor (Meknassa Zenata)": {
        "title": "مجال فاس ومكناس وما وراءهما جنوباً (مكناسة الزناتية)",
        "fact": "يحمل اسم حلف مكناسة الزناتي الأمازيغي، ويرتبط تاريخياً بالامتداد الريفي-الزناتي عبر تازة وفاس ومكناس وما وراءهما جنوباً.",
        "sources": "ابن خلدون",
    },
    "Heartland of the Mauri (Central Rif & Mauretania Tingitana)": {
        "title": "مهد المور (الريف الأوسط وموريطنية الطنجية)",
        "fact": "يُعد الريف الأوسط المهد الأصلي للمور، السكان الأمازيغ الأصليين لموريطنية الطنجية.",
        "sources": "سترابون؛ غابرييل كامبس",
    },
    "Ifri n'Ammar Cave (Afsou)": {
        "title": "مغارة إفري ن عمار (أفسو)",
        "fact": "175,000 سنة من الاستقرار البشري المتواصل وحليّ أصداف تعود إلى 82,000 سنة في أفسو.",
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ المعهد الألماني للآثار",
    },
    "Oued Kert Estuary & Mauri Tumuli": {
        "title": "مصب واد كرت ومدافن المور الميغاليتية",
        "fact": "مدافن ميغاليتية أصلية للمور على امتداد واد كرت.",
        "sources": "يوسف بوكبوط",
    },
    "Tafoughalt / Taforalt Cave": {
        "title": "مغارة تافوغالت (مغارة الحمام)",
        "fact": "حمض نووي قديم يعود إلى 15,000 سنة يؤكد الاستمرارية الجينية الأصلية المباشرة.",
        "sources": "فان دي لوسدريشت وآخرون (2018)",
    },
    "Rusaddir & Tazuda Fortress (Gourougou)": {
        "title": "روسادير وقلعة تازودا (غوروغو)",
        "fact": "حواضر مور مستقلة وحصن جبلي كان يسك عملة محلية.",
        "sources": "تقارير المعهد الوطني لعلوم الآثار والتراث",
    },
    "Ajdir & Emirate of Nekor (Al Hoceima)": {
        "title": "أجدير وإمارة نكور (الحسيمة)",
        "fact": "إمارة نكور (710م) وأجدير عاصمة جمهورية الريف الكونفدرالية (1921م).",
        "sources": "البكري (1068)",
    },
    "Lixus (Larache) — Ancient Mauri Port": {
        "title": "ليكسوس (العرائش) — ميناء المور القديم",
        "fact": "مدينة ملكية مور كبرى وميناء أطلسي للملك يوبا الثاني يضم معابد أمازيغية ضخمة.",
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ تاراديل",
    },
    "Ghomara & Western Rif Mountains": {
        "title": "غمارة وجبال الريف الغربي",
        "fact": "حلف أمازيغي عريق يمتد عبر جبال الريف الغربي.",
        "sources": "ابن خلدون",
    },
    "Tingis (Tangier) & Achakar Caves": {
        "title": "طنجة ومغارات أشقار",
        "fact": "عاصمة موريطنية الطنجية والحد الغربي للمجال الريفي-الموري.",
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ جودان (1958)",
    },
    "Beni Snous, Trara & East of Oran": {
        "title": "بني سنوس وترارة وشرق وهران",
        "fact": "الامتداد الشرقي للمجال الريفي-الزناتي الكبير من ترارة وبني سنوس إلى ما وراء وهران شرقاً.",
        "sources": "إدموند ديستانغ (1907)؛ ابن خلدون",
    },
    "Southern Fez & Sais Foothills (Rif-Atlas Transition)": {
        "title": "جنوب فاس وسفوح سايس (معبر الريف والأطلس)",
        "fact": "مجال تواصل تاريخي وجغرافي يربط الحوض الريفي-الزناتي بالمرتفعات الجنوبية لفاس.",
        "sources": "ابن خلدون؛ البكري",
    },
    "Southern Meknes & Zerhoun Rim": {
        "title": "جنوب مكناس ومرتفعات زرهون وما وراءها",
        "fact": "امتداد جنوبي لمجال مكناس ووليلي يربط السهول الخصبة بالمرتفعات الجنوبية.",
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ ابن خلدون",
    },
    "Eastern Oran Coastal & Dahra Arc": {
        "title": "ساحل شرق وهران ومرتفعات الظهرة",
        "fact": "استمرارية ساحلية وجبلية شرقية تمتد من وهران نحو الظهرة والمدن الساحلية المتاخمة.",
        "sources": "ابن خلدون؛ المصادر التاريخية المغاربية",
    },
    "Atlantic Rif Coast & Cap Spartel": {
        "title": "ساحل الريف الأطلسي ورأس سبارطيل",
        "fact": "النقطة الأطلسية الشمالية الرابطة بين مضيق جبل طارق وساحل العرائش وليكسوس.",
        "sources": "سترابون؛ المعهد الوطني لعلوم الآثار والتراث",
    },
}

FR_SITE_TRANSLATIONS = {
    "Amejjaou Historical Fortress": {
        "title": "Forteresse historique d'Amejjaou",
        "fact": "Place forte côtière rifaine stratégique à Amejjaou (Aït Saïd) surplombant la mer d'Alboran et protégeant la navigation et la souveraineté rifaine entre le Nekor et le Kert.",
        "sources": "Al-Bakri (1068) ; patrimoine archéologique rifain",
    },
    "Ifri Oudadane Cave (Amejjaou)": {
        "title": "Grotte d'Ifri Oudadane — Amejjaou",
        "fact": "Plus anciennes lentilles domestiquées d'Afrique du Nord (7 600 ans avant le présent) sur le littoral d'Amejjaou (Aït Saïd).",
        "sources": "Linstädter et al. (2012)",
    },
    "Volubilis (Walili) — Royal Capital of the Mauri": {
        "title": "Volubilis (Walili) — Capitale royale des Maures",
        "fact": "Fondée par les Maures amazighs autochtones au IIIe siècle av. J.-C. ; capitale royale des rois Juba II et Ptolémée avec inscriptions libyco-berbères.",
        "sources": "INSAP ; Jodin (1987)",
    },
    "Meknes & Fez Corridor (Meknassa Zenata)": {
        "title": "Espace de Fès et Meknès vers le sud (Meknassa Zénètes)",
        "fact": "Lié à la confédération amazighe zénète des Meknassa, dans le continuum rifain-zénète passant par Taza, Fès, Meknès et au-delà vers le sud.",
        "sources": "Ibn Khaldoun",
    },
    "Southern Fez & Sais Foothills (Rif-Atlas Transition)": {
        "title": "Sud de Fès et piémonts du Saïs",
        "fact": "Arc historique et géographique méridional reliant l'espace rifain-zénète par Fès vers les reliefs situés au sud de la ville.",
        "sources": "Ibn Khaldoun ; Al-Bakri",
    },
    "Southern Meknes & Zerhoun Rim": {
        "title": "Sud de Meknès et rebord du Zerhoun",
        "fact": "Extension méridionale autour de Meknès et du Zerhoun reliant les plaines septentrionales aux hauteurs du sud.",
        "sources": "INSAP ; Ibn Khaldoun",
    },
    "Heartland of the Mauri (Central Rif & Mauretania Tingitana)": {
        "title": "Berceau des Maures (Rif central et Maurétanie tingitane)",
        "fact": "Le Rif central constitue le berceau ancestral des Maures, populations amazighes autochtones de la Maurétanie tingitane.",
        "sources": "Strabon ; Gabriel Camps",
    },
    "Ifri n'Ammar Cave (Afsou)": {
        "title": "Grotte d'Ifri n'Ammar (Afsou)",
        "fact": "175 000 ans d'occupation humaine continue et parures de coquillages datées d'environ 82 000 ans à Afsou.",
        "sources": "INSAP ; Institut archéologique allemand",
    },
    "Oued Kert Estuary & Mauri Tumuli": {
        "title": "Embouchure de l'Oued Kert et tumulus maures",
        "fact": "Tumulus mégalithiques maures autochtones le long de l'Oued Kert.",
        "sources": "Youssef Bokbot",
    },
    "Tafoughalt / Taforalt Cave": {
        "title": "Grotte de Tafoughalt (Taforalt)",
        "fact": "ADN ancien vieux de 15 000 ans confirmant une continuité génétique autochtone directe.",
        "sources": "Revue Science (2018)",
    },
    "Rusaddir & Tazuda Fortress (Gourougou)": {
        "title": "Rusaddir et forteresse de Tazuda (Gourougou)",
        "fact": "Cités maures indépendantes et place forte de montagne ayant frappé monnaie locale.",
        "sources": "Rapports de l'INSAP",
    },
    "Ajdir & Emirate of Nekor (Al Hoceima)": {
        "title": "Ajdir et Émirat de Nekor (Al Hoceïma)",
        "fact": "Émirat de Nekor (710) et Ajdir, capitale de la République confédérale du Rif (1921).",
        "sources": "Al-Bakri (1068)",
    },
    "Lixus (Larache) — Ancient Mauri Port": {
        "title": "Lixus (Larache) — Ancien port maure",
        "fact": "Grande cité royale maure et port atlantique du roi Juba II doté de temples amazighs monumentaux.",
        "sources": "INSAP ; Tarradell",
    },
    "Atlantic Rif Coast & Cap Spartel": {
        "title": "Littoral atlantique du Rif et cap Spartel",
        "fact": "Extrémité atlantique septentrionale reliant le détroit de Gibraltar au littoral rifain et atlantique.",
        "sources": "Strabon ; INSAP",
    },
    "Ghomara & Western Rif Mountains": {
        "title": "Ghomara et montagnes du Rif occidental",
        "fact": "Confédération amazighe historique s'étendant sur les montagnes du Rif occidental.",
        "sources": "Ibn Khaldoun",
    },
    "Tingis (Tangier) & Achakar Caves": {
        "title": "Tanger et grottes d'Achakar",
        "fact": "Capitale de la Maurétanie tingitane et façade occidentale de l'espace rifain-maure.",
        "sources": "INSAP ; Jodin (1958)",
    },
    "Beni Snous, Trara & East of Oran": {
        "title": "Beni Snous, Trara et est d'Oran",
        "fact": "Prolongement oriental du grand espace rifain-zénète depuis les Trara et Beni Snous jusqu'à l'est d'Oran.",
        "sources": "Edmond Destaing (1907) ; Ibn Khaldoun",
    },
    "Eastern Oran Coastal & Dahra Arc": {
        "title": "Littoral à l'est d'Oran et arc de la Dahra",
        "fact": "Continuité côtière et montagneuse orientale s'étendant à l'est d'Oran vers la Dahra.",
        "sources": "Ibn Khaldoun",
    },
}


def load_full_kb(api_key="", key_sig="no_key", target_lang_code="fr"):
    combined = []
    for idx_b, x in enumerate(BASE_KB):
        lat_f, lon_f = sanitize_coords(x.get("lat"), x.get("lon"))
        item = scrub_nested_strings(dict(x), active_lang_code=target_lang_code)
        item["title"] = ensure_display_title(item.get("title"), site_dict=x, active_lang_code=target_lang_code, fallback_idx=idx_b + 1)
        raw_tif = str(item.get("tifinagh", "")).strip()[:240]
        item["tifinagh"] = raw_tif if is_valid_tifinagh(raw_tif) else ""
        item["tarifit"] = clean_tarifit_value(item.get("tarifit", ""))
        item["lat"] = lat_f
        item["lon"] = lon_f
        item["loc_precision"] = normalize_precision(item.get("loc_precision"))
        combined.append(item)

    try:
        dynamic_items = load_json_list(ARCHIVE_FILE, get_secret)
    except Exception:
        dynamic_items = []

    scoped_dynamic = filter_entries_for_lang(dynamic_items, target_lang_code) if isinstance(dynamic_items, list) else []
    if isinstance(scoped_dynamic, list):
        for idx_d, d in enumerate(scoped_dynamic):
            if isinstance(d, dict):
                norm_d = normalize_entry(d)
                title_s = ensure_display_title(
                    norm_d.get("title") or d.get("title"),
                    site_dict=norm_d,
                    active_lang_code=target_lang_code,
                    fallback_idx=len(combined) + idx_d + 1,
                )
                fact_s = decode_and_clean_text(str(norm_d.get("fact", "")), 1200, active_lang_code=target_lang_code)
                src_s = decode_and_clean_text(str(norm_d.get("sources", "")), 350, active_lang_code=target_lang_code)
                has_explicit_coords = (
                    d.get("lat") is not None and d.get("lon") is not None
                ) or (
                    norm_d.get("lat") is not None and norm_d.get("lon") is not None
                )
                if has_explicit_coords:
                    lat_f, lon_f = sanitize_coords(norm_d.get("lat"), norm_d.get("lon"))
                    prec_s = normalize_precision(d.get("loc_precision") or norm_d.get("loc_precision"))
                elif api_key and title_s:
                    lat_f, lon_f, prec_s = resolve_site_coordinates_ai(title_s, fact_s, src_s, api_key, _key_sig=key_sig)
                else:
                    lat_f, lon_f = None, None
                    prec_s = "regional_zone"

                cat_v = str(norm_d.get("category", "zenata")).lower()
                if cat_v not in CATEGORY_ORDER:
                    cat_v = "zenata"
                raw_tif = str(d.get("tifinagh") or norm_d.get("tifinagh") or "").strip()[:240]
                tif_val = raw_tif if is_valid_tifinagh(raw_tif) else ""
                tar_val = clean_tarifit_value(d.get("tarifit") or norm_d.get("tarifit") or "")
                combined.append({
                    "lang": target_lang_code,
                    "category": cat_v,
                    "title": title_s,
                    "tifinagh": tif_val,
                    "img_query": decode_and_clean_text(str(norm_d.get("img_query", "")), 100),
                    "fact": fact_s,
                    "tarifit": tar_val,
                    "sources": src_s,
                    "date_added": str(norm_d.get("date_added", "2026-01-01"))[:30],
                    "lat": lat_f,
                    "lon": lon_f,
                    "loc_precision": prec_s,
                })
    return spread_overlapping_markers(combined)


def generate_new_knowledge(topic, count, ask_fn, api_key, kb):
    items = []
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_gen_knowledge):
        try:
            res = _ae_gen_knowledge(topic, count, ask_fn, api_key, kb)
            if isinstance(res, list):
                items = res
        except Exception:
            items = []
    return [scrub_nested_strings(x) for x in items if isinstance(x, dict)]


def generate_publish_pack(item, lang_name, url, ask_fn, api_key):
    c_item = scrub_nested_strings(item)
    raw_pack = ""
    if AUTONOMOUS_ENGINE_AVAILABLE and callable(_ae_gen_pack):
        try:
            res = _ae_gen_pack(c_item, lang_name, url, ask_fn, api_key)
            if isinstance(res, str):
                raw_pack = res
        except Exception:
            raw_pack = ""
    if not raw_pack:
        raw_pack = f"{c_item.get('title', '')} — {c_item.get('fact', '')}"
    return decode_and_clean_text(raw_pack, 32000)


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_elevation_grid(center_lat, center_lon, span_deg=0.045):
    pts = [
        (center_lat, center_lon),
        (center_lat + span_deg, center_lon),
        (center_lat - span_deg, center_lon),
        (center_lat, center_lon + span_deg),
        (center_lat, center_lon - span_deg),
        (center_lat + span_deg * 0.7, center_lon + span_deg * 0.7),
        (center_lat - span_deg * 0.7, center_lon - span_deg * 0.7),
    ]
    lats_s = ",".join(f"{p[0]:.5f}" for p in pts)
    lons_s = ",".join(f"{p[1]:.5f}" for p in pts)
    try:
        r = requests.get(
            "https://api.open-elevation.com/api/v1/lookup",
            params={"locations": "|".join(f"{p[0]:.5f},{p[1]:.5f}" for p in pts)},
            timeout=6,
        )
        if r.status_code == 200:
            results = r.json().get("results", [])
            elevs = [float(item.get("elevation", 0.0)) for item in results if isinstance(item, dict) and item.get("elevation") is not None]
            if len(elevs) >= 3:
                return elevs, "Open-Elevation DEM"
    except Exception:
        pass

    try:
        r2 = requests.get(
            "https://api.open-meteo.com/v1/elevation",
            params={"latitude": lats_s, "longitude": lons_s},
            timeout=6,
        )
        if r2.status_code == 200:
            elevs2 = r2.json().get("elevation", [])
            if isinstance(elevs2, list) and len(elevs2) >= 3:
                return [float(x) for x in elevs2 if x is not None], "Open-Meteo DEM"
    except Exception:
        pass

    return [], "DEM Unavailable"


@st.cache_data(ttl=3600, show_spinner=False)
def _query_stac_satellite_catalog(lat_v, lon_v, delta=0.04):
    bbox = [round(lon_v - delta, 5), round(lat_v - delta, 5), round(lon_v + delta, 5), round(lat_v + delta, 5)]
    payload = {
        "bbox": bbox,
        "collections": ["sentinel-2-l2a", "sentinel-1-grd", "landsat-c2-l2"],
        "limit": 12,
    }
    summary = {
        "stac_reachable": False,
        "sentinel2_scenes": 0,
        "sentinel1_sar_scenes": 0,
        "landsat_scenes": 0,
        "latest_date": "",
        "mean_cloud_cover": None,
    }
    try:
        resp = requests.post(
            "https://earth-search.aws.element84.com/v1/search",
            json=payload,
            headers={"Content-Type": "application/json", "User-Agent": "RifSatArchaeology/1.0"},
            timeout=7,
        )
        if resp.status_code == 200:
            feats = resp.json().get("features", [])
            summary["stac_reachable"] = True
            clouds = []
            dates = []
            for ft in feats:
                col = str(ft.get("collection", "") or "")
                props = ft.get("properties", {}) if isinstance(ft, dict) else {}
                dt_str = str(props.get("datetime", "") or "")[:10]
                if dt_str:
                    dates.append(dt_str)
                if "sentinel-2" in col:
                    summary["sentinel2_scenes"] += 1
                    cc = props.get("eo:cloud_cover")
                    if isinstance(cc, (int, float)):
                        clouds.append(float(cc))
                elif "sentinel-1" in col:
                    summary["sentinel1_sar_scenes"] += 1
                elif "landsat" in col:
                    summary["landsat_scenes"] += 1
            if dates:
                summary["latest_date"] = max(dates)
            if clouds:
                summary["mean_cloud_cover"] = round(sum(clouds) / len(clouds), 1)
    except Exception:
        pass
    return summary


def _compute_terrain_anomaly_metrics(elevs):
    if not elevs or len(elevs) < 3:
        return {
            "center_elev_m": None,
            "relief_delta_m": None,
            "local_anomaly_m": None,
            "slope_deg": None,
            "anomaly_score": 0.25,
            "partial_dem": True,
        }
    center_e = elevs[0]
    neighbors = elevs[1:]
    mean_n = sum(neighbors) / len(neighbors)
    relief = max(elevs) - min(elevs)
    local_diff = abs(center_e - mean_n)
    approx_dist_m = 4500.0
    slope_rad = math.atan(relief / max(approx_dist_m, 1.0))
    slope_deg = round(math.degrees(slope_rad), 2)

    score = 0.35
    if 8.0 <= local_diff <= 95.0:
        score += 0.25
    if 15.0 <= relief <= 260.0:
        score += 0.20
    if 1.0 <= slope_deg <= 24.0:
        score += 0.20

    return {
        "center_elev_m": round(center_e, 1),
        "relief_delta_m": round(relief, 1),
        "local_anomaly_m": round(local_diff, 1),
        "slope_deg": slope_deg,
        "anomaly_score": round(min(0.99, score), 2),
        "partial_dem": False,
    }


def _classify_candidate_category(metrics, stac_info):
    slope = metrics.get("slope_deg")
    relief = metrics.get("relief_delta_m")
    if isinstance(slope, (int, float)) and slope >= 12.0 and isinstance(relief, (int, float)) and relief >= 90.0:
        return "fortress"
    if isinstance(slope, (int, float)) and slope >= 7.0:
        return "cave"
    if stac_info.get("sentinel1_sar_scenes", 0) > 0:
        return "zenata"
    return "capital"


def _haversine_km(lat1, lon1, lat2, lon2):
    c1_lat, c1_lon = sanitize_coords(lat1, lon1)
    c2_lat, c2_lon = sanitize_coords(lat2, lon2)
    if c1_lat is None or c1_lon is None or c2_lat is None or c2_lon is None:
        return 1e9
    r_earth = 6371.0
    p1 = math.radians(c1_lat)
    p2 = math.radians(c2_lat)
    dp = math.radians(c2_lat - c1_lat)
    dl = math.radians(c2_lon - c1_lon)
    a = (
        math.sin(dp / 2.0) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    )
    return 2.0 * r_earth * math.asin(min(1.0, math.sqrt(a)))


def _find_nearest_kb_site(lat_v, lon_v, kb_list):
    nearest_site = None
    best_dist = 1e9
    for s in kb_list or []:
        if not isinstance(s, dict):
            continue
        s_lat, s_lon = sanitize_coords(s.get("lat"), s.get("lon"))
        if s_lat is None or s_lon is None:
            continue
        d = _haversine_km(lat_v, lon_v, s_lat, s_lon)
        if d < best_dist:
            best_dist = d
            nearest_site = s
    if nearest_site:
        return nearest_site.get("title", ""), round(best_dist, 2)
    return "", None


def _is_duplicate_location(lat_v, lon_v, existing_scans, kb_list, min_km=1.2):
    for rec in existing_scans or []:
        if not isinstance(rec, dict):
            continue
        if _haversine_km(lat_v, lon_v, rec.get("lat"), rec.get("lon")) < min_km:
            return True
    for s in kb_list or []:
        if not isinstance(s, dict):
            continue
        if _haversine_km(lat_v, lon_v, s.get("lat"), s.get("lon")) < min_km:
            return True
    return False


def _synthesize_candidate_with_ai(sector_dict, cand_lat, cand_lon, metrics, stac_info, gemini_key, out_lang_code="fr"):
    sec_label = get_sector_label(sector_dict, out_lang_code)
    na_lbl = "غير متاح" if out_lang_code == "ar" else ("N/D" if out_lang_code == "fr" else "N/A")
    elev_s = f"{metrics['center_elev_m']} m" if metrics.get("center_elev_m") is not None else na_lbl
    rel_s = f"{metrics['relief_delta_m']} m" if metrics.get("relief_delta_m") is not None else na_lbl
    slp_s = f"{metrics['slope_deg']}°" if metrics.get("slope_deg") is not None else na_lbl
    s2_c = stac_info.get("sentinel2_scenes", 0)
    s1_c = stac_info.get("sentinel1_sar_scenes", 0)
    l8_c = stac_info.get("landsat_scenes", 0)
    dt_s = stac_info.get("latest_date") or ("حديث" if out_lang_code == "ar" else ("récente" if out_lang_code == "fr" else "recent"))

    if out_lang_code == "ar":
        base_title = f"مؤشر رصد فضائي وطبوغرافي — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
        partial_suffix = " (بيانات الارتفاعات أو الفهرس الفضائي جزئية حالياً)" if (metrics.get("partial_dem") or not stac_info.get("stac_reachable")) else ""
        default_fact = (
            f"نقطة مرشّحة للتحقق الأركيولوجي في {sec_label}: الارتفاع التقريبي {elev_s}، "
            f"التباين الطبوغرافي المحلي {rel_s}، والميل التقريبي {slp_s}، مع رصد {s2_c} مشهد Sentinel-2 و{s1_c} رادار Sentinel-1 و{l8_c} مشهد Landsat (أحدث تاريخ: {dt_s}){partial_suffix}."
        )
    elif out_lang_code == "fr":
        base_title = f"Indice satellitaire et topographique — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
        partial_suffix = " (données d'altitude ou d'imagerie partielles ou indisponibles)" if (metrics.get("partial_dem") or not stac_info.get("stac_reachable")) else ""
        default_fact = (
            f"Point candidat de prospection dans {sec_label} : altitude estimée {elev_s}, "
            f"dénivelé local {rel_s}, pente {slp_s}, avec {s2_c} scènes Sentinel-2, {s1_c} acquisitions radar Sentinel-1 et {l8_c} scènes Landsat (date récente : {dt_s}){partial_suffix}."
        )
    elif out_lang_code == "es":
        base_title = f"Candidato satelital y topográfico — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
        partial_suffix = " (datos de elevación o satélite parciales)" if (metrics.get("partial_dem") or not stac_info.get("stac_reachable")) else ""
        default_fact = (
            f"Punto candidato de prospección en {sec_label}: elevación estimada {elev_s}, "
            f"relieve local {rel_s}, pendiente {slp_s}, con {s2_c} escenas Sentinel-2, {s1_c} radar Sentinel-1 y {l8_c} escenas Landsat (fecha reciente: {dt_s}){partial_suffix}."
        )
    elif out_lang_code == "nl":
        base_title = f"Satelliet- en topografische kandidaat — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
        partial_suffix = " (gedeeltelijke hoogte- of satellietgegevens)" if (metrics.get("partial_dem") or not stac_info.get("stac_reachable")) else ""
        default_fact = (
            f"Kandidaatlocatie in {sec_label}: geschatte hoogte {elev_s}, "
            f"lokaal reliëf {rel_s}, helling {slp_s}, met {s2_c} Sentinel-2-beelden, {s1_c} Sentinel-1-radarbeelden en {l8_c} Landsat-beelden (recentste datum: {dt_s}){partial_suffix}."
        )
    elif out_lang_code == "de":
        base_title = f"Satelliten- und topografischer Kandidat — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
        partial_suffix = " (teilweise Höhendaten oder Satellitendaten)" if (metrics.get("partial_dem") or not stac_info.get("stac_reachable")) else ""
        default_fact = (
            f"Kandidatenpunkt in {sec_label}: geschätzte Höhe {elev_s}, "
            f"lokales Relief {rel_s}, Neigung {slp_s}, mit {s2_c} Sentinel-2-Aufnahmen, {s1_c} Sentinel-1-Radaraufnahmen und {l8_c} Landsat-Aufnahmen (letztes Datum: {dt_s}){partial_suffix}."
        )
    else:
        base_title = f"Satellite & Topographic Candidate — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
        partial_suffix = " (partial or unavailable elevation/satellite catalog data)" if (metrics.get("partial_dem") or not stac_info.get("stac_reachable")) else ""
        default_fact = (
            f"Candidate zone for archaeological & spatial verification in {sec_label}: elevation ~{elev_s}, "
            f"local relief ~{rel_s}, slope ~{slp_s}, with {s2_c} Sentinel-2, {s1_c} Sentinel-1 radar, and {l8_c} Landsat scenes (latest: {dt_s}){partial_suffix}."
        )

    if not gemini_key:
        return base_title, default_fact

    lang_target_name = UI.get(out_lang_code, UI["fr"])["name"]
    prompt = (
        f"You are an archaeological remote-sensing analyst for Greater Rif (from east of Oran via south of Fez and Meknes to the Atlantic, including Amejjaou, Oued Kert, Nekor, Afsou, Gourougou, Lixus).\n"
        f"Write strictly and exclusively in {lang_target_name} ({out_lang_code}). Never include words or sentences from any other language.\n"
        f"Sector: {sec_label} | Coordinates: {cand_lat:.5f}, {cand_lon:.5f}\n"
        f"Elevation: {elev_s} | Relief: {rel_s} | Slope: {slp_s} | Anomaly score: {metrics.get('anomaly_score')}\n"
        f"Satellite imagery counts: Sentinel-2={s2_c}, Sentinel-1={s1_c}, Landsat={l8_c}, Latest={dt_s}\n"
        "Return ONLY valid JSON: {\"title\": \"...\", \"fact\": \"...\"}. Keep it concise and factual."
    )
    parsed = parse_json_loose(ask_gemini(prompt, gemini_key))
    if parsed and parsed.get("fact"):
        t_out = ensure_display_title(parsed.get("title"), site_dict={"title": base_title, "lat": cand_lat, "lon": cand_lon}, active_lang_code=out_lang_code)
        f_out = decode_and_clean_text(str(parsed.get("fact") or default_fact), 1400, active_lang_code=out_lang_code)
        if not f_out or _needs_target_language(f_out, out_lang_code):
            f_out = default_fact
        return t_out, f"{f_out}{partial_suffix}"
    return base_title, default_fact


def run_rif_satellite_scan(
    sector_index=0,
    candidates_per_scan=2,
    gemini_key="",
    out_lang_code="fr",
    promote_to_pending=False,
    auto_publish_to_map=True,
    kb_list=None,
):
    sec = RIF_SURVEY_SECTORS[sector_index % len(RIF_SURVEY_SECTORS)]
    existing_scans = load_json_list(SAT_SURVEY_FILE, get_secret)
    ref_kb = (
        kb_list
        if isinstance(kb_list, list)
        else load_full_kb(api_key=gemini_key, key_sig=key_signature(gemini_key), target_lang_code=out_lang_code)
    )

    n_cands = max(1, min(4, int(candidates_per_scan)))
    step_seed = len(existing_scans) + int(time.time()) % 97
    created_candidates = []
    attempts = 0
    max_attempts = n_cands * 6

    while len(created_candidates) < n_cands and attempts < max_attempts:
        attempts += 1
        angle = (step_seed * 2.3999632) + (attempts * 1.1319)
        rad = sec["span"] * (0.25 + 0.70 * ((attempts % 5 + 1) / 5.0))
        c_lat, c_lon = sanitize_coords(
            sec["lat"] + rad * math.sin(angle),
            sec["lon"] + rad * math.cos(angle),
        )
        if c_lat is None or c_lon is None:
            continue
        if _is_duplicate_location(c_lat, c_lon, existing_scans + created_candidates, ref_kb, min_km=1.2):
            continue

        elevs, dem_src = _fetch_elevation_grid(c_lat, c_lon, span_deg=0.015)
        metrics = _compute_terrain_anomaly_metrics(elevs)
        stac_info = _query_stac_satellite_catalog(c_lat, c_lon, delta=0.035)
        cat_key = _classify_candidate_category(metrics, stac_info)
        nearest_title, nearest_km = _find_nearest_kb_site(c_lat, c_lon, ref_kb)

        title_s, fact_s = _synthesize_candidate_with_ai(
            sec, c_lat, c_lon, metrics, stac_info, gemini_key, out_lang_code=out_lang_code
        )
        if nearest_title and nearest_km is not None:
            if out_lang_code == "ar":
                proximity_note = f" — يبعد حوالي {nearest_km} كم عن «{nearest_title}»."
            elif out_lang_code == "fr":
                proximity_note = f" — Situé à environ {nearest_km} km de « {nearest_title} »."
            elif out_lang_code == "es":
                proximity_note = f" — Situado a unos {nearest_km} km de «{nearest_title}»."
            elif out_lang_code == "nl":
                proximity_note = f" — Ongeveer {nearest_km} km verwijderd van «{nearest_title}»."
            elif out_lang_code == "de":
                proximity_note = f" — Etwa {nearest_km} km entfernt von «{nearest_title}»."
            else:
                proximity_note = f" — Located ~{nearest_km} km from '{nearest_title}'."
            fact_s = f"{fact_s}{proximity_note}"

        if out_lang_code == "fr":
            src_label = "Modèle d'élévation numérique et catalogue d'imagerie satellitaire (Sentinel-2, Sentinel-1, Landsat)"
        elif out_lang_code == "ar":
            src_label = "نموذج الارتفاعات الرقمية وفهرس الصور الفضائية (Sentinel-2، Sentinel-1، Landsat)"
        elif out_lang_code == "es":
            src_label = "Modelo digital de elevación y catálogo de imágenes satelitales (Sentinel-2, Sentinel-1, Landsat)"
        elif out_lang_code == "nl":
            src_label = "Digitaal hoogtemodel en satellietbeeldcatalogus (Sentinel-2, Sentinel-1, Landsat)"
        elif out_lang_code == "de":
            src_label = "Digitales Höhenmodell und Satellitenbildkatalog (Sentinel-2, Sentinel-1, Landsat)"
        else:
            src_label = "Digital Elevation Model & Satellite Imagery Catalog (Sentinel-2, Sentinel-1, Landsat)"

        cand_id = stable_key_id((sec["id"], round(c_lat, 5), round(c_lon, 5), out_lang_code))
        entry = {
            "id": cand_id,
            "lang": out_lang_code,
            "sector_id": sec["id"],
            "sector_ar": sec["name_ar"],
            "sector_en": sec["name_en"],
            "sector_fr": sec.get("name_fr", sec["name_en"]),
            "category": cat_key,
            "title": ensure_display_title(title_s, site_dict={"title": title_s, "lat": c_lat, "lon": c_lon}, active_lang_code=out_lang_code),
            "fact": fact_s,
            "lat": round(c_lat, 6),
            "lon": round(c_lon, 6),
            "loc_precision": "regional_zone",
            "nearest_site": nearest_title,
            "nearest_km": nearest_km,
            "dem_source": dem_src,
            "elevation_m": metrics.get("center_elev_m"),
            "relief_m": metrics.get("relief_delta_m"),
            "slope_deg": metrics.get("slope_deg"),
            "anomaly_score": metrics.get("anomaly_score"),
            "sentinel2_scenes": stac_info.get("sentinel2_scenes", 0),
            "sentinel1_sar_scenes": stac_info.get("sentinel1_sar_scenes", 0),
            "landsat_scenes": stac_info.get("landsat_scenes", 0),
            "latest_scene_date": stac_info.get("latest_date", ""),
            "sources": src_label,
            "date_added": datetime.now().strftime("%Y-%m-%d"),
            "scanned_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        created_candidates.append(scrub_nested_strings(entry, active_lang_code=out_lang_code))

    if created_candidates:
        existing_scans.extend(created_candidates)
        _, save_mode = save_json_list(SAT_SURVEY_FILE, existing_scans, f"Satellite scan: {sec['id']}", get_secret)

        archive_payload = [
            scrub_nested_strings({
                "id": c_item["id"],
                "lang": out_lang_code,
                "category": c_item["category"],
                "title": c_item["title"],
                "fact": c_item["fact"],
                "sources": c_item["sources"],
                "lat": c_item["lat"],
                "lon": c_item["lon"],
                "loc_precision": "regional_zone",
                "date_added": c_item["date_added"],
            }, active_lang_code=out_lang_code)
            for c_item in created_candidates
        ]

        if auto_publish_to_map:
            commit_archive_entries(archive_payload, get_secret)
        elif promote_to_pending:
            pending_q = load_json_list(PENDING_FILE, get_secret)
            for item in archive_payload:
                item["action"] = "create"
                pending_q.append(item)
            save_json_list(PENDING_FILE, pending_q, "Queue satellite candidates for review", get_secret)
    else:
        save_mode = "no_new_unique_points"

    return created_candidates, save_mode


def get_amazigh_calendar(ui_dict):
    now = datetime.now()
    amazigh_year = now.year + 950 if (now.month > 1 or now.day >= 13) else now.year + 949
    month_name = ui_dict.get("months", {}).get(now.month, "Yennayer")
    prefix = ui_dict.get("cal_prefix", "Calendrier amazigh")
    return f"{prefix}: {amazigh_year} | {month_name}"


def get_query_lang():
    try:
        q_lang = str(st.query_params.get("lang", "")).strip().lower()
        if q_lang in UI:
            return q_lang
    except Exception:
        pass
    return None


def set_query_lang(code):
    try:
        if code in UI:
            st.query_params["lang"] = code
    except Exception:
        pass


def detect_browser_lang():
    try:
        headers = st.context.headers
        accept_lang = headers.get("Accept-Language", "") or headers.get("accept-language", "")
        if accept_lang:
            for item in accept_lang.split(","):
                part1 = next(iter(item.split(";"))).strip()
                code = next(iter(part1.split("-"))).lower()
                if code in UI:
                    return code
    except Exception:
        pass
    return "fr"


if "selected_lang" not in st.session_state:
    initial_lang = get_query_lang() or detect_browser_lang()
    st.session_state.selected_lang = initial_lang
    set_query_lang(initial_lang)

lang_code = st.session_state.selected_lang
purge_session_artifacts(lang_code)
T = UI[lang_code]
is_rtl = lang_code == "ar"
content_dir = "rtl" if is_rtl else "ltr"
text_align_ref = "right" if is_rtl else "left"
border_side_ref = "right" if is_rtl else "left"
flex_align_ref = "flex-start" if is_rtl else "flex-end"

font_host = "fonts.googleapis.com"
font_url = f"https://{font_host}/css2?family=Cairo:wght@400;600;700;900&family=Noto+Sans+Tifinagh&family=Inter:wght@400;600;700&display=swap"

css_lines = (
    '<div id="top-anchor"></div><style>',
    f"@import url('{font_url}');",
    f"html, body, [class*='css'], .main, .main .block-container, [data-testid='stAppViewContainer'] {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; font-family: 'Cairo', 'Noto Sans Tifinagh', 'Inter', sans-serif; scroll-behavior: smooth; overflow-x: hidden !important; }}",
    f".main [data-testid='stMarkdownContainer'], .main [data-testid='stMarkdownContainer'] p, .main [data-testid='stMarkdownContainer'] li, .main [data-testid='stMarkdownContainer'] h1, .main [data-testid='stMarkdownContainer'] h2, .main [data-testid='stMarkdownContainer'] h3, .main [data-testid='stMarkdownContainer'] h4, .main [data-testid='stChatMessage'], .main h1, .main h2, .main h3, .main h4 {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; }}",
    ".stApp, [data-testid='stAppViewContainer'], [data-testid='stHeader'] { background-color: #f8fafc !important; color: #0f172a !important; }",
    ".main .block-container { max-width: 960px !important; width: 100% !important; margin-left: auto !important; margin-right: auto !important; padding-top: 0.45rem !important; padding-bottom: 7.5rem !important; }",
    "p, span, label, h1, h2, h3, h4, li, div { color: #0f172a; }",
    "p { margin-top: 0.14rem !important; margin-bottom: 0.34rem !important; line-height: 1.58 !important; }",
    "h2, h3, h4 { margin-top: 0.45rem !important; margin-bottom: 0.28rem !important; line-height: 1.38 !important; }",
    "hr { margin-top: 0.45rem !important; margin-bottom: 0.45rem !important; border-color: #cbd5e1 !important; }",
    f"input, textarea, select, [data-baseweb='input'], [data-baseweb='textarea'], [data-baseweb='select'], [data-baseweb='select'] > div, [data-baseweb='select'] span {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; background-color: #ffffff !important; color: #0f172a !important; border: 1px solid #94a3b8 !important; border-radius: 8px !important; box-sizing: border-box !important; }}",
    f"[data-baseweb='select'] > div {{ justify-content: {flex_align_ref} !important; }}",
    "input, [data-baseweb='input'], [data-baseweb='select'] > div { min-height: 38px !important; }",
    "[data-baseweb='textarea'], textarea { min-height: 70px !important; }",
    "input::placeholder, textarea::placeholder { color: #64748b !important; opacity: 1 !important; font-size: 0.85rem !important; }",
    "[data-testid='InputInstructions'], [data-testid='stForm'] [data-testid='stCaptionContainer'], [data-testid='stForm'] small { display: none !important; }",
    f"div[data-baseweb='popover'], div[data-baseweb='popover'] > div, ul[role='listbox'], li[role='option'], li[role='option'] * {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; background-color: #ffffff !important; color: #0f172a !important; justify-content: {flex_align_ref} !important; }}",
    "li[role='option']:hover, li[role='option']:hover * { background-color: #e0f2fe !important; color: #0369a1 !important; }",
    "[data-testid='stVerticalBlock']:has(.sticky-nav-marker) { position: sticky !important; top: 2rem !important; z-index: 999 !important; background-color: rgba(248, 250, 252, 0.98) !important; backdrop-filter: blur(6px) !important; padding: 3px 4px !important; border-bottom: 2px solid #d97706 !important; }",
    f".stButton > button, .stDownloadButton > button {{ background-color: #1d4ed8 !important; color: #ffffff !important; border: none !important; border-radius: 8px !important; font-weight: 700 !important; min-height: 38px !important; padding: 5px 10px !important; width: 100% !important; direction: {content_dir} !important; display: flex !important; align-items: center !important; justify-content: center !important; text-align: center !important; line-height: 1.3 !important; }}",
    f".title-trigger-btn .stButton > button {{ background-color: #ffffff !important; color: #0f172a !important; border: 1px solid #94a3b8 !important; border-{border_side_ref}: 4px solid #0284c7 !important; justify-content: {flex_align_ref} !important; text-align: {text_align_ref} !important; padding: 8px 12px !important; min-height: 42px !important; }}",
    f".title-trigger-btn .stButton > button * {{ color: #0f172a !important; text-align: {text_align_ref} !important; }}",
    ".stLinkButton > a { background-color: #ffffff !important; color: #0f172a !important; border: 1px solid #94a3b8 !important; border-radius: 8px !important; font-weight: 700 !important; min-height: 38px !important; padding: 4px 10px !important; width: 100% !important; display: flex !important; align-items: center !important; justify-content: center !important; text-align: center !important; line-height: 1.2 !important; }",
    ".stLinkButton > a * { color: #0f172a !important; }",
    ".stButton > button *, .stDownloadButton > button * { color: #ffffff !important; }",
    ".compact-share-btn .stButton > button { min-height: 34px !important; width: 100% !important; padding: 2px 10px !important; background-color: #0f172a !important; font-size: 0.82rem !important; }",
    f".hero-box {{ direction: {content_dir} !important; text-align: center !important; background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #0f766e 100%); width: 100% !important; padding: 0.85rem 0.9rem; border-radius: 12px; margin-bottom: 0.35rem; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.12); border-bottom: 3px solid #d97706; box-sizing: border-box !important; }}",
    ".hero-title { font-size: 1.32rem; font-weight: 900; margin-bottom: 0.2rem; color: #ffffff !important; line-height: 1.25; }",
    ".hero-sub { font-size: 0.86rem; color: #e2e8f0 !important; max-width: 820px; margin: 0 auto; line-height: 1.35; }",
    f".reading-card {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; width: 100% !important; background: #ffffff; border: 1px solid #cbd5e1; border-{border_side_ref}: 4px solid #0284c7; padding: 0.7rem 0.86rem; border-radius: 9px; margin-bottom: 0.34rem; line-height: 1.58; font-size: 0.94rem; color: #0f172a !important; box-shadow: 0 1px 5px rgba(0,0,0,0.03); box-sizing: border-box !important; }}",
    f".cat-section-header {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 8px; padding: 0.36rem 0.72rem; margin-top: 0.42rem; margin-bottom: 0.26rem; font-weight: 800; color: #1e3a8a !important; display: flex; align-items: center; justify-content: space-between; }}",
    f".cal-bar-box {{ direction: {content_dir} !important; text-align: {text_align_ref} !important; width: 100% !important; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 0 12px; min-height: 38px; display: flex; align-items: center; font-weight: 700; font-size: 0.88rem; box-sizing: border-box !important; }}",
    ".cat-badge { background: #e0f2fe; color: #0369a1 !important; border: 1px solid #38bdf8; padding: 1px 8px; border-radius: 14px; font-weight: bold; display: inline-block; margin-bottom: 4px; font-size: 0.78rem; }",
    ".site-footer-box { position: relative; z-index: 1; clear: both; margin-top: 2rem; padding: 0.9rem; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 10px; }",
    ".back-to-top { position: fixed; top: auto !important; bottom: 105px !important; right: 14px !important; left: auto !important; background: rgba(217, 119, 6, 0.96); color: #ffffff !important; padding: 5px 10px; border-radius: 50px; font-weight: 800; font-size: 0.76rem; text-decoration: none; z-index: 998; box-shadow: 0 3px 8px rgba(0, 0, 0, 0.22); }",
    "@media (max-width: 768px) { .main .block-container { padding-bottom: 8.5rem !important; padding-left: 0.45rem !important; padding-right: 0.45rem !important; } [data-testid='stHorizontalBlock'] { flex-direction: column !important; gap: 0.45rem !important; } [data-testid='column'] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; } .hero-box { padding: 0.72rem 0.65rem; border-radius: 10px; } .hero-title { font-size: 1.12rem; } .hero-sub { font-size: 0.8rem; } .reading-card { padding: 0.62rem 0.74rem; margin-bottom: 0.28rem; font-size: 0.91rem; line-height: 1.54; } .stButton > button, .stDownloadButton > button, .stLinkButton > a { min-height: 36px !important; font-size: 0.8rem !important; } .back-to-top { bottom: 112px !important; right: 10px !important; padding: 4px 8px !important; font-size: 0.72rem !important; } }",
    f'</style><a href="#top-anchor" class="back-to-top">{html.escape(T["top_btn"])}</a>',
)
st.markdown("\n".join(css_lines), unsafe_allow_html=True)

components.html(
    f"""
    <script>
    (function() {{
      const dirVal = "{content_dir}";
      const alignVal = "{text_align_ref}";
      const langVal = "{lang_code}";
      function applyDir() {{
        try {{
          const doc = window.parent && window.parent.document ? window.parent.document : document;
          doc.documentElement.setAttribute("dir", dirVal);
          doc.documentElement.setAttribute("lang", langVal);
          if (doc.body) {{
            doc.body.setAttribute("dir", dirVal);
            doc.body.setAttribute("lang", langVal);
            doc.body.style.direction = dirVal;
            doc.body.style.textAlign = alignVal;
          }}
        }} catch (e) {{}}
      }}
      applyDir();
      setInterval(applyDir, 2000);
    }})();
    </script>
    """,
    height=0,
)

COSMIC_TIMELINE = (
    {"era": "5.33M Years Ago", "title": "Geological Formation of the Rif Arc & Alboran Sea", "detail": "Opening of the Strait of Gibraltar after the Messinian Salinity Crisis, forging the Greater Rif mountain range from east of Oran via south of Fez and Meknes to the Atlantic."},
    {"era": "175,000 BP", "title": "Oldest Continuous Human Settlement at Ifri n'Ammar (Afsou)", "detail": "Documents 175,000 years of uninterrupted indigenous human presence in the Rif."},
    {"era": "82,000 BP", "title": "World's Oldest Symbolic Shell Jewelry", "detail": "Perforated Nassarius shell beads stained with red ochre discovered at Tafoughalt (Taforalt) and Ifri n'Ammar, marking the dawn of human symbolic thought."},
    {"era": "15,000 BP", "title": "Deep Genetic Continuity (Tafoughalt / Taforalt Ancient DNA)", "detail": "Peer-reviewed genomics confirms direct indigenous Amazigh continuity without population replacement."},
    {"era": "7,600 BP", "title": "Earliest Indigenous Agriculture at Ifri Oudadane (Amejjaou)", "detail": "Oldest domesticated lentils in North Africa, proving local agricultural innovation in Amejjaou (Ait Said, Rif)."},
    {"era": "1st Millennium BCE", "title": "Sovereign Mauri Kingdoms (Volubilis, Rusaddir, Tazuda, Tingis, Lixus)", "detail": "Independent indigenous Amazigh-Mauri kingdoms spanning from east of Oran and central Rif through south of Fez and Meknes to the Atlantic."},
    {"era": "710 CE", "title": "Emirate of Nekor, Amejjaou Fortress & Zenata Confederacy", "detail": "First independent medieval state in Morocco in the Rif, defended by coastal strongholds like Amejjaou Fortress alongside Zenata spaces from east of Oran to south of Fez and Meknes and the Atlantic."},
    {"era": "1921 - 1926 CE", "title": "Confederal Republic of the Rif (Ajdir)", "detail": "First modern constitutional anti-colonial republic in North Africa led by Mohamed Ben Abdelkrim El Khattabi."},
    {"era": "2026 & Beyond", "title": "Global Institutional Recognition & Digital Sovereignty", "detail": "Preserving Rifian, Amejjaou, and Mauri heritage under UNDRIP & UNESCO frameworks and advancing Amazigh heritage documentation."},
)

FR_COSMIC_TIMELINE = (
    {"era": "Il y a 5,33 millions d'années", "title": "Formation géologique de l'arc rifain et de la mer d'Alboran", "detail": "Ouverture du détroit de Gibraltar après la crise de salinité messinienne, façonnant le Grand Rif de l'est d'Oran via le sud de Fès et de Meknès jusqu'à l'Atlantique."},
    {"era": "175 000 ans AP", "title": "Plus ancien peuplement humain continu à Ifri n'Ammar (Afsou)", "detail": "Atteste 175 000 ans de présence humaine autochtone ininterrompue dans le Rif."},
    {"era": "82 000 ans AP", "title": "Plus anciennes parures symboliques sur coquillages", "detail": "Coquillages perforés et colorés à l'ocre rouge découverts à Tafoughalt et Ifri n'Ammar, témoignant d'une pensée symbolique ancienne."},
    {"era": "15 000 ans AP", "title": "Continuité génétique profonde (ADN ancien de Tafoughalt)", "detail": "Les études génomiques évaluées par les pairs confirment une continuité génétique amazighe directe sans remplacement de population."},
    {"era": "7 600 ans AP", "title": "Première agriculture autochtone à Ifri Oudadane (Amejjaou)", "detail": "Plus anciennes lentilles domestiquées d'Afrique du Nord, attestant une innovation agricole locale à Amejjaou (Aït Saïd, Rif)."},
    {"era": "Ier millénaire av. J.-C.", "title": "Royaumes maures souverains (Volubilis, Rusaddir, Tazuda, Tanger, Lixus)", "detail": "Royaumes amazighs-maures indépendants s'étendant de l'est d'Oran et du Rif central via le sud de Fès et de Meknès jusqu'à l'Atlantique."},
    {"era": "710 apr. J.-C.", "title": "Émirat de Nekor, forteresse d'Amejjaou et confédération zénète", "detail": "Premier État médiéval indépendant au Maroc issu du Rif, défendu par des places côtières comme Amejjaou et les espaces zénètes de l'est d'Oran au sud de Fès et de Meknès et à l'Atlantique."},
    {"era": "1921 - 1926 apr. J.-C.", "title": "République confédérale du Rif (Ajdir)", "detail": "Première république constitutionnelle anticoloniale moderne en Afrique du Nord dirigée par Mohamed Ben Abdelkrim El Khattabi."},
    {"era": "2026 et au-delà", "title": "Reconnaissance institutionnelle mondiale et souveraineté numérique", "detail": "Préservation des patrimoines du Rif, d'Amejjaou et des Maures dans les cadres de l'UNESCO et des droits des peuples autochtones."},
)

AR_COSMIC_TIMELINE = (
    {"era": "قبل 5.33 مليون سنة", "title": "التشكّل الجيولوجي لقوس الريف وبحر البوران", "detail": "انفتاح مضيق جبل طارق بعد أزمة ملوحة البحر المتوسط، ليشكّل الريف الكبير جسراً طبيعياً يمتد من شرق وهران مروراً بجنوب فاس ومكناس إلى الأطلسي."},
    {"era": "قبل 175,000 سنة", "title": "أقدم استقرار بشري متواصل في مغارة إفري ن عمار (أفسو)", "detail": "يوثّق 175,000 سنة من الوجود البشري الأصيل المتواصل في الريف."},
    {"era": "قبل 82,000 سنة", "title": "أقدم حليّ رمزية في العالم من الأصداف", "detail": "حبات أصداف مثقوبة ومصبوغة بالمغرة الحمراء في تافوغالت وإفري ن عمار، وتُعد من أقدم شواهد الفكر الرمزي البشري."},
    {"era": "قبل 15,000 سنة", "title": "استمرارية جينية عميقة (الحمض النووي في تافوغالت)", "detail": "أبحاث علم الجينوم المحكّمة تؤكد الاستمرارية الجينية المباشرة للأمازيغ في شمال إفريقيا دون إحلال سكاني."},
    {"era": "قبل 7,600 سنة", "title": "أقدم زراعة محلية في مغارة إفري أودادان — أمجاو", "detail": "أقدم بقايا عدس مدجّن في شمال إفريقيا، وتُثبت الابتكار الزراعي المحلي في أمجاو (آيت سعيد بالريف)."},
    {"era": "الألفية الأولى قبل الميلاد", "title": "ممالك المور السيادية (وليلي، روسادير، تازودا، طنجة، ليكسوس)", "detail": "ممالك أمازيغية-مورية مستقلة امتد نفوذها من شرق وهران والريف الأوسط مروراً بجنوب فاس ومكناس إلى المحيط الأطلسي."},
    {"era": "710م", "title": "إمارة نكور، قلعة أمجاو وحلف زناتة", "detail": "أول دولة مستقلة في العصر الوسيط بالمغرب انطلقت من الريف، وحمتها حصون ساحلية كقلعة أمجاو إلى جانب المجالات الزناتية من شرق وهران إلى جنوب فاس ومكناس والأطلسي."},
    {"era": "1921 - 1926م", "title": "جمهورية الريف الكونفدرالية (أجدير)", "detail": "أول تجربة جمهورية دستورية حديثة مناهضة للاستعمار في شمال إفريقيا بقيادة محمد بن عبد الكريم الخطابي."},
    {"era": "2026 وما بعدها", "title": "الاعتراف المؤسسي الدولي والسيادة الرقمية", "detail": "حماية تراث الريف وأمجاو والمور ضمن أطر اليونسكو وإعلان الأمم المتحدة لحقوق الشعوب الأصلية وتطوير التوثيق الرقمي الأمازيغي."},
)

MYTH_BUSTERS = (
    {
        "myth": "Volubilis (Walili) was a Roman city",
        "fact": "Archaeological excavations prove Volubilis (Walili) was founded by the indigenous Mauri (Amazigh) in the 3rd century BCE and served as the royal capital of Mauri Kings Juba II and Ptolemy, with Libyco-Berber inscriptions predating Roman annexation.",
        "sources": "INSAP Excavations; Jodin (1987); Gabriel Camps (1980)",
    },
    {
        "myth": "The Mauri (Moors) came from outside the Rif and North Africa",
        "fact": "Classical historians (Strabo, Sallust, Pliny) and ancient DNA from Tafoughalt (Taforalt) and Ifri Oudadane (Amejjaou) confirm that the Mauri (Imuriyen) are the direct indigenous Amazigh inhabitants of the Rif and northern Morocco.",
        "sources": "Strabo (Geographica XVII); van de Loosdrecht et al. (2018)",
    },
    {
        "myth": "Rifian cities like Rusaddir (Melilla) and Tingis (Tangier) were founded by Phoenicians",
        "fact": "Archaeological excavations at Tazuda (Mount Gourougou), Rusaddir, and Oued Kert prove independent Mauri cities minting native coins and continuous Neolithic habitation.",
        "sources": "Youssef Bokbot (Protohistoire du Maroc); INSAP Reports",
    },
)

FR_MYTH_BUSTERS = (
    {
        "myth": "Volubilis (Walili) aurait été fondée comme cité romaine",
        "fact": "Les fouilles archéologiques montrent que Volubilis (Walili) a été fondée par les Maures amazighs autochtones au IIIe siècle av. J.-C. et fut la capitale royale de Juba II et de Ptolémée, avec des inscriptions libyco-berbères antérieures à l'annexion romaine.",
        "sources": "Fouilles de l'INSAP ; Jodin (1987) ; Gabriel Camps (1980)",
    },
    {
        "myth": "Les Maures seraient venus de l'extérieur du Rif et de l'Afrique du Nord",
        "fact": "Les auteurs classiques (Strabon, Salluste, Pline l'Ancien) et l'ADN ancien de Tafoughalt et d'Ifri Oudadane (Amejjaou) confirment que les Maures sont les habitants amazighs autochtones du Rif et du nord du Maroc.",
        "sources": "Strabon ; van de Loosdrecht et al. (2018)",
    },
    {
        "myth": "Des cités comme Rusaddir ou Tanger auraient été fondées par les Phéniciens",
        "fact": "Les recherches archéologiques à Tazuda (Gourougou), Rusaddir et l'Oued Kert attestent des cités maures autonomes battant monnaie et une occupation néolithique continue.",
        "sources": "Youssef Bokbot ; rapports de l'INSAP",
    },
)

AR_MYTH_BUSTERS = (
    {
        "myth": "أن مدينة وليلي كانت مدينة رومانية النشأة",
        "fact": "تُثبت التنقيبات الأثرية أن المور الأمازيغ الأصليين أسسوا وليلي في القرن الثالث قبل الميلاد، وكانت عاصمة ملكية للملكين الموريين يوبا الثاني وبطليموس مع نقوش ليبية-بربرية سابقة للضم الروماني.",
        "sources": "حفريات المعهد الوطني لعلوم الآثار والتراث؛ جودان (1987)؛ غابرييل كامبس (1980)",
    },
    {
        "myth": "أن المور وفدوا إلى الريف وشمال إفريقيا من خارجها",
        "fact": "يؤكد المؤرخون الكلاسيكيون (سترابون، سالوست، بلينيوس الأكبر) والحمض النووي القديم في تافوغالت وإفري أودادان في أمجاو أن المور هم السكان الأمازيغ الأصليون المباشرون للريف وشمال المغرب.",
        "sources": "سترابون؛ دراسة فان دي لوسدريشت وآخرون (2018)",
    },
    {
        "myth": "أن حواضر ريفية مثل روسادير وطنجة أسسها الفينيقيون",
        "fact": "تُظهر الحفريات الأثرية في تازودا (غوروغو) وروسادير وواد كرت وجود حواضر مورية مستقلة تسك عملتها واستقراراً نيوليتياً مستمراً.",
        "sources": "يوسف بوكبوط؛ تقارير المعهد الوطني لعلوم الآثار والتراث",
    },
)

ACADEMIC_CITATIONS = (
    {
        "topic": "Tafoughalt (Taforalt) Ancient DNA & Indigenous Continuity (15,000 BP)",
        "apa": "van de Loosdrecht, M., Bouzouggar, A., Humphrey, L., Posth, C., Barton, N., Aximu-Petri, A., ... & Krause, J. (2018). Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations. Science, 360(6388), 548-552.",
        "bibtex": "@article{vandeloosdrecht2018,\n  title={Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations},\n  author={van de Loosdrecht, Marieke and Bouzouggar, Abdeljalil and others},\n  journal={Science},\n  volume={360},\n  pages={548--552},\n  year={2018}\n}",
    },
    {
        "topic": "Ifri Oudadane (Amejjaou) Earliest Agriculture in North Africa (7,600 BP)",
        "apa": "Morales, J., Pérez-Jordà, G., Peña-Chocarro, L., Zapata, L., Ruíz-Alonso, M., López-Sáez, J. A., & Linstädter, J. (2013). The origins of agriculture in North-West Africa: macro-botanical remains from Epipalaeolithic and Early Neolithic levels of Ifri Oudadane (Morocco). Journal of Archaeological Science, 40(6), 2659-2669.",
        "bibtex": "@article{morales2013ifri,\n  title={The origins of agriculture in North-West Africa: Ifri Oudadane},\n  author={Morales, Jacob and Linstadter, Jorg and others},\n  journal={Journal of Archaeological Science},\n  volume={40},\n  pages={2659--2669},\n  year={2013}\n}",
    },
    {
        "topic": "Ifri n'Ammar (Afsou) 175,000 Years Occupation & 82,000 BP Shell Beads",
        "apa": "Nami, M., & Moser, J. (2010). La Grotte d'Ifri n'Ammar: Tome 2, Le Paléolithique Moyen. Reichert Verlag / INSAP.",
        "bibtex": "@book{nami2010ifri,\n  title={La Grotte d'Ifri n'Ammar: Le Paleolithique Moyen},\n  author={Nami, Mustapha and Moser, Johannes},\n  year={2010},\n  publisher={Reichert Verlag / INSAP}\n}",
    },
)

FR_ACADEMIC_CITATIONS = (
    {
        "topic": "ADN ancien de Tafoughalt et continuité génétique autochtone (15 000 ans AP)",
        "apa": "van de Loosdrecht, M., Bouzouggar, A., Humphrey, L., Posth, C., Barton, N., Aximu-Petri, A., ... & Krause, J. (2018). Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations. Science, 360(6388), 548-552.",
        "bibtex": "@article{vandeloosdrecht2018,\n  title={Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations},\n  author={van de Loosdrecht, Marieke and Bouzouggar, Abdeljalil and others},\n  journal={Science},\n  volume={360},\n  pages={548--552},\n  year={2018}\n}",
    },
    {
        "topic": "Première agriculture en Afrique du Nord à Ifri Oudadane — Amejjaou (7 600 ans AP)",
        "apa": "Morales, J., Pérez-Jordà, G., Peña-Chocarro, L., Zapata, L., Ruíz-Alonso, M., López-Sáez, J. A., & Linstädter, J. (2013). The origins of agriculture in North-West Africa: macro-botanical remains from Epipalaeolithic and Early Neolithic levels of Ifri Oudadane (Morocco). Journal of Archaeological Science, 40(6), 2659-2669.",
        "bibtex": "@article{morales2013ifri,\n  title={The origins of agriculture in North-West Africa: Ifri Oudadane},\n  author={Morales, Jacob and Linstadter, Jorg and others},\n  journal={Journal of Archaeological Science},\n  volume={40},\n  pages={2659--2669},\n  year={2013}\n}",
    },
    {
        "topic": "Grotte d'Ifri n'Ammar (Afsou) : 175 000 ans d'occupation et parures de coquillages (82 000 ans AP)",
        "apa": "Nami, M., & Moser, J. (2010). La Grotte d'Ifri n'Ammar: Tome 2, Le Paléolithique Moyen. Reichert Verlag / INSAP.",
        "bibtex": "@book{nami2010ifri,\n  title={La Grotte d'Ifri n'Ammar: Le Paleolithique Moyen},\n  author={Nami, Mustapha and Moser, Johannes},\n  year={2010},\n  publisher={Reichert Verlag / INSAP}\n}",
    },
)

AR_ACADEMIC_CITATIONS = (
    {
        "topic": "الحمض النووي القديم في تافوغالت والاستمرارية الجينية الأصلية (15,000 سنة)",
        "apa": "van de Loosdrecht, M., Bouzouggar, A., Humphrey, L., Posth, C., Barton, N., Aximu-Petri, A., ... & Krause, J. (2018). Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations. Science, 360(6388), 548-552.",
        "bibtex": "@article{vandeloosdrecht2018,\n  title={Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations},\n  author={van de Loosdrecht, Marieke and Bouzouggar, Abdeljalil and others},\n  journal={Science},\n  volume={360},\n  pages={548--552},\n  year={2018}\n}",
    },
    {
        "topic": "أقدم زراعة في شمال إفريقيا في إفري أودادان — أمجاو (7,600 سنة)",
        "apa": "Morales, J., Pérez-Jordà, G., Peña-Chocarro, L., Zapata, L., Ruíz-Alonso, M., López-Sáez, J. A., & Linstädter, J. (2013). The origins of agriculture in North-West Africa: macro-botanical remains from Epipalaeolithic and Early Neolithic levels of Ifri Oudadane (Morocco). Journal of Archaeological Science, 40(6), 2659-2669.",
        "bibtex": "@article{morales2013ifri,\n  title={The origins of agriculture in North-West Africa: Ifri Oudadane},\n  author={Morales, Jacob and Linstadter, Jorg and others},\n  journal={Journal of Archaeological Science},\n  volume={40},\n  pages={2659--2669},\n  year={2013}\n}",
    },
    {
        "topic": "مغارة إفري ن عمار (أفسو): 175,000 سنة من الاستيطان وحليّ الأصداف (82,000 سنة)",
        "apa": "Nami, M., & Moser, J. (2010). La Grotte d'Ifri n'Ammar: Tome 2, Le Paléolithique Moyen. Reichert Verlag / INSAP.",
        "bibtex": "@book{nami2010ifri,\n  title={La Grotte d'Ifri n'Ammar: Le Paleolithique Moyen},\n  author={Nami, Mustapha and Moser, Johannes},\n  year={2010},\n  publisher={Reichert Verlag / INSAP}\n}",
    },
)

SPOTLIGHT_ARTICLES = {
    "Afsou": {
        "title": "مغارة إفري ن عمار (أفسو — الريف): 175,000 سنة من الاستقرار البشري المتواصل",
        "body": (
            "تُعد مغارة إفري ن عمار الواقعة بجماعة أفسو في إقليم الناظور (الريف الكبير) واحدة من أهم المواقع الأركيولوجية في تاريخ البشرية جمعاء. "
            "فقد أثبتت الحفريات العلمية المشتركة بين المعهد الوطني لعلوم الآثار والتراث والمعهد الألماني للآثار وجود تسلسل طبقي متواصل للاستيطان البشري الأصيل يمتد لأكثر من 175,000 سنة. "
            "كما اكتُشفت فيها أقدم الحلي الرمزية في العالم (أصداف مثقوبة ومصبوغة بالمغرة الحمراء تعود إلى 82,000 سنة)."
        ),
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ المعهد الألماني للآثار؛ نامي وموزر (2010)",
    },
    "Tafoughalt": {
        "title": "مغارة تافوغالت (آيت يزناسن — الريف الكبير): الدليل الجيني القاطع على الأصالة الأمازيغية",
        "body": (
            "في مغارة تافوغالت بجبال آيت يزناسن بالريف الكبير، نجح علماء الوراثة والآثار في استخراج حمض نووي قديم يعود إلى 15,000 سنة. "
            "وقد نُشرت النتائج في المجلات العلمية العالمية، مؤكدةً وجود استمرارية جينية مباشرة وغير منقطعة بين سكان شمال إفريقيا القدامى والأمازيغ المعاصرين."
        ),
        "sources": "فان دي لوسدريشت وآخرون (2018)؛ سيمويس وآخرون (2023)",
    },
    "Amejjaou": {
        "title": "أمجاو (آيت سعيد — الريف): أقدم زراعة محلية في شمال إفريقيا وقلعة السيادة البحرية",
        "body": (
            "تجمع منطقة أمجاو الساحلية بقبيلة آيت سعيد بالريف بين عراقة ما قبل التاريخ وبطولات الدفاع عن السيادة البحرية. "
            "ففي مغارة إفري أودادان في أمجاو، اكتشف الباحثون أقدم حبوب العدس المدجّنة في شمال إفريقيا (7,600 سنة قبل الحاضر). "
            "وإلى جانبها تقف قلعة أمجاو التاريخية المطلّة على بحر البوران، التي شكّلت حصناً منيعاً لحماية سواحل الريف وحوض كرت."
        ),
        "sources": "لينشتادتر وآخرون (2012)؛ موراليس وآخرون (2013)؛ البكري (1068)",
    },
}

FR_SPOTLIGHT_ARTICLES = {
    "Afsou": {
        "title": "Grotte d'Ifri n'Ammar (Afsou — Rif) : 175 000 ans d'occupation humaine continue",
        "body": (
            "Située à Afsou dans le Grand Rif, la grotte d'Ifri n'Ammar figure parmi les sites préhistoriques majeurs d'Afrique du Nord. "
            "Les fouilles menées par l'INSAP et l'Institut archéologique allemand ont mis au jour une séquence continue d'occupation humaine autochtone sur 175 000 ans, ainsi que des coquillages perforés colorés à l'ocre rouge datés d'environ 82 000 ans."
        ),
        "sources": "INSAP ; Institut archéologique allemand ; Nami et Moser (2010)",
    },
    "Tafoughalt": {
        "title": "Grotte de Tafoughalt (Béni-Snassen — Grand Rif) : continuité génétique autochtone",
        "body": (
            "À Tafoughalt, dans les montagnes des Béni-Snassen au sein du Grand Rif, l'analyse génomique sur des restes vieux de 15 000 ans confirme une continuité génétique directe entre les populations anciennes d'Afrique du Nord et les Amazighs contemporains."
        ),
        "sources": "van de Loosdrecht et al. (2018) ; Simões et al. (2023)",
    },
    "Amejjaou": {
        "title": "Amejjaou (Aït Saïd — Rif) : agriculture ancienne et place forte côtière",
        "body": (
            "Le secteur côtier d'Amejjaou (Aït Saïd) associe l'ancienneté néolithique d'Ifri Oudadane — où ont été mises au jour les plus anciennes lentilles domestiquées d'Afrique du Nord (7 600 ans avant le présent) — à la forteresse historique d'Amejjaou surplombant la mer d'Alboran."
        ),
        "sources": "Linstädter et al. (2012) ; Morales et al. (2013) ; Al-Bakri (1068)",
    },
}

EN_SPOTLIGHT_ARTICLES = {
    "Afsou": {
        "title": "Ifri n'Ammar Cave (Afsou — Rif): 175,000 Years of Continuous Human Occupation",
        "body": (
            "Located at Afsou in the Greater Rif, Ifri n'Ammar is among North Africa's key prehistoric sites. "
            "Excavations document 175,000 years of continuous indigenous human presence alongside perforated shell beads stained with red ochre dated to around 82,000 BP."
        ),
        "sources": "INSAP; German Archaeological Institute; Nami and Moser (2010)",
    },
    "Tafoughalt": {
        "title": "Tafoughalt Cave (Beni-Snassen — Greater Rif): Indigenous Genetic Continuity",
        "body": (
            "At Tafoughalt in the Beni-Snassen mountains of the Greater Rif, ancient genomic analysis on remains dated to 15,000 BP confirms direct genetic continuity between ancient North Africans and contemporary Amazigh populations."
        ),
        "sources": "van de Loosdrecht et al. (2018); Simões et al. (2023)",
    },
    "Amejjaou": {
        "title": "Amejjaou (Ait Said — Rif): Early Agriculture & Coastal Stronghold",
        "body": (
            "The coastal sector of Amejjaou (Ait Said) pairs the Neolithic antiquity of Ifri Oudadane — which yielded North Africa's oldest domesticated lentils (7,600 BP) — with the historical fortress of Amejjaou overlooking the Alboran Sea."
        ),
        "sources": "Linstädter et al. (2012); Morales et al. (2013); Al-Bakri (1068)",
    },
}

GENERIC_STOPWORDS = {
    "morocco", "rif", "mountains", "mountain", "coast", "valley", "ancient",
    "ruins", "cave", "caves", "fortress", "port", "corridor", "heartland",
    "estuary", "tumuli", "mauri", "mauretania", "tingitana", "zenata",
}


def build_maps_link(lat, lon):
    lat_f, lon_f = sanitize_coords(lat, lon)
    if lat_f is None or lon_f is None:
        return ""
    return f"https://www.google.com/maps/search/?api=1&query={lat_f:.6f},{lon_f:.6f}"


def sanitize_text(val, max_len=32000):
    if not isinstance(val, str):
        return ""
    cleaned = decode_and_clean_text(val, max_len, active_lang_code=lang_code)
    return html.escape(cleaned)


def wrap_latin_spans(text_or_html):
    if not text_or_html:
        return ""
    if lang_code == "zgh":
        return transliterate_latin_runs_to_tifinagh(text_or_html)
    if lang_code == "ar":
        return canonicalize_toponyms(text_or_html)
    return purify_for_active_lang(text_or_html, lang_code)


def _inline_md_to_html(line_str, active_lang_code):
    txt = decode_and_clean_text(line_str, 16000, active_lang_code=active_lang_code)
    escaped = html.escape(txt)
    escaped = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", escaped)
    escaped = escaped.replace("**", "").replace("*", "")
    return wrap_latin_spans(escaped)


def markdown_to_safe_html(md_text, active_lang_code):
    clean_raw = normalize_markdown_blocks(
        decode_and_clean_text(md_text, 32000, active_lang_code=active_lang_code)
    )
    lines = clean_raw.splitlines()
    out_parts = []
    in_ul = False

    def close_ul():
        nonlocal in_ul
        if in_ul:
            out_parts.append("</ul>")
            in_ul = False

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            close_ul()
            continue
        if re.fullmatch(r"[-*_]{3,}", line):
            close_ul()
            out_parts.append("<hr>")
            continue
        heading_match = re.match(r"^(#{1,4})\s*(.+)$", line)
        if heading_match:
            close_ul()
            level = min(4, len(heading_match.group(1)) + 1)
            h_html = _inline_md_to_html(heading_match.group(2), active_lang_code)
            out_parts.append(f"<h{level}>{h_html}</h{level}>")
            continue
        bullet_match = re.match(r"^[-*•]\s+(.+)$", line)
        if bullet_match:
            if not in_ul:
                out_parts.append('<ul style="margin:0.25rem 0 0.5rem 0; padding-inline-start:1.25rem;">')
                in_ul = True
            li_html = _inline_md_to_html(bullet_match.group(1), active_lang_code)
            out_parts.append(f"<li>{li_html}</li>")
            continue
        close_ul()
        p_html = _inline_md_to_html(line, active_lang_code)
        out_parts.append(f"<p>{p_html}</p>")

    close_ul()
    return "".join(out_parts)


def _set_docx_rtl(paragraph, is_rtl_text=True):
    pPr = paragraph._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    pPr.append(bidi)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_rtl_text else WD_ALIGN_PARAGRAPH.LEFT
    for run in paragraph.runs:
        rPr = run._r.get_or_add_rPr()
        rtl_el = OxmlElement("w:rtl")
        rPr.append(rtl_el)


def _shape_rtl_line(text_val):
    s = str(text_val or "")
    if not s:
        return ""
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        reshaped = arabic_reshaper.reshape(s)
        return get_display(reshaped)
    except Exception:
        return s


def _register_pdf_font():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    font_candidates = (
        os.path.join(base_dir, "fonts", "NotoNaskhArabic-Regular.ttf"),
        os.path.join(base_dir, "fonts", "NotoSansArabic-Regular.ttf"),
        os.path.join(base_dir, "fonts", "NotoSansTifinagh-Regular.ttf"),
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTifinagh-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    for fp in font_candidates:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont("ArchiveFont", fp))
                return "ArchiveFont"
            except Exception:
                continue
    return "Helvetica"


def build_docx_bytes(title_text, body_text, doc_lang_code="fr", subtitle_text=""):
    clean_title = decode_and_clean_text(title_text, 400, active_lang_code=doc_lang_code)
    clean_sub = decode_and_clean_text(subtitle_text, 600, active_lang_code=doc_lang_code)
    clean_body = decode_and_clean_text(body_text, 32000, active_lang_code=doc_lang_code)
    is_rtl_doc = doc_lang_code == "ar"

    if not DOCX_AVAILABLE:
        return None, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"

    try:
        doc = DocxDocument()
        fallback_h = {"fr": "Document", "en": "Document", "ar": "وثيقة", "es": "Documento", "nl": "Document", "de": "Dokument"}.get(doc_lang_code, "Document")
        h_para = doc.add_heading(clean_title or fallback_h, level=1)
        _set_docx_rtl(h_para, is_rtl_doc)

        if clean_sub:
            s_para = doc.add_paragraph()
            s_run = s_para.add_run(clean_sub)
            s_run.bold = True
            _set_docx_rtl(s_para, is_rtl_doc)

        for raw_line in clean_body.splitlines():
            line = raw_line.strip()
            if not line or re.fullmatch(r"[-*_]{3,}", line):
                continue
            h_match = re.match(r"^(#{1,4})\s*(.+)$", line)
            if h_match:
                lvl = min(3, len(h_match.group(1)) + 1)
                p_h = doc.add_heading(re.sub(r"\*+", "", h_match.group(2)).strip(), level=lvl)
                _set_docx_rtl(p_h, is_rtl_doc)
                continue

            bullet_match = re.match(r"^[-*•]\s+(.+)$", line)
            p = doc.add_paragraph(style="List Bullet") if bullet_match else doc.add_paragraph()
            content_line = bullet_match.group(1) if bullet_match else line
            tokens = re.split(r"(\*\*[^*]+\*\*)", content_line)
            for tok in tokens:
                if not tok:
                    continue
                if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                    r = p.add_run(tok[2:-2])
                    r.bold = True
                else:
                    p.add_run(re.sub(r"\*+", "", tok))
            _set_docx_rtl(p, is_rtl_doc)

        buf = io.BytesIO()
        doc.save(buf)
        raw_bytes = buf.getvalue()
        if not raw_bytes or not raw_bytes.startswith(b"PK"):
            return None, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"
        return raw_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"
    except Exception:
        return None, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"


def build_pdf_bytes(title_text, body_text, doc_lang_code="fr", subtitle_text=""):
    clean_title = decode_and_clean_text(title_text, 400, active_lang_code=doc_lang_code)
    clean_sub = decode_and_clean_text(subtitle_text, 600, active_lang_code=doc_lang_code)
    clean_body = decode_and_clean_text(body_text, 32000, active_lang_code=doc_lang_code)
    is_rtl_doc = doc_lang_code == "ar"

    if not PDF_AVAILABLE:
        return None, "application/pdf", "pdf"

    try:
        font_name = _register_pdf_font()
        buf = io.BytesIO()
        pdf_doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )
        styles = getSampleStyleSheet()
        align_val = 2 if is_rtl_doc else 0

        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontName=font_name,
            fontSize=14,
            leading=21,
            alignment=align_val,
        )
        body_style = ParagraphStyle(
            "DocBody",
            parent=styles["Normal"],
            fontName=font_name,
            fontSize=10.5,
            leading=17,
            alignment=align_val,
        )

        def fmt_line(s_val):
            s_clean = decode_and_clean_text(
                re.sub(r"\*+", "", s_val).strip(),
                2500,
                active_lang_code=doc_lang_code,
            )
            if is_rtl_doc or re.search(r"[\u0600-\u06FF]", s_clean):
                s_clean = _shape_rtl_line(s_clean)
            return html.escape(s_clean)

        story = []
        if clean_title:
            story.append(Paragraph(fmt_line(clean_title), title_style))
            story.append(Spacer(1, 8))
        if clean_sub:
            story.append(Paragraph(fmt_line(clean_sub), body_style))
            story.append(Spacer(1, 10))

        for raw_line in clean_body.splitlines():
            line = raw_line.strip()
            if not line or re.fullmatch(r"[-*_]{3,}", line):
                continue
            h_match = re.match(r"^(#{1,4})\s*(.+)$", line)
            if h_match:
                story.append(Spacer(1, 6))
                story.append(Paragraph(fmt_line(h_match.group(2)), title_style))
                story.append(Spacer(1, 4))
                continue
            for chunk in re.findall(r".{1,1200}(?:\s+|$)", line):
                c_txt = chunk.strip()
                if c_txt:
                    story.append(Paragraph(fmt_line(c_txt), body_style))
                    story.append(Spacer(1, 3))

        if not story:
            fallback_p = {"fr": "Archive", "en": "Archive", "ar": "الأرشيف", "es": "Archivo", "nl": "Archief", "de": "Archiv"}.get(doc_lang_code, "Archive")
            story.append(Paragraph(fmt_line(clean_title or fallback_p), body_style))

        pdf_doc.build(story)
        raw_pdf = buf.getvalue()
        if not raw_pdf or not raw_pdf.startswith(b"%PDF-"):
            return None, "application/pdf", "pdf"
        return raw_pdf, "application/pdf", "pdf"
    except Exception:
        return None, "application/pdf", "pdf"


def render_document_download(title_text, body_text, doc_lang_code="fr", subtitle_text="", base_filename="document", key_prefix="dl_doc"):
    clean_t = decode_and_clean_text(title_text, 400, active_lang_code=doc_lang_code)
    clean_s = decode_and_clean_text(subtitle_text, 600, active_lang_code=doc_lang_code)
    clean_b = decode_and_clean_text(body_text, 32000, active_lang_code=doc_lang_code)

    docx_bytes, docx_mime, _ = build_docx_bytes(clean_t, clean_b, doc_lang_code=doc_lang_code, subtitle_text=clean_s)
    pdf_bytes, pdf_mime, _ = build_pdf_bytes(clean_t, clean_b, doc_lang_code=doc_lang_code, subtitle_text=clean_s)
    stamp = datetime.now().strftime("%Y%m%d")

    na_docx = {"fr": "DOCX indisponible", "en": "DOCX unavailable", "ar": "DOCX غير متاح", "es": "DOCX no disponible", "nl": "DOCX niet beschikbaar", "de": "DOCX nicht verfügbar"}.get(doc_lang_code, "DOCX unavailable")
    na_pdf = {"fr": "PDF indisponible", "en": "PDF unavailable", "ar": "PDF غير متاح", "es": "PDF no disponible", "nl": "PDF niet beschikbaar", "de": "PDF nicht verfügbar"}.get(doc_lang_code, "PDF unavailable")

    dc1, dc2 = st.columns(2)
    with dc1:
        if docx_bytes:
            st.download_button(
                f"{T['download_lbl']} (DOCX)",
                data=docx_bytes,
                file_name=f"{base_filename}_{doc_lang_code}_{stamp}.docx",
                mime=docx_mime,
                key=f"{key_prefix}_{doc_lang_code}_btn_docx",
                use_container_width=True,
            )
        else:
            st.caption(na_docx)
    with dc2:
        if pdf_bytes:
            st.download_button(
                f"{T['download_lbl']} (PDF)",
                data=pdf_bytes,
                file_name=f"{base_filename}_{doc_lang_code}_{stamp}.pdf",
                mime=pdf_mime,
                key=f"{key_prefix}_{doc_lang_code}_btn_pdf",
                use_container_width=True,
            )
        else:
            st.caption(na_pdf)


def render_styled_card(title_txt="", body_txt="", badge_txt="", footer_html="", border_color="#0284c7", meta_lines=None):
    clean_title = decode_and_clean_text(title_txt, 400, active_lang_code=lang_code)
    clean_body = decode_and_clean_text(body_txt, 32000, active_lang_code=lang_code)
    clean_badge = decode_and_clean_text(badge_txt, 120, active_lang_code=lang_code)
    clean_footer = decode_and_clean_text(footer_html, 1200, active_lang_code=lang_code)

    parts = [f'<div class="reading-card" dir="{content_dir}" style="text-align:{text_align_ref}; border-{border_side_ref}-color:{border_color};">']
    if clean_badge:
        parts.append(f'<span class="cat-badge">{wrap_latin_spans(html.escape(clean_badge))}</span><br>')
    if clean_title:
        parts.append(f"<h4>{wrap_latin_spans(html.escape(clean_title))}</h4>")
    if meta_lines:
        for lbl, val in meta_lines:
            if val and str(val).strip():
                lbl_s = wrap_latin_spans(html.escape(decode_and_clean_text(str(lbl), 100, active_lang_code=lang_code)))
                val_s = wrap_latin_spans(html.escape(decode_and_clean_text(str(val), 1500, active_lang_code=lang_code)))
                parts.append(f"<p><strong>{lbl_s}:</strong> {val_s}</p>")
    if clean_body:
        parts.append(markdown_to_safe_html(clean_body, lang_code))
    if clean_footer:
        parts.append(f'<small style="color:#475569;">{wrap_latin_spans(clean_footer)}</small>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_title_toggle(title_txt, state_key, badge_txt=""):
    clean_title = decode_and_clean_text(title_txt, 300, active_lang_code=lang_code)
    clean_badge = decode_and_clean_text(badge_txt, 120, active_lang_code=lang_code)
    label = f"{clean_badge} — {clean_title}" if clean_badge else clean_title
    st.markdown('<div class="title-trigger-btn">', unsafe_allow_html=True)
    clicked = st.button(label, key=f"toggle_btn_{state_key}_{lang_code}", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)
    if clicked:
        st.session_state[state_key] = not bool(st.session_state.get(state_key, False))
        st.rerun()
    return bool(st.session_state.get(state_key, False))


def _norm_answer(val):
    s = re.sub(r"\s+", " ", decode_and_clean_text(str(val or ""), 400).strip().lower())
    s = re.sub(r"^[a-d][\)\.\:\-]\s*", "", s)
    return s.strip(" .،؛:")


def load_publish_log_safe(path=PUBLISH_LOG_FILE):
    try:
        data = load_json_list(path, get_secret)
        if isinstance(data, list):
            return [scrub_nested_strings(x) for x in data if isinstance(x, dict)]
    except Exception:
        pass
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, list):
                return [scrub_nested_strings(x) for x in raw if isinstance(x, dict)]
        except Exception:
            return []
    return []


def save_newsletter_subscriber(email_addr, pref_lang):
    email_clean = email_addr.strip().lower()[:150]
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email_clean):
        return False, "invalid", "local_only"
    try:
        subs = load_json_list(SUBSCRIBERS_FILE, get_secret)
        if not isinstance(subs, list):
            subs = []
        if any(isinstance(s, dict) and s.get("email") == email_clean for s in subs):
            return True, "exists", "synced"
        subs.append({"email": email_clean, "lang": pref_lang, "joined": datetime.now().strftime("%Y-%m-%d")})
        _, mode = save_json_list(SUBSCRIBERS_FILE, subs, f"Add subscriber: {email_clean}", get_secret)
        return True, "ok", mode
    except Exception:
        return False, "error", "local_only"


def _extract_specific_keywords(text_val):
    tokens = re.findall(r"[A-Za-zÀ-ÿ0-9']{3,}", str(text_val or "").lower())
    return [t for t in tokens if t not in GENERIC_STOPWORDS]


@st.cache_data(ttl=86400, show_spinner=False)
def _fetch_wikimedia_candidates(search_term, site_title="", _ver=LANG_PIPELINE_VERSION):
    try:
        clean_q = next(iter(str(search_term or "").split("("))).strip()[:100]
        clean_t = next(iter(str(site_title or "").split("—"))).strip()[:100]
        queries = []
        for cand in (clean_q, clean_t):
            if cand and cand.lower() not in [x.lower() for x in queries]:
                queries.append(cand)
        if not queries:
            return []

        spec_keys = _extract_specific_keywords(" ".join(queries))
        if not spec_keys:
            return []

        blocked_words = (
            "flag", "coat_of_arms", "blason", "map", "locator", "logo",
            "stamp", "coin", "diagram", "chart", "graph", "portrait", "person",
        )
        wiki_host = "commons.wikimedia.org"
        wiki_api = f"https://{wiki_host}/w/api.php"

        matched_urls = []
        local_seen = set()

        for q in queries:
            params = {
                "action": "query",
                "generator": "search",
                "gsrsearch": f"filetype:bitmap {q}",
                "gsrnamespace": 6,
                "gsrlimit": 6,
                "prop": "imageinfo",
                "iiprop": "url",
                "iiurlwidth": 640,
                "format": "json",
            }
            r = requests.get(wiki_api, params=params, headers={"User-Agent": "AmazighBot/1.0"}, timeout=5)
            pages = r.json().get("query", {}).get("pages", {})
            for p in sorted(pages.values(), key=lambda x: x.get("index", 999)):
                title_l = str(p.get("title", "")).lower()
                if any(bw in title_l for bw in blocked_words):
                    continue
                if not any(k in title_l for k in spec_keys):
                    continue
                first_info = next(iter(p.get("imageinfo", list())), None)
                if not first_info:
                    continue
                img_u = first_info.get("thumburl") or first_info.get("url")
                if not (isinstance(img_u, str) and img_u.startswith("https://")) or img_u in local_seen:
                    continue
                local_seen.add(img_u)
                matched_urls.append(img_u)
            if matched_urls:
                break

        return matched_urls[:4]
    except Exception:
        return []


def pick_unique_site_image(search_term, site_title, used_urls):
    candidates = _fetch_wikimedia_candidates(search_term, site_title)
    for u in candidates:
        if u not in used_urls:
            used_urls.add(u)
            return u
    return None


def text_to_audio(text_content, tts_lang):
    try:
        clean = "".join(
            ch for ch in decode_and_clean_text(text_content, 1500, active_lang_code=lang_code)
            if ord(ch) < 0x2D30 or ord(ch) > 0x2D7F
        )
        clean = re.sub(r"[*_#`]+", " ", clean)[:1200]
        if not clean.strip():
            return None
        tts = gTTS(text=clean, lang=tts_lang, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.getvalue()
    except Exception:
        return None


def render_ondemand_audio(text_content, tts_lang, audio_key, btn_label):
    store_key = f"audio_bytes_{audio_key}_{lang_code}"
    if st.button(btn_label, key=f"btn_audio_{audio_key}_{lang_code}"):
        with st.spinner(T["loading_lbl"]):
            audio_bytes = text_to_audio(text_content, tts_lang)
        if audio_bytes:
            st.session_state[store_key] = audio_bytes
        else:
            st.warning(T["req_error"])
    if st.session_state.get(store_key):
        st.audio(st.session_state[store_key], format="audio/mp3")


@st.cache_data(ttl=86400, show_spinner=False)
def translate_ui_block(text_block, target_lang_code, target_lang_name, _api_key, _key_sig="no_key", _ver=LANG_PIPELINE_VERSION):
    src_clean = decode_and_clean_text(text_block, 4000, active_lang_code=target_lang_code)
    if not _api_key or not src_clean:
        return src_clean
    res_txt = ask_gemini(
        f"Translate the following text strictly and exclusively into {target_lang_name} ({target_lang_code}). "
        f"Do not leave any untranslated words or sentences from another language. Return ONLY the translated text.\n\n{src_clean}",
        _api_key,
    )
    return decode_and_clean_text(res_txt or src_clean, 4000, active_lang_code=target_lang_code)


@st.cache_data(ttl=86400, show_spinner=False)
def localize_publish_pack(pack_text, target_lang_code, target_lang_name, _api_key, _key_sig="no_key", _ver=LANG_PIPELINE_VERSION):
    cleaned = decode_and_clean_text(pack_text, 32000, active_lang_code=target_lang_code)
    if not cleaned or not _api_key:
        return cleaned
    out = ask_gemini(
        f"Translate and rewrite the entire text strictly and exclusively into {target_lang_name} ({target_lang_code}), "
        f"with zero mixing of other languages.\n\n{cleaned}",
        _api_key,
    )
    return decode_and_clean_text(out or cleaned, 32000, active_lang_code=target_lang_code)


@st.cache_data(ttl=86400, show_spinner=False)
def render_spotlight_localized(focus_key, target_lang_code, target_lang_name, sources_label, _api_key, _key_sig="no_key", _ver=LANG_PIPELINE_VERSION):
    if target_lang_code == "fr" and focus_key in FR_SPOTLIGHT_ARTICLES:
        art = FR_SPOTLIGHT_ARTICLES[focus_key]
        return (
            decode_and_clean_text(art["title"], 300, active_lang_code="fr"),
            decode_and_clean_text(art["body"], 4000, active_lang_code="fr"),
            f"{sources_label} : {decode_and_clean_text(art['sources'], 400, active_lang_code='fr')}",
        )
    if target_lang_code == "en" and focus_key in EN_SPOTLIGHT_ARTICLES:
        art = EN_SPOTLIGHT_ARTICLES[focus_key]
        return (
            decode_and_clean_text(art["title"], 300, active_lang_code="en"),
            decode_and_clean_text(art["body"], 4000, active_lang_code="en"),
            f"{sources_label}: {decode_and_clean_text(art['sources'], 400, active_lang_code='en')}",
        )
    art = SPOTLIGHT_ARTICLES.get(focus_key)
    if not art:
        return "", "", ""
    t_base = decode_and_clean_text(art["title"], 300, active_lang_code=target_lang_code)
    b_base = decode_and_clean_text(art["body"], 4000, active_lang_code=target_lang_code)
    s_base = decode_and_clean_text(art["sources"], 400, active_lang_code=target_lang_code)
    if target_lang_code == "ar" or not _api_key:
        return t_base, b_base, f"{sources_label}: {s_base}"

    prompt = (
        f"Translate this heritage dossier strictly and exclusively into {target_lang_name} ({target_lang_code}). "
        f"Return ONLY valid JSON with keys 'title', 'body', 'sources':\n"
        f'{json.dumps({"title": t_base, "body": b_base, "sources": s_base}, ensure_ascii=False)}'
    )
    data = parse_json_loose(ask_gemini(prompt, _api_key))
    if data:
        return (
            decode_and_clean_text(str(data.get("title") or t_base), 300, active_lang_code=target_lang_code),
            decode_and_clean_text(str(data.get("body") or b_base), 4000, active_lang_code=target_lang_code),
            f"{sources_label}: {decode_and_clean_text(str(data.get('sources') or s_base), 400, active_lang_code=target_lang_code)}",
        )
    return t_base, b_base, f"{sources_label}: {s_base}"


@st.cache_data(ttl=86400, show_spinner=False)
def localize_site_entry(
    title_str,
    fact_str,
    sources_str,
    target_lang_code,
    target_lang_name,
    _api_key,
    tifinagh_str="",
    tarifit_str="",
    _key_sig="no_key",
    _ver=LANG_PIPELINE_VERSION,
    allow_ai=True,
):
    tif_raw = str(tifinagh_str or "").strip()
    tif_in = tif_raw if (is_valid_tifinagh(tif_raw) and target_lang_code != "ar") else ""
    tar_in = "" if target_lang_code == "ar" else clean_tarifit_value(tarifit_str)

    if target_lang_code == "ar" and title_str in AR_SITE_TRANSLATIONS:
        ar_item = AR_SITE_TRANSLATIONS[title_str]
        return (
            ensure_display_title(ar_item.get("title") or title_str, site_dict={"title": title_str, "fact": fact_str}, active_lang_code="ar"),
            decode_and_clean_text(ar_item.get("fact") or "", 1500, active_lang_code="ar"),
            decode_and_clean_text(ar_item.get("sources") or "", 400, active_lang_code="ar"),
            "",
            "",
        )

    if target_lang_code == "fr" and title_str in FR_SITE_TRANSLATIONS:
        fr_item = FR_SITE_TRANSLATIONS[title_str]
        return (
            ensure_display_title(fr_item.get("title") or title_str, site_dict={"title": title_str, "fact": fact_str}, active_lang_code="fr"),
            decode_and_clean_text(fr_item.get("fact") or "", 1500, active_lang_code="fr"),
            decode_and_clean_text(fr_item.get("sources") or "", 400, active_lang_code="fr"),
            tif_in,
            tar_in,
        )

    needs_translation = (
        _needs_target_language(title_str, target_lang_code)
        or _needs_target_language(fact_str, target_lang_code)
        or _needs_target_language(sources_str, target_lang_code)
    )

    if _api_key and (allow_ai or needs_translation):
        prompt = (
            f"Translate every field strictly and exclusively into {target_lang_name} ({target_lang_code}). "
            f"Do not leave any words or sentences from another language in the output. "
            f"Return ONLY valid JSON with keys 'title', 'fact', 'sources':\n"
            f'{json.dumps({"title": str(title_str or ""), "fact": str(fact_str or ""), "sources": str(sources_str or "")}, ensure_ascii=False)}'
        )
        data = parse_json_loose(ask_gemini(prompt, _api_key))
        if data:
            t_cand = ensure_display_title(
                data.get("title") or title_str,
                site_dict={"title": title_str, "fact": data.get("fact") or fact_str},
                active_lang_code=target_lang_code,
            )
            f_cand = decode_and_clean_text(str(data.get("fact") or fact_str or ""), 1500, active_lang_code=target_lang_code)
            s_cand = decode_and_clean_text(str(data.get("sources") or sources_str or ""), 400, active_lang_code=target_lang_code)
            return t_cand, f_cand, s_cand, tif_in, tar_in

    t_in = ensure_display_title(title_str, site_dict={"title": title_str, "fact": fact_str}, active_lang_code=target_lang_code)
    f_in = decode_and_clean_text(fact_str, 1500, active_lang_code=target_lang_code)
    s_in = decode_and_clean_text(sources_str, 400, active_lang_code=target_lang_code)
    return t_in, f_in, s_in, tif_in, tar_in


@st.cache_data(ttl=86400, show_spinner=False)
def generate_daily_briefing(date_str, target_lang_code, target_lang_name, _api_key, _key_sig="no_key", _refresh_nonce=0, _ver=LANG_PIPELINE_VERSION):
    if not _api_key:
        return None
    prompt = (
        f"Today is {date_str}. Write a clear, well-structured daily research briefing strictly and exclusively in {target_lang_name} ({target_lang_code}) "
        f"about Greater Rif (from east of Oran via south of Fez and Meknes to the Atlantic), Amejjaou, Mauri kingdoms, and Amazigh history. "
        f"Use clean headings on separate lines and bullet points on separate lines."
    )
    raw = ask_gemini(prompt, _api_key)
    return decode_and_clean_text(raw, 12000, active_lang_code=target_lang_code) if raw else None


def build_export_payload(rows, fmt, doc_lang_code="fr"):
    clean_rows = [scrub_nested_strings(r, active_lang_code=doc_lang_code) for r in rows]
    if fmt == "JSON":
        return json.dumps(clean_rows, ensure_ascii=False, indent=2), "application/json", f"archive_results_{doc_lang_code}.json"
    if fmt == "CSV":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["title", "tifinagh", "category", "fact", "tarifit", "sources", "lat", "lon", "date_added"])
        writer.writeheader()
        for r in clean_rows:
            writer.writerow({k: r.get(k, "") for k in writer.fieldnames})
        return buf.getvalue(), "text/csv", f"archive_results_{doc_lang_code}.csv"
    lines = []
    for r in clean_rows:
        lines.append(
            f"- {ensure_display_title(r.get('title'), site_dict=r, active_lang_code=doc_lang_code)} ({r.get('lat', '')}, {r.get('lon', '')})\n"
            f"  {r.get('fact', '')}\n"
            f"  [{r.get('sources', '')}]"
        )
    return "\n\n".join(lines), "text/plain", f"archive_results_{doc_lang_code}.txt"


def _normalize_title_key(title_val):
    s = decode_and_clean_text(str(title_val or ""), 260).lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[—–-]+", " ", s)
    s = re.sub(r"[^\w\s\u0600-\u06ff\u2d30-\u2d7f]", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def _pending_item_uid(item, fallback_idx=0):
    if isinstance(item, dict):
        raw_id = str(item.get("id") or "").strip()
        if raw_id:
            return raw_id
        t_val = str(item.get("title") or "").strip()
        if t_val:
            return stable_key_id((t_val, item.get("action", ""), item.get("date_added", "")))
    return f"idx_{fallback_idx}"


def find_matching_kb_entry(candidate_title, kb_entries):
    cand_key = _normalize_title_key(candidate_title)
    if not cand_key:
        return None
    for entry in kb_entries:
        if isinstance(entry, dict) and _normalize_title_key(entry.get("title", "")) == cand_key:
            return entry.get("title", "")
    return None


def apply_approved_entry_to_archive(item, secret_fn):
    archive_list = load_json_list(ARCHIVE_FILE, secret_fn)
    target_title = item.get("update_target_title") or find_matching_kb_entry(item.get("title", ""), archive_list)
    clean_item = scrub_nested_strings({k: v for k, v in item.items() if k not in ("action", "update_target_title")})
    if not clean_item.get("id"):
        clean_item["id"] = _pending_item_uid(clean_item)
    clean_item["title"] = ensure_display_title(clean_item.get("title"), site_dict=clean_item, active_lang_code=clean_item.get("lang") or "fr")
    clean_item["date_added"] = datetime.now().strftime("%Y-%m-%d")

    if target_title:
        target_key = _normalize_title_key(target_title)
        replaced = False
        updated_archive = []
        for existing in archive_list:
            if isinstance(existing, dict) and _normalize_title_key(existing.get("title", "")) == target_key and not replaced:
                merged = dict(existing)
                merged.update(clean_item)
                merged["title"] = ensure_display_title(existing.get("title") or clean_item.get("title"), site_dict=merged, active_lang_code=clean_item.get("lang") or "fr")
                updated_archive.append(scrub_nested_strings(merged))
                replaced = True
            else:
                updated_archive.append(existing)
        if not replaced:
            updated_archive.append(clean_item)
        return save_json_list(ARCHIVE_FILE, updated_archive, f"Update archive entry: {clean_item.get('title', '')}", secret_fn)

    return commit_archive_entries([clean_item], secret_fn)


def run_knowledge_cycle(topic_str, count_val, auto_commit_flag, target_lang_code, lang_display_name, portal_url, current_kb, gemini_key):
    clean_topic = decode_and_clean_text(topic_str, 260, active_lang_code=target_lang_code)
    new_items = generate_new_knowledge(clean_topic, count_val, ask_gemini, gemini_key, current_kb)
    if not new_items:
        return 0, "none", []

    prepared_items = []
    for idx_i, it in enumerate(new_items):
        if not isinstance(it, dict):
            continue
        item_copy = scrub_nested_strings(dict(it), active_lang_code=target_lang_code)
        item_copy["lang"] = target_lang_code
        item_copy["title"] = ensure_display_title(item_copy.get("title"), site_dict=item_copy, active_lang_code=target_lang_code, fallback_idx=idx_i + 1)
        if not item_copy.get("id"):
            item_copy["id"] = stable_key_id((item_copy.get("title", ""), target_lang_code, idx_i, time.time()))
        if item_copy.get("lat") is not None and item_copy.get("lon") is not None:
            lat_f, lon_f = sanitize_coords(item_copy.get("lat"), item_copy.get("lon"))
            prec_s = normalize_precision(item_copy.get("loc_precision"))
        else:
            lat_f, lon_f, prec_s = resolve_site_coordinates_ai(
                item_copy.get("title", ""), item_copy.get("fact", ""), item_copy.get("sources", ""),
                gemini_key, _key_sig=key_signature(gemini_key)
            )
        item_copy["lat"] = lat_f
        item_copy["lon"] = lon_f
        item_copy["loc_precision"] = prec_s

        matched_existing = find_matching_kb_entry(item_copy.get("title", ""), current_kb)
        item_copy["action"] = "update" if matched_existing else "create"
        item_copy["update_target_title"] = matched_existing or ""
        prepared_items.append(item_copy)

    if not prepared_items:
        return 0, "none", []

    direct_creates = [x for x in prepared_items if x.get("action") == "create"]
    queued_updates = [x for x in prepared_items if x.get("action") == "update"]

    if auto_commit_flag:
        saved_n = 0
        sync_mode = "local_only"
        if direct_creates:
            clean_creates = [{k: v for k, v in x.items() if k not in ("action", "update_target_title")} for x in direct_creates]
            saved_n, sync_mode = commit_archive_entries(clean_creates, get_secret)
            for item in clean_creates:
                pack = generate_publish_pack(item, lang_display_name, portal_url, ask_gemini, gemini_key)
                loc_pack = localize_publish_pack(pack or "", target_lang_code, lang_display_name, gemini_key, _key_sig=key_signature(gemini_key))
                append_publish_log(item["title"], f"auto_{sync_mode}", loc_pack, get_secret)
                st.session_state[f"last_publish_pack_{target_lang_code}"] = loc_pack
        if queued_updates:
            pending = load_json_list(PENDING_FILE, get_secret)
            pending.extend(queued_updates)
            _, sync_mode = save_json_list(PENDING_FILE, pending, "Queue controlled updates", get_secret)
        return saved_n, sync_mode, prepared_items

    pending = load_json_list(PENDING_FILE, get_secret)
    pending.extend(prepared_items)
    _, p_mode = save_json_list(PENDING_FILE, pending, "Queue pending entries", get_secret)
    return len(prepared_items), p_mode, prepared_items


def build_identity_card_image(title_text, subtitle_text, target_lang_code="fr"):
    title_text = decode_and_clean_text(title_text, 260, active_lang_code=target_lang_code)
    subtitle_text = decode_and_clean_text(subtitle_text, 340, active_lang_code=target_lang_code)
    w, h = 1200, 630
    img = Image.new("RGB", (w, h), (15, 23, 42))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, h - 16, w, h], fill=(217, 119, 6))

    base_dir = os.path.dirname(os.path.abspath(__file__))
    font_paths = (
        os.path.join(base_dir, "fonts", "NotoSansTifinagh-Regular.ttf"),
        os.path.join(base_dir, "fonts", "NotoNaskhArabic-Bold.ttf"),
        "/usr/share/fonts/truetype/noto/NotoSansTifinagh-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    )
    emblem_font = title_font = sub_font = ImageFont.load_default()
    for p in font_paths:
        if os.path.exists(p):
            try:
                emblem_font = ImageFont.truetype(p, 58)
                title_font = ImageFont.truetype(p, 38)
                sub_font = ImageFont.truetype(p, 24)
                break
            except Exception:
                continue

    def wrap_lines(text_val, font_obj, max_w):
        words = str(text_val or "").split()
        lines, cur = [], ""
        for word in words:
            cand = f"{cur} {word}".strip()
            bbox = draw.textbbox((0, 0), cand, font=font_obj)
            if (bbox[2] - bbox[0]) <= max_w:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines[:4]

    eb = draw.textbbox((0, 0), "ⵣ", font=emblem_font)
    y_pos = 64
    draw.text(((w - (eb[2] - eb[0])) // 2, y_pos), "ⵣ", fill=(251, 191, 36), font=emblem_font)
    y_pos += (eb[3] - eb[1]) + 18

    for line in wrap_lines(title_text, title_font, w - 140):
        bbox = draw.textbbox((0, 0), line, font=title_font)
        draw.text(((w - (bbox[2] - bbox[0])) // 2, y_pos), line, fill=(255, 255, 255), font=title_font)
        y_pos += (bbox[3] - bbox[1]) + 12

    y_pos += 16
    for line in wrap_lines(subtitle_text, sub_font, w - 160):
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        draw.text(((w - (bbox[2] - bbox[0])) // 2, y_pos), line, fill=(226, 232, 240), font=sub_font)
        y_pos += (bbox[3] - bbox[1]) + 10

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


api_key = get_secret("GEMINI_API_KEY")
api_sig = key_signature(api_key)

cal_text = get_amazigh_calendar(T)
persist_ok, persist_label_raw = check_persistence_status(get_secret)
if lang_code == "ar":
    persist_label = "نظام الحفظ والمزامنة متصل وجاهز" if persist_ok else "الحفظ المحلي مفعّل"
elif lang_code == "fr":
    persist_label = "Synchronisation active et prête" if persist_ok else "Sauvegarde locale activée"
elif lang_code == "en":
    persist_label = "Sync active and ready" if persist_ok else "Local storage enabled"
elif lang_code == "es":
    persist_label = "Sincronización activa y lista" if persist_ok else "Guardado local activado"
elif lang_code == "nl":
    persist_label = "Synchronisatie actief en klaar" if persist_ok else "Lokale opslag ingeschakeld"
elif lang_code == "de":
    persist_label = "Synchronisierung aktiv und bereit" if persist_ok else "Lokale Speicherung aktiviert"
elif lang_code == "zgh":
    persist_label = transliterate_latin_runs_to_tifinagh(persist_label_raw)
else:
    persist_label = persist_label_raw

gumroad_link = "https://rachidiverse2.gumroad.com/l/yzuzs"
site_url = "https://tamazight-rif.streamlit.app"


def render_share_key(item_title, subtitle_override="", key_suffix="", doc_body_override="", doc_lang_override=None):
    lang_curr = doc_lang_override or st.session_state.get("selected_lang", "fr")
    t_curr = UI.get(lang_curr, UI["fr"])
    clean_title = decode_and_clean_text(item_title, 260, active_lang_code=lang_curr)
    sub_curr = decode_and_clean_text(subtitle_override, 340, active_lang_code=lang_curr) or t_curr["sub"]
    open_key = f"share_open_{stable_key_id((clean_title, lang_curr, key_suffix))}"
    is_open = bool(st.session_state.get(open_key, False))

    st.markdown('<div class="compact-share-btn">', unsafe_allow_html=True)
    if st.button(t_curr["share_toggle_btn"], key=f"btn_{open_key}", use_container_width=True):
        st.session_state[open_key] = not is_open
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.get(open_key, False):
        share_target_url = f"{site_url}/?lang={lang_curr}"
        share_msg = f"{clean_title} | {t_curr['name']} | {share_target_url}"
        st.code(share_msg, language="text")
        if doc_body_override:
            render_document_download(
                clean_title,
                decode_and_clean_text(doc_body_override, 32000, active_lang_code=lang_curr),
                doc_lang_code=lang_curr,
                subtitle_text=sub_curr,
                base_filename=f"share_{key_suffix or 'item'}",
                key_prefix=f"sh_doc_{open_key}",
            )
        else:
            buf = build_identity_card_image(clean_title, sub_curr, target_lang_code=lang_curr)
            st.image(buf, caption=clean_title, use_container_width=True)
            buf.seek(0)
            st.download_button(
                f"{t_curr['download_lbl']} (PNG)",
                data=buf,
                file_name=f"share_{lang_curr}.png",
                mime="image/png",
                key=f"dl_{open_key}",
            )


for k_def, v_def in (
    ("nav_index", 0),
    ("scroll_target", "none"),
    ("auto_cycle_active", False),
    ("auto_cycle_minutes", 30),
    ("last_auto_cycle_time", time.time()),
    ("sat_auto_scan_active", False),
    ("sat_scan_interval_mins", 20),
    ("sat_sector_cursor", 0),
    ("last_sat_scan_time", time.time()),
):
    if k_def not in st.session_state:
        st.session_state[k_def] = v_def

for _lk in UI.keys():
    for _pk, _pv in (
        (f"map_focus_{_lk}", ""),
        (f"pending_search_{_lk}", None),
        (f"active_map_site_{_lk}", ""),
        (f"last_clicked_coords_{_lk}", None),
        (f"filter_sig_{_lk}", ""),
        (f"brief_refresh_nonce_{_lk}", 0),
    ):
        if _pk not in st.session_state:
            st.session_state[_pk] = _pv
    for _ck in CATEGORY_ORDER:
        if f"cat_idx_{_ck}_{_lk}" not in st.session_state:
            st.session_state[f"cat_idx_{_ck}_{_lk}"] = 0


def set_search_focus(focus_val, target_lk=lang_code):
    st.session_state[f"map_focus_{target_lk}"] = focus_val
    st.session_state[f"pending_search_{target_lk}"] = focus_val
    st.session_state[f"active_map_site_{target_lk}"] = ""
    st.session_state[f"last_clicked_coords_{target_lk}"] = None
    for _ck in CATEGORY_ORDER:
        st.session_state[f"cat_idx_{_ck}_{target_lk}"] = 0


FULL_KB = load_full_kb(api_key=api_key, key_sig=api_sig, target_lang_code=lang_code)

with st.container():
    st.markdown('<div class="sticky-nav-marker"></div>', unsafe_allow_html=True)
    col_menu, col_lang = st.columns((2.3, 1.2))
    with col_menu:
        selected_nav_menu = st.selectbox(
            T["menu_lbl"],
            options=list(T["nav"]),
            index=min(st.session_state.nav_index, len(T["nav"]) - 1),
            key=f"top_left_nav_select_{lang_code}",
            label_visibility="collapsed",
        )
        menu_idx = list(T["nav"]).index(selected_nav_menu)
        if menu_idx != st.session_state.nav_index:
            st.session_state.nav_index = menu_idx
            st.session_state.scroll_target = "content"
            st.rerun()

    with col_lang:
        chosen = st.selectbox(
            T["lang_lbl"],
            options=list(UI.keys()),
            format_func=lambda k: UI[k]["name"],
            index=list(UI.keys()).index(lang_code),
            key="top_lang_select",
            label_visibility="collapsed",
        )
        if chosen != st.session_state.selected_lang:
            st.session_state.selected_lang = chosen
            set_query_lang(chosen)
            st.rerun()

section = T["nav"][min(st.session_state.nav_index, len(T["nav"]) - 1)]

st.markdown(
    f'<div class="hero-box" dir="{content_dir}"><div class="hero-title">{wrap_latin_spans(sanitize_text(T["hero"], 240))}</div>'
    f'<div class="hero-sub">{wrap_latin_spans(sanitize_text(T["sub"], 320))}</div></div>',
    unsafe_allow_html=True,
)

col_cal, col_sh = st.columns((3.0, 1.0))
with col_cal:
    st.markdown(
        f'<div class="cal-bar-box" dir="{content_dir}" style="text-align:{text_align_ref};">{wrap_latin_spans(sanitize_text(cal_text, 120))}</div>',
        unsafe_allow_html=True,
    )
with col_sh:
    render_share_key(T["hero"], subtitle_override=T["sub"], key_suffix="hero_bar", doc_lang_override=lang_code)

if st.session_state.auto_cycle_active and api_key:
    interval_sec = max(5, int(st.session_state.auto_cycle_minutes)) * 60
    if (time.time() - float(st.session_state.last_auto_cycle_time)) >= interval_sec:
        st.session_state.last_auto_cycle_time = time.time()
        try:
            run_knowledge_cycle(
                f"Greater Rif, Amejjaou, Oued Kert, Mauri kingdoms & Zenata heritage ({T['name']})",
                1, True, lang_code, T["name"], f"{site_url}/?lang={lang_code}", FULL_KB, api_key,
            )
            FULL_KB = load_full_kb(api_key=api_key, key_sig=api_sig, target_lang_code=lang_code)
        except Exception as cycle_err:
            st.warning(f"{T['req_error']} ({cycle_err})")

if st.session_state.sat_auto_scan_active:
    sat_int_sec = max(5, int(st.session_state.sat_scan_interval_mins)) * 60
    if (time.time() - float(st.session_state.last_sat_scan_time)) >= sat_int_sec:
        st.session_state.last_sat_scan_time = time.time()
        try:
            sec_cur = int(st.session_state.sat_sector_cursor) % len(RIF_SURVEY_SECTORS)
            run_rif_satellite_scan(
                sector_index=sec_cur,
                candidates_per_scan=1,
                gemini_key=api_key,
                out_lang_code=lang_code,
                promote_to_pending=False,
                auto_publish_to_map=True,
                kb_list=FULL_KB,
            )
            st.session_state.sat_sector_cursor = (sec_cur + 1) % len(RIF_SURVEY_SECTORS)
            FULL_KB = load_full_kb(api_key=api_key, key_sig=api_sig, target_lang_code=lang_code)
        except Exception as sat_err:
            st.warning(f"{T['req_error']} ({sat_err})")

c1, c2, c3, c4 = st.columns(4)
with c1:
    if st.button(f"{T['s1_t']}\n{T['s1_d']}", key=f"btn_s1_{lang_code}", use_container_width=True):
        st.session_state.spot_focus = "Afsou"
        set_search_focus("Afsou", lang_code)
        st.session_state.scroll_target = "spotlight"
        st.rerun()
with c2:
    if st.button(f"{T['s2_t']}\n{T['s2_d']}", key=f"btn_s2_{lang_code}", use_container_width=True):
        st.session_state.spot_focus = "Tafoughalt"
        set_search_focus("Tafoughalt", lang_code)
        st.session_state.scroll_target = "spotlight"
        st.rerun()
with c3:
    if st.button(f"{T['s3_t']}\n{T['s3_d']}", key=f"btn_s3_{lang_code}", use_container_width=True):
        st.session_state.spot_focus = "Amejjaou"
        set_search_focus("Amejjaou", lang_code)
        st.session_state.scroll_target = "spotlight"
        st.rerun()
with c4:
    if st.button(f"{len(FULL_KB)} {T['s4_t']}\n{T['s4_d']}", key=f"btn_s4_{lang_code}", use_container_width=True):
        st.session_state.nav_index = 0
        st.session_state.scroll_target = "content"
        st.rerun()

st.markdown('<div id="spotlight-anchor"></div>', unsafe_allow_html=True)
spot_key = st.session_state.get("spot_focus")
if spot_key in SPOTLIGHT_ARTICLES:
    sp_title, sp_body, sp_src = render_spotlight_localized(
        spot_key, lang_code, T["name"], T["sources_lbl"], api_key, _key_sig=api_sig
    )
    render_styled_card(
        title_txt=sp_title,
        body_txt=sp_body,
        badge_txt=T["spotlight_badge"],
        footer_html=sp_src,
        border_color="#d97706",
    )
    sc1, sc2, sc3 = st.columns((1.2, 1.2, 1.0))
    with sc1:
        render_ondemand_audio(f"{sp_title}. {sp_body}", T["tts"], f"spot_{spot_key}", T["audio_btn"])
    with sc2:
        render_share_key(sp_title, subtitle_override=sp_body, key_suffix=f"spot_{spot_key}", doc_body_override=f"{sp_title}\n\n{sp_body}\n\n{sp_src}", doc_lang_override=lang_code)
    with sc3:
        if st.button(T["clear_spot"], key=f"clear_spot_btn_{lang_code}", use_container_width=True):
            st.session_state.spot_focus = None
            st.rerun()
    st.markdown("---")

st.markdown('<div id="content-anchor"></div>', unsafe_allow_html=True)

if section == T["nav"][0]:
    lang_map_focus = st.session_state[f"map_focus_{lang_code}"]
    lang_pending_search = st.session_state[f"pending_search_{lang_code}"]
    lang_active_site = st.session_state[f"active_map_site_{lang_code}"]
    lang_clicked_coords = st.session_state[f"last_clicked_coords_{lang_code}"]

    search_widget_key = f"map_search_box_{lang_code}"
    if lang_pending_search is not None:
        st.session_state[search_widget_key] = lang_pending_search
        st.session_state[f"pending_search_{lang_code}"] = None
    elif search_widget_key not in st.session_state:
        st.session_state[search_widget_key] = lang_map_focus

    f_col1, f_col2 = st.columns((2.0, 1.3))
    with f_col1:
        q = st.text_input(
            T["search_ph"],
            key=search_widget_key,
            placeholder=T["search_ph"],
            label_visibility="collapsed",
        )
    with f_col2:
        cat_options = ["all"] + list(CATEGORY_ORDER)
        cat_selected = st.selectbox(
            T["cat_filter"],
            options=cat_options,
            format_func=lambda c: T["cat_all"] if c == "all" else T["cats"].get(c, c),
            key=f"map_cat_select_{lang_code}",
            label_visibility="collapsed",
        )

    only_new = st.checkbox(T["only_new_lbl"], value=False, key=f"only_new_chk_{lang_code}")
    q_clean = decode_and_clean_text(q, 200, active_lang_code=lang_code).strip()
    if q_clean != st.session_state[f"map_focus_{lang_code}"]:
        st.session_state[f"map_focus_{lang_code}"] = q_clean
        st.session_state[f"active_map_site_{lang_code}"] = ""
        for _ck in CATEGORY_ORDER:
            st.session_state[f"cat_idx_{_ck}_{lang_code}"] = 0

    current_filter_sig = f"{q_clean}|{cat_selected}|{only_new}"
    if current_filter_sig != st.session_state[f"filter_sig_{lang_code}"]:
        st.session_state[f"filter_sig_{lang_code}"] = current_filter_sig
        st.session_state[f"active_map_site_{lang_code}"] = ""
        for _ck in CATEGORY_ORDER:
            st.session_state[f"cat_idx_{_ck}_{lang_code}"] = 0

    q_low = q_clean.lower()

    enriched_sites = []
    for idx_s, s in enumerate(FULL_KB):
        if cat_selected != "all" and s.get("category") != cat_selected:
            continue
        if only_new and str(s.get("date_added", "2026-01-01")) < "2026-06-01":
            continue

        raw_t = str(s.get("title") or "").strip()
        raw_f = str(s.get("fact") or "").strip()
        raw_src = str(s.get("sources") or "").strip()

        t_loc, f_loc, src_loc, tif_loc, tar_loc = localize_site_entry(
            raw_t,
            raw_f,
            raw_src,
            lang_code,
            T["name"],
            api_key,
            tifinagh_str=s.get("tifinagh", ""),
            tarifit_str=s.get("tarifit", ""),
            _key_sig=api_sig,
            allow_ai=bool(q_low),
        )
        t_disp = ensure_display_title(t_loc, site_dict=s, active_lang_code=lang_code, fallback_idx=idx_s + 1)
        f_disp = decode_and_clean_text(f_loc, 1500, active_lang_code=lang_code)
        src_disp = decode_and_clean_text(src_loc, 400, active_lang_code=lang_code)
        tif_disp = tif_loc if is_valid_tifinagh(tif_loc) else ""
        tar_disp = "" if lang_code == "ar" else clean_tarifit_value(tar_loc)

        searchable_blob = " ".join((
            raw_t, raw_f, raw_src,
            t_disp, f_disp, src_disp, tif_disp, tar_disp,
            str(s.get("img_query", "")),
        )).lower()

        if q_low and q_low not in searchable_blob:
            continue

        lat_v, lon_v = sanitize_coords(s.get("lat"), s.get("lon"))
        s_copy = dict(s)
        s_copy["title"] = t_disp
        s_copy["fact"] = f_disp
        s_copy["sources"] = src_disp
        s_copy["tifinagh"] = tif_disp
        s_copy["tarifit"] = tar_disp
        s_copy["lat"] = lat_v
        s_copy["lon"] = lon_v
        s_copy["loc_precision"] = normalize_precision(s.get("loc_precision"))
        enriched_sites.append(s_copy)

    if q_low and not enriched_sites:
        for idx_s, s in enumerate(FULL_KB):
            if cat_selected != "all" and s.get("category") != cat_selected:
                continue
            raw_t = str(s.get("title") or "").strip()
            raw_f = str(s.get("fact") or "").strip()
            raw_src = str(s.get("sources") or "").strip()
            t_loc, f_loc, src_loc, tif_loc, tar_loc = localize_site_entry(
                raw_t, raw_f, raw_src, lang_code, T["name"], api_key,
                tifinagh_str=s.get("tifinagh", ""), tarifit_str=s.get("tarifit", ""),
                _key_sig=api_sig, allow_ai=True,
            )
            t_disp = ensure_display_title(t_loc, site_dict=s, active_lang_code=lang_code, fallback_idx=idx_s + 1)
            f_disp = decode_and_clean_text(f_loc, 1500, active_lang_code=lang_code)
            src_disp = decode_and_clean_text(src_loc, 400, active_lang_code=lang_code)
            tif_disp = tif_loc if is_valid_tifinagh(tif_loc) else ""
            tar_disp = "" if lang_code == "ar" else clean_tarifit_value(tar_loc)
            if q_low in f"{t_disp} {f_disp} {src_disp}".lower():
                lat_v, lon_v = sanitize_coords(s.get("lat"), s.get("lon"))
                s_copy = dict(s)
                s_copy["title"] = t_disp
                s_copy["fact"] = f_disp
                s_copy["sources"] = src_disp
                s_copy["tifinagh"] = tif_disp
                s_copy["tarifit"] = tar_disp
                s_copy["lat"] = lat_v
                s_copy["lon"] = lon_v
                s_copy["loc_precision"] = normalize_precision(s.get("loc_precision"))
                enriched_sites.append(s_copy)

    m_col1, m_col2 = st.columns((1.5, 2.5))
    with m_col1:
        map_style = st.radio(
            T["map_layer"],
            options=["sat", "str"],
            format_func=lambda x: T["map_sat"] if x == "sat" else T["map_str"],
            horizontal=True,
            key=f"map_style_radio_{lang_code}",
        )
    with m_col2:
        exp_fmt = st.selectbox(
            T["export_lbl"],
            options=["JSON", "CSV", "TXT"],
            key=f"exp_fmt_select_{lang_code}",
        )
        exp_data, exp_mime, exp_fname = build_export_payload(enriched_sites, exp_fmt, doc_lang_code=lang_code)
        st.download_button(
            f"{T['export_lbl']} ({exp_fmt})",
            data=exp_data,
            file_name=exp_fname,
            mime=exp_mime,
            key=f"dl_exp_btn_{lang_code}_{exp_fmt}",
            use_container_width=True,
        )

    map_sites = spread_overlapping_markers(enriched_sites)
    mappable_sites = [x for x in map_sites if x.get("lat") is not None and x.get("lon") is not None]

    focus_site = None
    if lang_active_site:
        for ms in mappable_sites:
            if ms.get("title") == lang_active_site:
                focus_site = ms
                break
    if focus_site is None and q_low and mappable_sites:
        focus_site = mappable_sites[0]

    if focus_site is not None:
        center_lat, center_lon = focus_site["lat"], focus_site["lon"]
        zoom_lvl = 11
    elif mappable_sites:
        center_lat = sum(x["lat"] for x in mappable_sites) / len(mappable_sites)
        center_lon = sum(x["lon"] for x in mappable_sites) / len(mappable_sites)
        zoom_lvl = 6
    else:
        center_lat, center_lon = NEUTRAL_FALLBACK_LAT, NEUTRAL_FALLBACK_LON
        zoom_lvl = 6

    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_lvl, control_scale=True)
    if map_style == "sat":
        folium.TileLayer(
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery",
            name=T["map_sat"],
            overlay=False,
            control=True,
        ).add_to(m)
    else:
        folium.TileLayer("OpenStreetMap", name=T["map_str"], overlay=False, control=True).add_to(m)

    if lang_clicked_coords and isinstance(lang_clicked_coords, (list, tuple)) and len(lang_clicked_coords) == 2:
        c_lat_v, c_lon_v = sanitize_coords(lang_clicked_coords[0], lang_clicked_coords[1])
        if c_lat_v is not None and c_lon_v is not None:
            folium.CircleMarker(
                location=[c_lat_v, c_lon_v],
                radius=8,
                color="#dc2626",
                fill=True,
                fill_color="#ef4444",
                fill_opacity=0.85,
                popup=f"{c_lat_v:.5f}, {c_lon_v:.5f}",
            ).add_to(m)

    color_map = {"fortress": "red", "capital": "blue", "cave": "green", "zenata": "orange"}
    for ms in mappable_sites:
        is_sel = focus_site is not None and ms.get("title") == focus_site.get("title")
        p_label = T["prec_map"].get(ms.get("loc_precision", "local_area"), "")
        m_link = build_maps_link(ms.get("raw_lat", ms["lat"]), ms.get("raw_lon", ms["lon"]))
        link_lbl = {"fr": "Carte", "en": "Map", "ar": "الخريطة", "es": "Mapa", "nl": "Kaart", "de": "Karte"}.get(lang_code, "Map")
        popup_html = (
            f"<div dir='{content_dir}' style='text-align:{text_align_ref}; max-width:250px;'>"
            f"<b>{wrap_latin_spans(html.escape(ms['title']))}</b><br>"
            f"<small>{wrap_latin_spans(html.escape(p_label))}</small><br>"
            f"<span>{wrap_latin_spans(html.escape(_clean_truncate(ms['fact'], 180)))}</span>"
            + (f"<br><a href='{html.escape(m_link)}' target='_blank'>{link_lbl}</a>" if m_link else "")
            + "</div>"
        )
        folium.Marker(
            [ms["lat"], ms["lon"]],
            popup=folium.Popup(popup_html, max_width=270),
            tooltip=wrap_latin_spans(ms["title"]),
            icon=folium.Icon(
                color="purple" if is_sel else color_map.get(ms.get("category"), "darkblue"),
                icon="info-sign",
            ),
        ).add_to(m)

    map_out = st_folium(m, width=None, height=430, key=f"folium_map_{lang_code}_{map_style}")
    if isinstance(map_out, dict):
        last_clk = map_out.get("last_clicked")
        if isinstance(last_clk, dict) and last_clk.get("lat") is not None and last_clk.get("lng") is not None:
            clk_lat, clk_lon = sanitize_coords(last_clk.get("lat"), last_clk.get("lng"))
            if clk_lat is not None and clk_lon is not None:
                prev_clk = st.session_state[f"last_clicked_coords_{lang_code}"]
                if prev_clk != [round(clk_lat, 5), round(clk_lon, 5)]:
                    st.session_state[f"last_clicked_coords_{lang_code}"] = [round(clk_lat, 5), round(clk_lon, 5)]
                    st.rerun()

    if lang_clicked_coords and isinstance(lang_clicked_coords, (list, tuple)) and len(lang_clicked_coords) == 2:
        c_lat_d, c_lon_d = sanitize_coords(lang_clicked_coords[0], lang_clicked_coords[1])
        if c_lat_d is not None and c_lon_d is not None:
            coord_lbl = {"fr": "Coordonnées", "en": "Coordinates", "ar": "الإحداثيات", "es": "Coordenadas", "nl": "Coördinaten", "de": "Koordinaten"}.get(lang_code, "Coordinates")
            st.info(f"{coord_lbl}: {c_lat_d:.5f}, {c_lon_d:.5f}")

    used_img_urls = set()
    cats_to_render = list(CATEGORY_ORDER) if cat_selected == "all" else [cat_selected]

    for ck in cats_to_render:
        cat_sites = [x for x in enriched_sites if x.get("category") == ck]
        if not cat_sites:
            continue

        idx_key = f"cat_idx_{ck}_{lang_code}"
        cur_idx = st.session_state.get(idx_key, 0) % len(cat_sites)
        st.session_state[idx_key] = cur_idx
        cur_site = cat_sites[cur_idx]

        cat_label = T["cats"].get(ck, ck)
        st.markdown(
            f'<div class="cat-section-header" dir="{content_dir}">'
            f'<span>{wrap_latin_spans(html.escape(cat_label))}</span>'
            f'<span>{html.escape(T["site_of"].format(cur=cur_idx + 1, tot=len(cat_sites)))}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        p_col1, p_col2, p_col3 = st.columns((1.0, 2.0, 1.0))
        with p_col1:
            if st.button(T["prev_page"], key=f"prev_{ck}_{lang_code}", use_container_width=True):
                st.session_state[idx_key] = (cur_idx - 1) % len(cat_sites)
                st.session_state[f"active_map_site_{lang_code}"] = cat_sites[(cur_idx - 1) % len(cat_sites)]["title"]
                st.rerun()
        with p_col2:
            st.markdown(
                f"<div style='text-align:center; font-weight:700; padding-top:6px;'>{wrap_latin_spans(html.escape(cur_site['title']))}</div>",
                unsafe_allow_html=True,
            )
        with p_col3:
            if st.button(T["next_page"], key=f"next_{ck}_{lang_code}", use_container_width=True):
                st.session_state[idx_key] = (cur_idx + 1) % len(cat_sites)
                st.session_state[f"active_map_site_{lang_code}"] = cat_sites[(cur_idx + 1) % len(cat_sites)]["title"]
                st.rerun()

        detail_state_key = f"site_detail_open_{stable_key_id((ck, cur_site['title'], lang_code))}"
        if detail_state_key not in st.session_state:
            st.session_state[detail_state_key] = False
        is_detail_open = render_title_toggle(cur_site["title"], detail_state_key, badge_txt=cat_label)

        if is_detail_open:
            img_u = pick_unique_site_image(cur_site.get("img_query", ""), cur_site["title"], used_img_urls)
            if img_u:
                st.image(img_u, caption=cur_site["title"], use_container_width=True)

            meta_rows = []
            if cur_site.get("tifinagh") and lang_code != "ar":
                meta_rows.append((T["tif_lbl"], cur_site["tifinagh"]))
            if cur_site.get("tarifit") and lang_code != "ar":
                meta_rows.append((T["tarifit_lbl"], cur_site["tarifit"]))
            p_txt = T["prec_map"].get(cur_site.get("loc_precision", "local_area"), "")
            s_lat_v, s_lon_v = sanitize_coords(cur_site.get("lat"), cur_site.get("lon"))
            if s_lat_v is not None and s_lon_v is not None:
                meta_rows.append((T["loc_prec_lbl"], f"{p_txt} ({s_lat_v:.4f}, {s_lon_v:.4f})"))
            else:
                meta_rows.append((T["loc_prec_lbl"], T["unverified_coords_lbl"]))

            src_footer = f"{T['sources_lbl']}: {cur_site['sources']}" if cur_site.get("sources") else ""
            render_styled_card(
                title_txt=cur_site["title"],
                body_txt=cur_site["fact"],
                badge_txt=cat_label,
                footer_html=src_footer,
                border_color="#0284c7",
                meta_lines=meta_rows,
            )

            ac1, ac2, ac3 = st.columns((1.1, 1.1, 1.2))
            with ac1:
                render_ondemand_audio(f"{cur_site['title']}. {cur_site['fact']}", T["tts"], f"site_{ck}_{cur_idx}", T["audio_btn"])
            with ac2:
                render_share_key(
                    cur_site["title"],
                    subtitle_override=cur_site["fact"],
                    key_suffix=f"site_{ck}_{cur_idx}",
                    doc_body_override=f"{cur_site['title']}\n\n{cur_site['fact']}\n\n{src_footer}",
                    doc_lang_override=lang_code,
                )
            with ac3:
                m_url = build_maps_link(s_lat_v, s_lon_v)
                map_btn_lbl = {"fr": "Ouvrir dans la carte", "en": "Open in Map", "ar": "فتح في الخريطة", "es": "Abrir en el mapa", "nl": "Openen op kaart", "de": "In Karte öffnen"}.get(lang_code, "Open in Map")
                if m_url:
                    st.link_button(map_btn_lbl, url=m_url, use_container_width=True)

    if len(enriched_sites) >= 2:
        st.markdown("---")
        st.markdown(f"#### {wrap_latin_spans(sanitize_text(T['compare_title'], 140))}")
        site_titles_list = [x["title"] for x in enriched_sites]
        comp_c1, comp_c2 = st.columns(2)
        with comp_c1:
            s_a_title = st.selectbox("A", options=site_titles_list, index=0, key=f"comp_a_{lang_code}", label_visibility="collapsed")
        with comp_c2:
            s_b_title = st.selectbox("B", options=site_titles_list, index=min(1, len(site_titles_list) - 1), key=f"comp_b_{lang_code}", label_visibility="collapsed")
        site_a = next((x for x in enriched_sites if x["title"] == s_a_title), enriched_sites[0])
        site_b = next((x for x in enriched_sites if x["title"] == s_b_title), enriched_sites[-1])
        cc1, cc2 = st.columns(2)
        with cc1:
            render_styled_card(title_txt=site_a["title"], body_txt=site_a["fact"], badge_txt=T["cats"].get(site_a.get("category", ""), ""), border_color="#1d4ed8")
        with cc2:
            render_styled_card(title_txt=site_b["title"], body_txt=site_b["fact"], badge_txt=T["cats"].get(site_b.get("category", ""), ""), border_color="#0f766e")

elif section == T["nav"][1]:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    for m_idx, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(markdown_to_safe_html(msg["content"], lang_code), unsafe_allow_html=True)
            if msg["role"] == "assistant":
                render_ondemand_audio(msg["content"], T["tts"], f"chat_{m_idx}", T["audio_btn"])
                render_share_key(T["nav"][1], subtitle_override=msg["content"], key_suffix=f"chat_{m_idx}", doc_body_override=msg["content"], doc_lang_override=lang_code)

    prompt_txt = st.chat_input(T["chat_ph"])
    if prompt_txt:
        clean_p = decode_and_clean_text(prompt_txt, 2000, active_lang_code=lang_code)
        st.session_state.messages.append({"role": "user", "content": clean_p})
        with st.chat_message("user"):
            st.markdown(markdown_to_safe_html(clean_p, lang_code), unsafe_allow_html=True)
        if not api_key:
            st.error(T["api_missing"])
        else:
            with st.spinner(T["loading_lbl"]):
                reply, err_detail = ask_gemini(
                    f"You are an academic historian and archaeologist specializing in Greater Rif (from east of Oran via south of Fez and Meknes to the Atlantic), Amejjaou, Mauri kingdoms, and Amazigh heritage. "
                    f"Write your entire answer strictly and exclusively in {T['name']} ({lang_code}), using clean headings and bullet points.\n\nQuestion: {clean_p}",
                    api_key,
                    return_error=True,
                )
            if reply:
                clean_reply = decode_and_clean_text(reply, 16000, active_lang_code=lang_code)
                st.session_state.messages.append({"role": "assistant", "content": clean_reply})
                st.rerun()
            else:
                st.error(f"{T['req_error']} ({err_detail or 'API error'})")

elif section == T["nav"][2]:
    claim_txt = st.text_area(T["audit_label"], height=110, key=f"audit_ta_{lang_code}")
    if st.button(T["audit_btn"], key=f"audit_run_btn_{lang_code}") and claim_txt.strip():
        if not api_key:
            st.error(T["api_missing"])
        else:
            with st.spinner(T["loading_lbl"]):
                res, err_detail = ask_gemini(
                    f"Audit the following claim for historical, archaeological, or toponymic distortions regarding Greater Rif, Amejjaou, the Mauri, and Amazigh heritage. "
                    f"Write the entire response strictly and exclusively in {T['name']} ({lang_code}).\n\nClaim:\n{decode_and_clean_text(claim_txt, 4000, active_lang_code=lang_code)}",
                    api_key,
                    return_error=True,
                )
            if res:
                st.session_state[f"last_audit_txt_{lang_code}"] = decode_and_clean_text(res, 16000, active_lang_code=lang_code)
            else:
                st.error(f"{T['req_error']} ({err_detail or 'API error'})")

    audit_saved = st.session_state.get(f"last_audit_txt_{lang_code}", "")
    if audit_saved:
        render_styled_card(title_txt=T["nav"][2], body_txt=audit_saved, badge_txt=T["name"], border_color="#dc2626")
        render_ondemand_audio(audit_saved, T["tts"], "audit_out", T["audio_btn"])
        render_document_download(T["nav"][2], audit_saved, doc_lang_code=lang_code, base_filename="audit_report", key_prefix="audit_dl")
        render_share_key(T["nav"][2], subtitle_override=audit_saved, key_suffix="audit_out", doc_body_override=audit_saved, doc_lang_override=lang_code)

elif section == T["nav"][3]:
    d_type = st.selectbox("Type", options=list(T["dossier_types"]), key=f"dos_type_{lang_code}")
    d_lang = st.selectbox("Target", options=list(T["dossier_langs"]), key=f"dos_lang_{lang_code}")
    d_topic = st.text_input("Topic", value=T["hero"], key=f"dos_topic_{lang_code}")
    if st.button(T["nav"][3], key=f"dos_gen_btn_{lang_code}"):
        if not api_key:
            st.error(T["api_missing"])
        else:
            with st.spinner(T["loading_lbl"]):
                out_d, err_detail = ask_gemini(
                    f"Draft an institutional dossier ({d_type}) on '{decode_and_clean_text(d_topic, 300)}' "
                    f"strictly and exclusively in {d_lang} (matching interface language {T['name']}). "
                    f"Use clear headings and structured sections without mixing languages.",
                    api_key,
                    return_error=True,
                )
            if out_d:
                st.session_state[f"last_dossier_title_{lang_code}"] = f"{d_type} — {decode_and_clean_text(d_topic, 160)}"
                st.session_state[f"last_dossier_body_{lang_code}"] = decode_and_clean_text(out_d, 24000, active_lang_code=lang_code)
            else:
                st.error(f"{T['req_error']} ({err_detail or 'API error'})")

    d_body = st.session_state.get(f"last_dossier_body_{lang_code}", "")
    d_title = st.session_state.get(f"last_dossier_title_{lang_code}", T["nav"][3])
    if d_body:
        render_styled_card(title_txt=d_title, body_txt=d_body, badge_txt=d_lang, border_color="#1e3a8a")
        render_ondemand_audio(d_body, T["tts"], "dossier_out", T["audio_btn"])
        render_document_download(d_title, d_body, doc_lang_code=lang_code, base_filename="unesco_un_dossier", key_prefix="dos_dl")
        render_share_key(d_title, subtitle_override=d_body, key_suffix="dossier_out", doc_body_override=d_body, doc_lang_override=lang_code)

elif section == T["nav"][4]:
    doc_topic = st.text_input("Topic", value=T["s3_d"], key=f"doc_topic_{lang_code}")
    doc_dur = st.selectbox("Duration", options=list(T["durations"]), key=f"doc_dur_{lang_code}")
    if st.button(T["nav"][4], key=f"doc_gen_btn_{lang_code}"):
        if not api_key:
            st.error(T["api_missing"])
        else:
            with st.spinner(T["loading_lbl"]):
                scr, err_detail = ask_gemini(
                    f"Write a documentary narration script ({doc_dur}) on '{decode_and_clean_text(doc_topic, 260)}' "
                    f"covering Greater Rif, Amejjaou, and Mauri heritage, strictly and exclusively in {T['name']} ({lang_code}).",
                    api_key,
                    return_error=True,
                )
            if scr:
                st.session_state[f"last_doc_title_{lang_code}"] = f"{T['nav'][4]} — {decode_and_clean_text(doc_topic, 160)}"
                st.session_state[f"last_doc_script_{lang_code}"] = decode_and_clean_text(scr, 20000, active_lang_code=lang_code)
            else:
                st.error(f"{T['req_error']} ({err_detail or 'API error'})")

    scr_out = st.session_state.get(f"last_doc_script_{lang_code}", "")
    scr_title = st.session_state.get(f"last_doc_title_{lang_code}", T["nav"][4])
    if scr_out:
        render_styled_card(title_txt=scr_title, body_txt=scr_out, badge_txt=doc_dur, border_color="#0f766e")
        render_ondemand_audio(scr_out, T["tts"], "doc_script_out", T["audio_btn"])
        render_document_download(scr_title, scr_out, doc_lang_code=lang_code, base_filename="documentary_script", key_prefix="doc_dl")
        render_share_key(scr_title, subtitle_override=scr_out, key_suffix="doc_script_out", doc_body_override=scr_out, doc_lang_override=lang_code)

elif section == T["nav"][5]:
    if lang_code == "ar":
        active_myths = AR_MYTH_BUSTERS
    elif lang_code == "fr":
        active_myths = FR_MYTH_BUSTERS
    elif lang_code == "en":
        active_myths = MYTH_BUSTERS
    else:
        active_myths = [
            {
                "myth": translate_ui_block(m["myth"], lang_code, T["name"], api_key, _key_sig=api_sig),
                "fact": translate_ui_block(m["fact"], lang_code, T["name"], api_key, _key_sig=api_sig),
                "sources": translate_ui_block(m["sources"], lang_code, T["name"], api_key, _key_sig=api_sig),
            }
            for m in MYTH_BUSTERS
        ]

    for m_i, mb in enumerate(active_myths):
        m_toggle_key = f"myth_open_{m_i}_{lang_code}"
        if m_toggle_key not in st.session_state:
            st.session_state[m_toggle_key] = False
        is_m_open = render_title_toggle(mb["myth"], m_toggle_key, badge_txt=T["myth_lbl"])
        if is_m_open:
            render_styled_card(
                title_txt=mb["myth"],
                body_txt=mb["fact"],
                badge_txt=T["fact_lbl"],
                footer_html=f"{T['sources_lbl']}: {mb['sources']}",
                border_color="#dc2626",
            )
            render_ondemand_audio(f"{mb['myth']}. {mb['fact']}", T["tts"], f"myth_{m_i}", T["audio_btn"])
            render_share_key(mb["myth"], subtitle_override=mb["fact"], key_suffix=f"myth_{m_i}", doc_body_override=f"{mb['myth']}\n\n{mb['fact']}\n\n{mb['sources']}", doc_lang_override=lang_code)

elif section == T["nav"][6]:
    if lang_code == "ar":
        active_cites = AR_ACADEMIC_CITATIONS
    elif lang_code == "fr":
        active_cites = FR_ACADEMIC_CITATIONS
    elif lang_code == "en":
        active_cites = ACADEMIC_CITATIONS
    else:
        active_cites = [
            {
                "topic": translate_ui_block(c_item["topic"], lang_code, T["name"], api_key, _key_sig=api_sig),
                "apa": c_item["apa"],
                "bibtex": c_item["bibtex"],
            }
            for c_item in ACADEMIC_CITATIONS
        ]

    for c_i, cit in enumerate(active_cites):
        c_toggle_key = f"cit_open_{c_i}_{lang_code}"
        if c_toggle_key not in st.session_state:
            st.session_state[c_toggle_key] = False
        is_c_open = render_title_toggle(cit["topic"], c_toggle_key, badge_txt="APA / BibTeX")
        if is_c_open:
            render_styled_card(title_txt=cit["topic"], body_txt=cit["apa"], badge_txt="APA", border_color="#1d4ed8")
            st.code(cit["bibtex"], language="bibtex")
            render_share_key(cit["topic"], subtitle_override=cit["apa"], key_suffix=f"cit_{c_i}", doc_body_override=f"{cit['topic']}\n\n{cit['apa']}\n\n{cit['bibtex']}", doc_lang_override=lang_code)

    st.markdown("---")
    site_titles_for_cite = [
        ensure_display_title(x.get("title"), site_dict=x, active_lang_code=lang_code, fallback_idx=i_s + 1)
        for i_s, x in enumerate(FULL_KB)
    ]
    sel_cite_site = st.selectbox(T["cite_site_btn"], options=site_titles_for_cite, key=f"cite_site_sel_{lang_code}")
    if st.button(T["cite_site_btn"], key=f"cite_site_run_{lang_code}"):
        chosen_s = next((x for i_s, x in enumerate(FULL_KB) if ensure_display_title(x.get("title"), site_dict=x, active_lang_code=lang_code, fallback_idx=i_s + 1) == sel_cite_site), FULL_KB[0])
        if api_key:
            with st.spinner(T["loading_lbl"]):
                c_res = ask_gemini(
                    f"Generate an academic APA citation and brief archival note strictly and exclusively in {T['name']} ({lang_code}) "
                    f"for this documented heritage entry:\nTitle: {chosen_s.get('title','')}\nFact: {chosen_s.get('fact','')}\nSources: {chosen_s.get('sources','')}",
                    api_key,
                )
            if c_res:
                st.session_state[f"custom_site_cite_{lang_code}"] = decode_and_clean_text(c_res, 4000, active_lang_code=lang_code)
    custom_c = st.session_state.get(f"custom_site_cite_{lang_code}", "")
    if custom_c:
        render_styled_card(title_txt=sel_cite_site, body_txt=custom_c, badge_txt="APA", border_color="#0f766e")

elif section == T["nav"][7]:
    q_key = f"quiz_item_{lang_code}"
    if q_key not in st.session_state and api_key:
        q_raw = ask_gemini(
            f"Create one multiple-choice heritage question with 4 options ('A) ...', 'B) ...', 'C) ...', 'D) ...') "
            f"about Greater Rif, Amejjaou, Mauri kingdoms, or Amazigh history strictly and exclusively in {T['name']} ({lang_code}). "
            f"Return ONLY valid JSON: {{\"question\": \"...\", \"options\": [\"...\", \"...\", \"...\", \"...\"], \"answer\": \"...\", \"explanation\": \"...\"}}.",
            api_key,
        )
        parsed_q = parse_json_loose(q_raw)
        if parsed_q and isinstance(parsed_q.get("options"), list) and len(parsed_q["options"]) >= 2:
            st.session_state[q_key] = parsed_q

    if st.button(T["quiz_gen_btn"], key=f"quiz_new_btn_{lang_code}"):
        if not api_key:
            st.error(T["api_missing"])
        else:
            with st.spinner(T["loading_lbl"]):
                q_raw = ask_gemini(
                    f"Create one multiple-choice heritage question with 4 options ('A) ...', 'B) ...', 'C) ...', 'D) ...') "
                    f"about Greater Rif, Amejjaou, Mauri kingdoms, or Amazigh history strictly and exclusively in {T['name']} ({lang_code}). "
                    f"Return ONLY valid JSON: {{\"question\": \"...\", \"options\": [\"...\", \"...\", \"...\", \"...\"], \"answer\": \"...\", \"explanation\": \"...\"}}.",
                    api_key,
                )
            parsed_q = parse_json_loose(q_raw)
            if parsed_q and isinstance(parsed_q.get("options"), list) and len(parsed_q["options"]) >= 2:
                st.session_state[q_key] = parsed_q
                st.rerun()
            else:
                st.warning(T["req_error"])

    cur_q = st.session_state.get(q_key)
    if isinstance(cur_q, dict) and cur_q.get("question"):
        q_txt = decode_and_clean_text(str(cur_q["question"]), 600, active_lang_code=lang_code)
        opts_list = [decode_and_clean_text(str(o), 300, active_lang_code=lang_code) for o in cur_q.get("options", [])]
        ans_txt = decode_and_clean_text(str(cur_q.get("answer", "")), 300, active_lang_code=lang_code)
        exp_txt = decode_and_clean_text(str(cur_q.get("explanation", "")), 1200, active_lang_code=lang_code)

        render_styled_card(title_txt=q_txt, badge_txt=T["nav"][7], border_color="#1d4ed8")
        chosen_opt = st.radio(T["quiz_opt_lbl"], options=opts_list, key=f"quiz_choice_{lang_code}")
        if st.button(T["quiz_verify_btn"], key=f"quiz_chk_btn_{lang_code}"):
            is_ok = _norm_answer(chosen_opt) == _norm_answer(ans_txt) or (
                _norm_answer(ans_txt) and _norm_answer(ans_txt) in _norm_answer(chosen_opt)
            )
            verdict_ok = {"fr": "Réponse exacte", "en": "Correct answer", "ar": "إجابة صحيحة", "es": "Respuesta correcta", "nl": "Juist antwoord", "de": "Richtige Antwort"}.get(lang_code, "Correct answer")
            verdict_no = {"fr": "Réponse à revoir", "en": "Review answer", "ar": "إجابة تحتاج مراجعة", "es": "Respuesta a revisar", "nl": "Antwoord herzien", "de": "Antwort prüfen"}.get(lang_code, "Review answer")
            render_styled_card(
                title_txt=verdict_ok if is_ok else verdict_no,
                body_txt=f"{ans_txt}\n\n{exp_txt}",
                badge_txt=T["fact_lbl"],
                border_color="#15803d" if is_ok else "#dc2626",
            )

elif section == T["nav"][8]:
    if lang_code == "ar":
        active_tl = AR_COSMIC_TIMELINE
    elif lang_code == "fr":
        active_tl = FR_COSMIC_TIMELINE
    elif lang_code == "en":
        active_tl = COSMIC_TIMELINE
    else:
        active_tl = [
            {
                "era": translate_ui_block(ev["era"], lang_code, T["name"], api_key, _key_sig=api_sig),
                "title": translate_ui_block(ev["title"], lang_code, T["name"], api_key, _key_sig=api_sig),
                "detail": translate_ui_block(ev["detail"], lang_code, T["name"], api_key, _key_sig=api_sig),
            }
            for ev in COSMIC_TIMELINE
        ]

    for t_i, ev in enumerate(active_tl):
        t_toggle_key = f"tl_open_{t_i}_{lang_code}"
        if t_toggle_key not in st.session_state:
            st.session_state[t_toggle_key] = False
        is_t_open = render_title_toggle(ev["title"], t_toggle_key, badge_txt=ev["era"])
        if is_t_open:
            render_styled_card(title_txt=ev["title"], body_txt=ev["detail"], badge_txt=ev["era"], border_color="#0f766e")
            render_ondemand_audio(f"{ev['era']}. {ev['title']}. {ev['detail']}", T["tts"], f"tl_{t_i}", T["audio_btn"])
            render_share_key(ev["title"], subtitle_override=ev["detail"], key_suffix=f"tl_{t_i}", doc_body_override=f"{ev['era']} — {ev['title']}\n\n{ev['detail']}", doc_lang_override=lang_code)

elif section == T["nav"][9]:
    today_str = datetime.now().strftime("%Y-%m-%d")
    if st.button(T["refresh_lbl"], key=f"ref_brief_btn_{lang_code}"):
        st.session_state[f"brief_refresh_nonce_{lang_code}"] = int(st.session_state.get(f"brief_refresh_nonce_{lang_code}", 0)) + 1
        st.rerun()

    brief_nonce = int(st.session_state.get(f"brief_refresh_nonce_{lang_code}", 0))
    brief_txt = generate_daily_briefing(
        today_str, lang_code, T["name"], api_key, _key_sig=api_sig, _refresh_nonce=brief_nonce
    )
    if brief_txt:
        render_styled_card(title_txt=f"{T['nav'][9]} ({today_str})", body_txt=brief_txt, badge_txt=T["name"], border_color="#0284c7")
        render_ondemand_audio(brief_txt, T["tts"], "daily_brief", T["audio_btn"])
        render_document_download(f"{T['nav'][9]} ({today_str})", brief_txt, doc_lang_code=lang_code, base_filename="daily_briefing", key_prefix="brief_dl")
        render_share_key(f"{T['nav'][9]} ({today_str})", subtitle_override=brief_txt, key_suffix="daily_brief", doc_body_override=brief_txt, doc_lang_override=lang_code)
    else:
        st.info(T["api_missing"] if not api_key else T["req_error"])

    st.markdown("---")
    tr_src = st.text_area(T["tr_ph"], key=f"tr_src_{lang_code}", height=90)
    tr_target_code = st.selectbox(
        T["lang_lbl"],
        options=list(UI.keys()),
        format_func=lambda k: UI[k]["name"],
        index=0,
        key=f"tr_target_sel_{lang_code}",
    )
    if st.button(T["tr_btn"], key=f"tr_run_btn_{lang_code}") and tr_src.strip():
        tr_target_name = UI[tr_target_code]["name"]
        if api_key:
            with st.spinner(T["loading_lbl"]):
                out_tr = translate_ui_block(tr_src, tr_target_code, tr_target_name, api_key, _key_sig=api_sig)
        else:
            out_tr = decode_and_clean_text(tr_src, 4000, active_lang_code=tr_target_code)
        tif_tr = latin_to_tifinagh(tifinagh_to_latin(out_tr) or out_tr)
        render_styled_card(
            title_txt=tr_target_name,
            body_txt=out_tr,
            badge_txt=T["tr_btn"],
            meta_lines=[(T["tif_lbl"], tif_tr)] if tr_target_code != "ar" and is_valid_tifinagh(tif_tr) else None,
            border_color="#1e3a8a",
        )

elif section == T["nav"][10]:
    st.caption(persist_label)
    if not AUTONOMOUS_ENGINE_AVAILABLE:
        st.warning(f"Autonomous engine fallback active ({AUTONOMOUS_ENGINE_ERR})")

    topic_in = st.text_input(
        T["adm_topic_lbl"],
        value=f"Greater Rif, Amejjaou, Mauri kingdoms & Amazigh heritage ({T['name']})",
        key=f"adm_topic_{lang_code}",
    )
    ac1, ac2 = st.columns(2)
    with ac1:
        cnt_in = st.number_input(T["adm_count_lbl"], min_value=1, max_value=5, value=2, key=f"adm_cnt_{lang_code}")
    with ac2:
        mins_in = st.number_input(T["adm_mins_lbl"], min_value=5, max_value=240, value=30, key=f"adm_mins_{lang_code}")

    auto_pub_in = st.checkbox(T["adm_auto_lbl"], value=True, key=f"adm_auto_{lang_code}")
    cycle_on = st.checkbox(T["adm_cycle_lbl"], value=st.session_state.auto_cycle_active, key=f"adm_cycle_{lang_code}")
    st.session_state.auto_cycle_active = cycle_on
    st.session_state.auto_cycle_minutes = int(mins_in)

    if st.button(T["adm_run_lbl"], key=f"adm_run_btn_{lang_code}"):
        if not api_key:
            st.error(T["api_missing"])
        else:
            with st.spinner(T["loading_lbl"]):
                n_saved, s_mode, gen_list = run_knowledge_cycle(
                    topic_in, int(cnt_in), auto_pub_in, lang_code, T["name"], f"{site_url}/?lang={lang_code}", FULL_KB, api_key
                )
            st.success(f"{T['added_prefix']}: {n_saved} ({s_mode})")
            if gen_list:
                st.rerun()

    pack_key = f"last_publish_pack_{lang_code}"
    if st.session_state.get(pack_key):
        pack_txt = decode_and_clean_text(st.session_state[pack_key], 32000, active_lang_code=lang_code)
        render_styled_card(title_txt=T["nav"][10], body_txt=pack_txt, badge_txt=T["name"], border_color="#0f766e")
        render_document_download(T["nav"][10], pack_txt, doc_lang_code=lang_code, base_filename="autonomous_publish_pack", key_prefix="adm_pack_dl")

    pending_q = load_json_list(PENDING_FILE, get_secret)
    if pending_q:
        st.markdown("---")
        for p_idx, p_item in enumerate(list(pending_q)):
            p_uid = _pending_item_uid(p_item, p_idx)
            p_title = ensure_display_title(p_item.get("title"), site_dict=p_item, active_lang_code=lang_code, fallback_idx=p_idx + 1)
            tag_lbl = T["upd_tag_prefix"] if p_item.get("action") == "update" else T["new_tag"]
            render_styled_card(title_txt=p_title, body_txt=str(p_item.get("fact", "")), badge_txt=tag_lbl, border_color="#d97706")
            bc1, bc2 = st.columns(2)
            with bc1:
                if st.button(T["approve_btn"], key=f"app_{p_uid}_{p_idx}_{lang_code}"):
                    apply_approved_entry_to_archive(p_item, get_secret)
                    rem = [x for j, x in enumerate(pending_q) if _pending_item_uid(x, j) != p_uid]
                    save_json_list(PENDING_FILE, rem, "Approve pending item", get_secret)
                    st.rerun()
            with bc2:
                if st.button(T["discard_btn"], key=f"dis_{p_uid}_{p_idx}_{lang_code}"):
                    rem = [x for j, x in enumerate(pending_q) if _pending_item_uid(x, j) != p_uid]
                    save_json_list(PENDING_FILE, rem, "Discard pending item", get_secret)
                    st.rerun()

    logs = load_publish_log_safe()
    if logs:
        st.markdown("---")
        for l_idx, lg in enumerate(reversed(logs[-8:])):
            lg_title = ensure_display_title(lg.get("title"), site_dict=lg, active_lang_code=lang_code, fallback_idx=l_idx + 1)
            lg_pack = localize_publish_pack(str(lg.get("pack", "")), lang_code, T["name"], api_key, _key_sig=api_sig)
            render_styled_card(
                title_txt=lg_title,
                body_txt=lg_pack,
                badge_txt=str(lg.get("timestamp", "")),
                border_color="#475569",
            )
    else:
        st.caption(T["no_logs"])

elif section == T["nav"][11]:
    sc_col1, sc_col2, sc_col3 = st.columns((2.0, 1.0, 1.0))
    with sc_col1:
        sel_sec_idx = st.selectbox(
            "Sector",
            options=list(range(len(RIF_SURVEY_SECTORS))),
            format_func=lambda i: get_sector_label(RIF_SURVEY_SECTORS[i], lang_code),
            index=int(st.session_state.sat_sector_cursor) % len(RIF_SURVEY_SECTORS),
            key=f"sat_sec_sel_{lang_code}",
        )
    with sc_col2:
        n_cands_in = st.number_input(T["adm_count_lbl"], min_value=1, max_value=4, value=2, key=f"sat_cnt_{lang_code}")
    with sc_col3:
        sat_mins_in = st.number_input(T["adm_mins_lbl"], min_value=5, max_value=240, value=20, key=f"sat_mins_{lang_code}")

    sat_auto_on = st.checkbox(T["adm_cycle_lbl"], value=st.session_state.sat_auto_scan_active, key=f"sat_auto_chk_{lang_code}")
    st.session_state.sat_auto_scan_active = sat_auto_on
    st.session_state.sat_scan_interval_mins = int(sat_mins_in)

    if st.button(T["nav"][11], key=f"sat_run_btn_{lang_code}"):
        with st.spinner(T["loading_lbl"]):
            created_list, s_mode = run_rif_satellite_scan(
                sector_index=int(sel_sec_idx),
                candidates_per_scan=int(n_cands_in),
                gemini_key=api_key,
                out_lang_code=lang_code,
                promote_to_pending=False,
                auto_publish_to_map=True,
                kb_list=FULL_KB,
            )
        st.session_state.sat_sector_cursor = (int(sel_sec_idx) + 1) % len(RIF_SURVEY_SECTORS)
        if created_list:
            st.success(f"{T['added_prefix']}: {len(created_list)} ({s_mode})")
            st.rerun()
        else:
            st.info(T["no_new_items"])

    all_sat_scans = load_json_list(SAT_SURVEY_FILE, get_secret)
    scoped_sat = filter_entries_for_lang(all_sat_scans, lang_code)
    for s_i, sc_item in enumerate(reversed(scoped_sat[-12:])):
        sc_title = ensure_display_title(sc_item.get("title"), site_dict=sc_item, active_lang_code=lang_code, fallback_idx=s_i + 1)
        sc_fact = decode_and_clean_text(str(sc_item.get("fact", "")), 1400, active_lang_code=lang_code)
        sc_meta = []
        if sc_item.get("lat") is not None and sc_item.get("lon") is not None:
            coord_lbl = {"fr": "Coordonnées", "en": "Coordinates", "ar": "الإحداثيات", "es": "Coordenadas", "nl": "Coördinaten", "de": "Koordinaten"}.get(lang_code, "Coordinates")
            sc_meta.append((coord_lbl, f"{float(sc_item['lat']):.5f}, {float(sc_item['lon']):.5f}"))
        render_styled_card(
            title_txt=sc_title,
            body_txt=sc_fact,
            badge_txt=str(sc_item.get("scanned_at", sc_item.get("date_added", ""))),
            footer_html=f"{T['sources_lbl']}: {sc_item.get('sources', '')}",
            meta_lines=sc_meta,
            border_color="#0f766e",
        )
        render_share_key(sc_title, subtitle_override=sc_fact, key_suffix=f"sat_{s_i}", doc_body_override=f"{sc_title}\n\n{sc_fact}", doc_lang_override=lang_code)

st.markdown('<div class="site-footer-box" dir="' + content_dir + '">', unsafe_allow_html=True)
fc1, fc2, fc3 = st.columns((1.6, 1.4, 1.0))
with fc1:
    st.caption(wrap_latin_spans(sanitize_text(T["hero"], 180)))
    st.caption(wrap_latin_spans(sanitize_text(persist_label, 120)))
with fc2:
    nl_email = st.text_input(T["nl_ph"], key=f"nl_input_{lang_code}", placeholder=T["nl_ph"], label_visibility="collapsed")
    if st.button(T["nl_btn"], key=f"nl_btn_{lang_code}", use_container_width=True):
        ok_sub, code_sub, _ = save_newsletter_subscriber(nl_email, lang_code)
        if not ok_sub:
            st.warning(T["invalid_email"])
        elif code_sub == "exists":
            st.info(T["exists_email"])
        else:
            st.success(T["sub_ok"])
with fc3:
    st.link_button(T["support_btn"], url=gumroad_link, use_container_width=True)
st.markdown("</div>", unsafe_allow_html=True)
