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
    page_title="Portail Mondial du Rif & de l'Identité Amazighe",
    page_icon="ⵣ",
    layout="wide",
)

LANG_PIPELINE_VERSION = "v53_complete_title_and_lang_fix"
NEUTRAL_FALLBACK_LAT = 35.1681
NEUTRAL_FALLBACK_LON = -2.9335

RIF_SURVEY_SECTORS = (
    {"id": "amejjaou_coast", "name_ar": "ساحل أمجاو وإفري أودادان (آيت سعيد)", "name_en": "Amejjaou & Ifri Oudadane Coast", "name_fr": "Côte d'Amejjaou et Ifri Oudadane", "lat": 35.0665, "lon": -3.4920, "span": 0.045},
    {"id": "oued_kert_basin", "name_ar": "حوض واد كرت والمدافن الصخرية", "name_en": "Oued Kert Basin & Tumuli Zone", "name_fr": "Bassin de l'Oued Kert et zone des tumulus", "lat": 35.1450, "lon": -3.5450, "span": 0.055},
    {"id": "afsou_ifri_nammar", "name_ar": "هضبة أفسو ومحيط إفري ن عمار", "name_en": "Afsou & Ifri n'Ammar Plateau", "name_fr": "Plateau d'Afsou et environs d'Ifri n'Ammar", "lat": 34.8750, "lon": -3.6450, "span": 0.050},
    {"id": "nekor_ajdir", "name_ar": "سهل ومرتفعات نكور وأجدير", "name_en": "Nekor Valley & Ajdir Highlands", "name_fr": "Vallée du Nekor et hauteurs d'Ajdir", "lat": 35.1750, "lon": -3.8550, "span": 0.055},
    {"id": "gourougou_tazuda", "name_ar": "كتلة غوروغو وتازودا ومحيطها", "name_en": "Gourougou & Tazuda Massif", "name_fr": "Massif du Gourougou et Tazuda", "lat": 35.2450, "lon": -2.9850, "span": 0.050},
    {"id": "beni_bouayach_targuist", "name_ar": "مرتفعات الريف الأوسط والممرات الجبلية", "name_en": "Central Rif Mountain Corridors", "name_fr": "Couloirs montagneux du Rif central", "lat": 34.9600, "lon": -3.9200, "span": 0.060},
    {"id": "east_oran_trara", "name_ar": "الامتداد الشرقي شرق وهران وترارة", "name_en": "Eastern Arc East of Oran & Trara", "name_fr": "Arc oriental à l'est d'Oran et Trara", "lat": 35.6900, "lon": -0.6300, "span": 0.140},
    {"id": "south_fes_meknes", "name_ar": "الامتداد الجنوبي جنوب فاس ومكناس", "name_en": "Southern Arc South of Fez & Meknes", "name_fr": "Arc méridional au sud de Fès et de Meknès", "lat": 33.7800, "lon": -5.3200, "span": 0.140},
    {"id": "atlantic_rif_lixus", "name_ar": "الواجهة الأطلسية ليكسوس والعرائش", "name_en": "Atlantic Rim Lixus & Larache", "name_fr": "Façade atlantique de Lixus et Larache", "lat": 35.1997, "lon": -6.1106, "span": 0.080},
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
    if lang_c == "zgh":
        return transliterate_latin_runs_to_tifinagh(sec_dict.get("name_fr") or sec_dict.get("name_en") or "")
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
        "api_missing": "ⴰⵎⴰⴹⴰⵍ ⵓⵔ ⵉⵍⵍⵉ ⴰⵔ ⴷⴰⵖ (GEMINI_API_KEY).",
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

FR_ENGLISH_LEAKS = (
    (r"\bGoogle Maps\b", "Carte géographique"),
    (r"\bSatellite Scenes\b", "Scènes satellitaires"),
    (r"\bSpatial Proximity\b", "Proximité spatiale"),
    (r"\bElevation & Slope\b", "Altitude et pente"),
    (r"\bCoordinates\b", "Coordonnées"),
    (r"\bCandidate\b", "Candidat"),
    (r"\bNo satellite scan run yet for this language\.\s*Click\s*['\"]?Run Satellite Scan Now['\"]?\s*to start\.?", "Aucun scan satellitaire n'a encore été effectué. Cliquez sur « Lancer le scan satellitaire » pour démarrer."),
    (r"\bNo publication log available yet\.?", "Aucun journal de publication disponible pour le moment."),
    (r"\bNo new items generated yet\.?", "Aucun nouvel élément généré pour le moment."),
    (r"\bAdded\b", "Ajouté"),
    (r"\bNew topic\b", "Nouveau sujet"),
    (r"\bProposed update for published topic\b", "Mise à jour proposée pour un sujet publié"),
    (r"\bApprove & Publish\b", "Approuver et publier"),
    (r"\bDiscard\b", "Supprimer"),
    (r"\bSources\b", "Sources"),
    (r"\bTarifit\b", "Tarifit"),
    (r"\bTifinagh\b", "Tifinagh"),
    (r"\bLatin\b", "Latin"),
    (r"\bArchive\b", "Archive"),
    (r"\bDocument\b", "Document"),
    (r"\bLog\b", "Journal"),
    (r"\bDEM Unavailable\b", "Modèle d'élévation indisponible"),
    (r"\bOpen-Elevation DEM\b", "Modèle d'élévation Open-Elevation"),
    (r"\bOpen-Meteo DEM\b", "Modèle d'élévation Open-Meteo"),
    (r"\bEarth Search STAC\b", "Catalogue satellitaire STAC"),
    (r"\bSentinel-2\b", "Sentinel-2"),
    (r"\bSentinel-1 SAR\b", "Radar Sentinel-1"),
    (r"\bLandsat\b", "Landsat"),
    (r"\bINSAP\b", "INSAP"),
)

_EN_MARKERS = {
    "the", "and", "of", "in", "to", "for", "with", "from", "by", "on", "at",
    "was", "were", "is", "are", "ancient", "caves", "coast", "mountains",
    "ruins", "fortress", "heartland", "kingdoms", "continuity", "sources",
    "historical", "royal", "capital", "corridor", "estuary", "tumuli",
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
        for pat, rep in FR_ENGLISH_LEAKS:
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
            if bucket in ("latin", "neutral"):
                out.append(item)
        elif target_lang_code in ("fr", "es", "nl", "de"):
            if bucket in ("latin", "neutral") and not _looks_like_untranslated_english(combined_txt):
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
    return False, "Mode de sauvegarde locale activé"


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
        if active_lang_code == "fr" and txt and _looks_like_untranslated_english(txt):
            txt = ""
        if txt:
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
        return f"Site documenté ({lat_v:.4f}, {lon_v:.4f})"

    if active_lang_code == "ar":
        return f"موقع رقم {fallback_idx}"
    if active_lang_code == "en":
        return f"Site #{fallback_idx}"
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
    if out_lang_code == "ar":
        base_title = f"مؤشر رصد فضائي وطبوغرافي — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
    elif out_lang_code == "fr":
        base_title = f"Indice satellitaire et topographique — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"
    else:
        base_title = f"Satellite & Topographic Candidate — {sec_label} ({cand_lat:.4f}, {cand_lon:.4f})"

    elev_s = f"{metrics['center_elev_m']} m" if metrics.get("center_elev_m") is not None else ("N/D" if out_lang_code == "fr" else "N/A")
    rel_s = f"{metrics['relief_delta_m']} m" if metrics.get("relief_delta_m") is not None else ("N/D" if out_lang_code == "fr" else "N/A")
    slp_s = f"{metrics['slope_deg']}°" if metrics.get("slope_deg") is not None else ("N/D" if out_lang_code == "fr" else "N/A")
    s2_c = stac_info.get("sentinel2_scenes", 0)
    s1_c = stac_info.get("sentinel1_sar_scenes", 0)
    l8_c = stac_info.get("landsat_scenes", 0)
    dt_s = stac_info.get("latest_date") or ("récente" if out_lang_code == "fr" else "recent")

    partial_suffix = ""
    if metrics.get("partial_dem") or not stac_info.get("stac_reachable"):
        partial_suffix = (
            " (بيانات DEM أو STAC جزئية أو غير متاحة حالياً)"
            if out_lang_code == "ar"
            else (" (données DEM ou STAC partielles ou indisponibles)" if out_lang_code == "fr" else " (partial or unavailable DEM/STAC data)")
        )

    if out_lang_code == "ar":
        default_fact = (
            f"نقطة مرشّحة للتحقق الأركيولوجي في {sec_label}: الارتفاع التقريبي {elev_s}، "
            f"التباين الطبوغرافي المحلي {rel_s}، والميل التقريبي {slp_s}، مع رصد {s2_c} مشهد Sentinel-2 و{s1_c} رادار Sentinel-1 و{l8_c} مشهد Landsat (أحدث تاريخ: {dt_s}){partial_suffix}."
        )
    elif out_lang_code == "fr":
        default_fact = (
            f"Point candidat de prospection dans {sec_label} : altitude estimée {elev_s}, "
            f"dénivelé local {rel_s}, pente {slp_s}, avec {s2_c} scènes Sentinel-2, {s1_c} acquisitions radar Sentinel-1 et {l8_c} scènes Landsat (date récente : {dt_s}){partial_suffix}."
        )
    else:
        default_fact = (
            f"Candidate zone for archaeological & spatial verification in {sec_label}: elevation ~{elev_s}, "
            f"local relief ~{rel_s}, slope ~{slp_s}, with {s2_c} Sentinel-2, {s1_c} Sentinel-1 SAR, and {l8_c} Landsat scenes (latest: {dt_s}){partial_suffix}."
        )

    if not gemini_key:
        return base_title, default_fact

    lang_target_name = UI.get(out_lang_code, UI["fr"])["name"]
    prompt = (
        f"You are an archaeological remote-sensing analyst for Greater Rif (from east of Oran via south of Fez and Meknes to the Atlantic, including Amejjaou, Oued Kert, Nekor, Afsou, Gourougou, Lixus).\n"
        f"Write strictly and exclusively in {lang_target_name}.\n"
        f"Sector: {sec_label} | Coordinates: {cand_lat:.5f}, {cand_lon:.5f}\n"
        f"Elevation: {elev_s} | Relief: {rel_s} | Slope: {slp_s} | Anomaly score: {metrics.get('anomaly_score')}\n"
        f"STAC imagery counts: Sentinel-2={s2_c}, Sentinel-1 SAR={s1_c}, Landsat={l8_c}, Latest={dt_s}\n"
        "Return ONLY valid JSON: {\"title\": \"...\", \"fact\": \"...\"}. Keep it concise and factual."
    )
    parsed = parse_json_loose(ask_gemini(prompt, gemini_key))
    if parsed and parsed.get("fact"):
        t_out = ensure_display_title(parsed.get("title"), site_dict={"title": base_title, "lat": cand_lat, "lon": cand_lon}, active_lang_code=out_lang_code)
        f_out = decode_and_clean_text(str(parsed.get("fact") or default_fact), 1400, active_lang_code=out_lang_code)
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
            else:
                proximity_note = f" — Located ~{nearest_km} km from '{nearest_title}'."
            fact_s = f"{fact_s}{proximity_note}"

        src_label = (
            f"{dem_src} + Catalogue satellitaire STAC (Sentinel-2 / Radar Sentinel-1 / Landsat)"
            if out_lang_code == "fr"
            else f"{dem_src} + Earth Search STAC (Sentinel-2 / Sentinel-1 SAR / Landsat)"
        )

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
      function applyDir() {{
        try {{
          const doc = window.parent && window.parent.document ? window.parent.document : document;
          doc.documentElement.setAttribute("dir", dirVal);
          if (doc.body) {{
            doc.body.setAttribute("dir", dirVal);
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

COSMIC_TIMELINE = (
    {"era": "5.33M Years Ago", "title": "Geological Formation of the Rif Arc & Alboran Sea", "detail": "Opening of the Strait of Gibraltar after the Messinian Salinity Crisis, forging the Greater Rif mountain range from east of Oran via south of Fez and Meknes to the Atlantic."},
    {"era": "175,000 BP", "title": "Oldest Continuous Human Settlement at Ifri n'Ammar (Afsou)", "detail": "Documents 175,000 years of uninterrupted indigenous human presence in the Rif."},
    {"era": "82,000 BP", "title": "World's Oldest Symbolic Shell Jewelry", "detail": "Perforated Nassarius shell beads stained with red ochre discovered at Tafoughalt (Taforalt) and Ifri n'Ammar, marking the dawn of human symbolic thought."},
    {"era": "15,000 BP", "title": "Deep Genetic Continuity (Tafoughalt / Taforalt Ancient DNA)", "detail": "Peer-reviewed genomics (Science & Nature) proves direct indigenous Amazigh continuity without population replacement."},
    {"era": "7,600 BP", "title": "Earliest Indigenous Agriculture at Ifri Oudadane (Amejjaou)", "detail": "Oldest domesticated lentils in North Africa, proving local agricultural innovation in Amejjaou (Ait Said, Rif)."},
    {"era": "1st Millennium BCE", "title": "Sovereign Mauri Kingdoms (Volubilis, Rusaddir, Tazuda, Tingis, Lixus)", "detail": "Independent indigenous Amazigh-Mauri kingdoms spanning from east of Oran and central Rif through south of Fez and Meknes to the Atlantic."},
    {"era": "710 CE", "title": "Emirate of Nekor, Amejjaou Fortress & Zenata Confederacy", "detail": "First independent medieval state in Morocco in the Rif, defended by coastal strongholds like Amejjaou Fortress alongside Zenata spaces from east of Oran to south of Fez and Meknes and the Atlantic."},
    {"era": "1921 - 1926 CE", "title": "Confederal Republic of the Rif (Ajdir)", "detail": "First modern constitutional anti-colonial republic in North Africa led by Mohamed Ben Abdelkrim El Khattabi."},
    {"era": "2026 & Beyond", "title": "Global Institutional Recognition & Digital Sovereignty", "detail": "Preserving Rifian, Amejjaou, and Mauri heritage under UNDRIP & UNESCO frameworks and advancing Amazigh AI."},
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
    {"era": "2026 وما بعدها", "title": "الاعتراف المؤسسي الدولي والسيادة الرقمية", "detail": "حماية تراث الريف وأمجاو والمور ضمن أطر اليونسكو وإعلان الأمم المتحدة لحقوق الشعوب الأصلية وتطوير الذكاء الاصطناعي الأمازيغي."},
)

MYTH_BUSTERS = (
    {
        "myth": "Volubilis (Walili) was a Roman city",
        "fact": "Archaeological excavations prove Volubilis (Walili) was founded by the indigenous Mauri (Amazigh) in the 3rd century BCE and served as the royal capital of Mauri Kings Juba II and Ptolemy, with Neo-Punic and Libyco-Berber inscriptions predating Roman annexation.",
        "sources": "INSAP Excavations; Jodin (1987); Gabriel Camps (1980)",
    },
    {
        "myth": "The Mauri (Moors) came from outside the Rif and North Africa",
        "fact": "Classical historians (Strabo, Sallust, Pliny) and ancient DNA from Tafoughalt (Taforalt) and Ifri Oudadane (Amejjaou) confirm that the Mauri (Imuriyen) are the direct indigenous Amazigh inhabitants of the Rif and northern Morocco.",
        "sources": "Strabo (Geographica XVII); van de Loosdrecht et al. (2018) Science",
    },
    {
        "myth": "Rifian cities like Rusaddir (Melilla) and Tingis (Tangier) were founded by Phoenicians",
        "fact": "Archaeological excavations (INSAP) at Tazuda (Mount Gourougou), Rusaddir, and Oued Kert prove independent Mauri cities minting native coins and continuous Neolithic habitation long before transient Phoenician trade.",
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
        "fact": "تُظهر الحفريات الأثرية في تازودا (غوروغو) وروسادير وواد كرت وجود حواضر مورية مستقلة تسك عملتها واستقراراً نيوليتياً مستمراً قبل النشاط التجاري العابر.",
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
            "كما اكتُشفت فيها أقدم الحلي الرمزية في العالم (أصداف مثقوبة ومصبوغة بالمغرة الحمراء تعود إلى 82,000 سنة)، مما يُثبت أن الإنسان الأمازيغي بالريف كان رائداً في الفكر الرمزي واللغة والفن قبل عشرات الآلاف من السنين."
        ),
        "sources": "المعهد الوطني لعلوم الآثار والتراث؛ المعهد الألماني للآثار؛ نامي وموزر (2010)",
    },
    "Tafoughalt": {
        "title": "مغارة تافوغالت (آيت يزناسن — الريف الكبير): الدليل الجيني القاطع على الأصالة الأمازيغية",
        "body": (
            "في مغارة تافوغالت بجبال آيت يزناسن بالريف الكبير، نجح علماء الوراثة والآثار في استخراج أقدم حمض نووي بشري كامل في إفريقيا يعود إلى 15,000 سنة. "
            "وقد نُشرت النتائج في أرقى المجلات العلمية العالمية، مؤكدةً وجود استمرارية جينية مباشرة وغير منقطعة بين سكان شمال إفريقيا القدامى والأمازيغ المعاصرين، "
            "مما ينسف بشكل علمي نهائي كل الأساطير الاستعمارية والأيديولوجية التي تدّعي أن الأمازيغ وفدوا من خارج أرضهم."
        ),
        "sources": "فان دي لوسدريشت وآخرون (2018)؛ سيمويس وآخرون (2023)",
    },
    "Amejjaou": {
        "title": "أمجاو (آيت سعيد — الريف): أقدم زراعة محلية في شمال إفريقيا وقلعة السيادة البحرية",
        "body": (
            "تجمع منطقة أمجاو الساحلية بقبيلة آيت سعيد بالريف بين عراقة ما قبل التاريخ وبطولات الدفاع عن السيادة البحرية. "
            "ففي مغارة إفري أودادان في أمجاو، اكتشف الباحثون أقدم حبوب العدس المدجّنة في شمال إفريقيا (7,600 سنة قبل الحاضر)، وهو ما يُثبت أن الأمازيغ في الريف طوّروا الزراعة محلياً دون انتظار أي وافد خارجي. "
            "وإلى جانبها شامخة تقف قلعة أمجاو التاريخية المطلّة على بحر البوران، التي شكّلت حصناً منيعاً لحماية سواحل الريف وموانئ إمارة نكور وحوض كرت."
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
    if lang_code == "fr":
        return purify_for_active_lang(text_or_html, "fr")
    return text_or_html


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
        h_para = doc.add_heading(clean_title or ("Document" if doc_lang_code == "fr" else "وثيقة"), level=1)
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
            story.append(Paragraph(fmt_line(clean_title or ("Archive" if doc_lang_code == "fr" else "الأرشيف")), body_style))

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
            st.caption("DOCX indisponible" if doc_lang_code == "fr" else "DOCX غير متاح")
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
            st.caption("PDF indisponible" if doc_lang_code == "fr" else "PDF غير متاح")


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
    if target_lang_code == "ar":
        extra_rule = " اكتب النص بالكامل وباللغة العربية الفصحى فقط مع كتابة اسم أمجاو بشكل صحيح (أمجاو) دون خلط أي لغة أخرى."
    elif target_lang_code == "fr":
        extra_rule = " Rédigez l'intégralité du texte exclusivement en français clair et naturel, sans aucun mot anglais."
    else:
        extra_rule = f" Write strictly and exclusively in {target_lang_name} without mixing any other language."
    res_txt = ask_gemini(
        f"Translate the following text accurately into {target_lang_name}. Return ONLY the translated text.{extra_rule}\n\n{src_clean}",
        _api_key,
    )
    return decode_and_clean_text(res_txt or src_clean, 4000, active_lang_code=target_lang_code)


@st.cache_data(ttl=86400, show_spinner=False)
def localize_publish_pack(pack_text, target_lang_code, target_lang_name, _api_key, _key_sig="no_key", _ver=LANG_PIPELINE_VERSION):
    cleaned = decode_and_clean_text(pack_text, 32000, active_lang_code=target_lang_code)
    if not cleaned or not _api_key:
        return cleaned
    if target_lang_code == "ar":
        rule = "أعد صياغة وترجمة النص بالكامل إلى اللغة العربية الفصحى السليمة فقط مع كتابة اسم أمجاو دائماً (أمجاو)."
    elif target_lang_code == "fr":
        rule = "Rédigez et traduisez l'intégralité du texte exclusivement en français, sans aucun mot ou expression en anglais."
    else:
        rule = f"Rewrite/translate the entire text strictly and exclusively in {target_lang_name}."
    out = ask_gemini(f"{rule}\n\n{cleaned}", _api_key)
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
    art = SPOTLIGHT_ARTICLES.get(focus_key)
    if not art:
        return "", "", ""
    t_base = decode_and_clean_text(art["title"], 300, active_lang_code=target_lang_code)
    b_base = decode_and_clean_text(art["body"], 4000, active_lang_code=target_lang_code)
    s_base = decode_and_clean_text(art["sources"], 400, active_lang_code=target_lang_code)
    if target_lang_code == "ar" or not _api_key:
        return t_base, b_base, f"{sources_label}: {s_base}"

    prompt = (
        f"Translate this heritage dossier into {target_lang_name} without mixing languages. "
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
        target_lang_code in ("fr", "ar", "es", "nl", "de")
        and (
            _looks_like_untranslated_english(title_str)
            or _looks_like_untranslated_english(fact_str)
            or _looks_like_untranslated_english(sources_str)
        )
    )

    if _api_key and (allow_ai or needs_translation):
        prompt = (
            f"Translate every field strictly into {target_lang_name} ({target_lang_code}). "
            f"Never leave English sentences or words in the output. "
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
        f"Today is {date_str}. Write a clear, well-structured daily research briefing strictly and exclusively in {target_lang_name} "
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
                "Grand Rif (de l'est d'Oran via le sud de Fès et de Meknès jusqu'à l'Atlantique), Amejjaou, Oued Kert, Royaumes maures et patrimoine zénète",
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
        st.session_state.nav_index = 0
        set_search_focus("Afsou", lang_code)
        st.session_state[f"active_map_site_{lang_code}"] = "Ifri n'Ammar Cave (Afsou)"
        st.session_state.scroll_target = "content"
        st.rerun()
with c2:
    if st.button(f"{T['s2_t']}\n{T['s2_d']}", key=f"btn_s2_{lang_code}", use_container_width=True):
        st.session_state.nav_index = 0
        set_search_focus("Tafoughalt", lang_code)
        st.session_state[f"active_map_site_{lang_code}"] = "Tafoughalt / Taforalt Cave"
        st.session_state.scroll_target = "content"
        st.rerun()
with c3:
    if st.button(f"{T['s3_t']}\n{T['s3_d']}", key=f"btn_s3_{lang_code}", use_container_width=True):
        st.session_state.nav_index = 0
        set_search_focus("Amejjaou", lang_code)
        st.session_state[f"active_map_site_{lang_code}"] = "Amejjaou Historical Fortress"
        st.session_state.scroll_target = "content"
        st.rerun()
with c4:
    if st.button(f"{len(FULL_KB)} {T['s4_t']}\n{T['s4_d']}", key=f"btn_s4_{lang_code}", use_container_width=True):
        st.session_state.nav_index = 0
        set_search_focus("", lang_code)
        st.session_state.scroll_target = "content"
        st.rerun()

st.markdown('<div id="archive-content"></div>', unsafe_allow_html=True)
st.divider()

with st.container():
    if section == T["nav"][0]:
        pending_s_key = f"pending_search_{lang_code}"
        if st.session_state.get(pending_s_key) is not None:
            st.session_state[f"kb_search_box_{lang_code}"] = st.session_state[pending_s_key]
            st.session_state[pending_s_key] = None

        focus_key = st.session_state.get(f"map_focus_{lang_code}", "")
        if focus_key in SPOTLIGHT_ARTICLES:
            spot_title, spot_body, spot_src = render_spotlight_localized(
                focus_key, lang_code, T["name"], T["sources_lbl"], api_key, _key_sig=api_sig
            )
            col_sp_head, col_sp_btn = st.columns((3.5, 1.2))
            with col_sp_head:
                st.markdown(f"**{sanitize_text(T['spotlight_badge'], 120)} — {sanitize_text(spot_title, 220)}**")
            with col_sp_btn:
                if st.button(T["clear_spot"], key=f"btn_clear_spot_{lang_code}", use_container_width=True):
                    set_search_focus("", lang_code)
                    st.rerun()
            if render_title_toggle(spot_title, f"spot_open_{focus_key}_{lang_code}", badge_txt=T["spotlight_badge"]):
                render_styled_card(
                    title_txt=spot_title,
                    body_txt=spot_body,
                    footer_html=wrap_latin_spans(sanitize_text(spot_src, 350)),
                    border_color="#d97706",
                )

        st.subheader(f"{T['nav'][0]} ({len(FULL_KB)})")
        col_m1, col_m2, col_m3 = st.columns((1.2, 1.4, 1.1))
        with col_m1:
            map_style = st.selectbox(T["map_layer"], (T["map_sat"], T["map_str"]), key=f"map_layer_{lang_code}")
        with col_m2:
            cat_options = (T["cat_all"],) + tuple(T["cats"].values())
            selected_cat_label = st.selectbox(T["cat_filter"], cat_options, key=f"cat_filter_{lang_code}")
        with col_m3:
            quick_sec = st.selectbox(
                T["quick_jump_lbl"],
                list(T["nav"]),
                index=min(st.session_state.nav_index, len(T["nav"]) - 1),
                key=f"map_quick_sec_{lang_code}",
            )
            q_idx = list(T["nav"]).index(quick_sec)
            if q_idx != st.session_state.nav_index:
                st.session_state.nav_index = q_idx
                st.rerun()

        rev_cats = {v: k for k, v in T["cats"].items()}
        selected_cat_key = rev_cats.get(selected_cat_label, "all")

        col_s1, col_s2, col_s3 = st.columns((2.6, 1.1, 1.0))
        with col_s1:
            search_kb = st.text_input(
                T["search_ph"], max_chars=120, label_visibility="collapsed",
                placeholder=T["search_ph"], key=f"kb_search_box_{lang_code}",
            )
            st.session_state[f"map_focus_{lang_code}"] = search_kb
        with col_s2:
            only_new = st.checkbox(T["only_new_lbl"], value=False, key=f"only_new_{lang_code}")
        with col_s3:
            if st.button(T["clear_spot"], key=f"btn_reset_filter_{lang_code}", use_container_width=True):
                set_search_focus("", lang_code)
                st.rerun()

        cur_filter_sig = f"{selected_cat_key}|{only_new}|{search_kb.strip().lower()}|{lang_code}"
        if st.session_state.get(f"filter_sig_{lang_code}", "") != cur_filter_sig:
            st.session_state[f"filter_sig_{lang_code}"] = cur_filter_sig
            st.session_state[f"active_map_site_{lang_code}"] = ""
            st.session_state[f"last_clicked_coords_{lang_code}"] = None
            for _ck in CATEGORY_ORDER:
                st.session_state[f"cat_idx_{_ck}_{lang_code}"] = 0

        q_low = decode_and_clean_text(search_kb, 120).strip().lower()
        filtered_kb = []
        for s in reversed(FULL_KB):
            if selected_cat_key != "all" and s.get("category") != selected_cat_key:
                continue
            if only_new and str(s.get("date_added", "")) == "2026-01-01":
                continue
            if q_low:
                raw_haystack = (
                    f"{decode_and_clean_text(str(s.get('title', '')), 200)} "
                    f"{str(s.get('tifinagh', ''))} "
                    f"{decode_and_clean_text(str(s.get('fact', '')), 600)} "
                    f"{clean_tarifit_value(str(s.get('tarifit', '')))} "
                    f"{decode_and_clean_text(str(s.get('sources', '')), 200)}"
                ).lower()
                ar_tr = AR_SITE_TRANSLATIONS.get(s.get("title", ""), {})
                fr_tr = FR_SITE_TRANSLATIONS.get(s.get("title", ""), {})
                alt_haystack = (
                    f"{decode_and_clean_text(str(ar_tr.get('title', '')), 200)} "
                    f"{decode_and_clean_text(str(ar_tr.get('fact', '')), 600)} "
                    f"{decode_and_clean_text(str(fr_tr.get('title', '')), 200)} "
                    f"{decode_and_clean_text(str(fr_tr.get('fact', '')), 600)}"
                ).lower()
                if q_low not in raw_haystack and q_low not in alt_haystack:
                    continue
            filtered_kb.append(s)

        verified_map_sites = []
        for s in filtered_kb:
            v_lat, v_lon = extract_verified_coords(s)
            m_lat, m_lon = sanitize_coords(s.get("lat"), s.get("lon"))
            if v_lat is not None and v_lon is not None and m_lat is not None and m_lon is not None:
                s_copy = dict(s)
                s_copy["raw_lat"] = v_lat
                s_copy["raw_lon"] = v_lon
                s_copy["lat"] = m_lat
                s_copy["lon"] = m_lon
                verified_map_sites.append(s_copy)

        active_site_name = st.session_state.get(f"active_map_site_{lang_code}", "")
        active_obj = next((x for x in verified_map_sites if x.get("title") == active_site_name), None) if active_site_name else None
        center_lat, center_lon, zoom_lvl = (NEUTRAL_FALLBACK_LAT, NEUTRAL_FALLBACK_LON, 6)
        if active_obj:
            center_lat, center_lon, zoom_lvl = (active_obj["lat"], active_obj["lon"], 11)
        elif len(verified_map_sites) == 1:
            center_lat, center_lon, zoom_lvl = (verified_map_sites[0]["lat"], verified_map_sites[0]["lon"], 11)

        sat_layer_name = "Satellite" if lang_code == "en" else ("Imagerie satellite" if lang_code == "fr" else "قمر اصطناعي")
        str_layer_name = "Map" if lang_code == "en" else ("Carte" if lang_code == "fr" else "خريطة")

        esri_tiles = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        if map_style == T["map_sat"]:
            m = folium.Map(location=(center_lat, center_lon), zoom_start=zoom_lvl, tiles=esri_tiles, attr="Esri World Imagery", name=sat_layer_name)
            folium.TileLayer(tiles="OpenStreetMap", attr="OpenStreetMap", name=str_layer_name, overlay=False, control=True).add_to(m)
        else:
            m = folium.Map(location=(center_lat, center_lon), zoom_start=zoom_lvl, tiles="OpenStreetMap", name=str_layer_name)
            folium.TileLayer(tiles=esri_tiles, attr="Esri World Imagery", name=sat_layer_name, overlay=False, control=True).add_to(m)
        folium.LayerControl().add_to(m)

        cat_icons = {
            "fortress": ("orange", "tower"),
            "cave": ("red", "certificate"),
            "capital": ("purple", "star"),
            "zenata": ("blue", "flag"),
        }
        prec_labels = T.get("prec_map", {})

        for m_idx, site in enumerate(verified_map_sites):
            c_key = site.get("category", "zenata")
            m_color, m_icon = cat_icons.get(c_key, ("red", "info-sign"))
            is_target = bool(active_obj and site.get("title") == active_obj.get("title"))
            loc_t, loc_f, _, _, _ = localize_site_entry(
                site.get("title", ""), site.get("fact", ""), site.get("sources", ""),
                lang_code, T["name"], api_key,
                tifinagh_str=site.get("tifinagh", ""), tarifit_str=site.get("tarifit", ""),
                _key_sig=api_sig, allow_ai=False,
            )
            loc_t = ensure_display_title(loc_t, site_dict=site, active_lang_code=lang_code, fallback_idx=m_idx + 1)
            s_tit = sanitize_text(loc_t, 220)
            s_fct = sanitize_text(loc_f, 700)
            raw_lat_v, raw_lon_v = extract_verified_coords(site)
            map_link = build_maps_link(raw_lat_v, raw_lon_v)
            link_html = f'<br><a href="{map_link}" target="_blank" rel="noopener noreferrer">{sanitize_text(T["map_layer"], 60)}</a>' if map_link else ""
            popup_html = f'<div dir="{content_dir}" style="text-align:{text_align_ref};min-width:200px;"><b>{s_tit}</b><br><span style="font-size:12px;">{s_fct}</span>{link_html}</div>'
            folium.Marker(
                location=(site["lat"], site["lon"]),
                popup=folium.Popup(popup_html, max_width=290),
                tooltip=f"{s_tit} ({raw_lat_v:.4f}, {raw_lon_v:.4f})",
                icon=folium.Icon(color="darkred" if is_target else m_color, icon=m_icon, prefix="glyphicon"),
            ).add_to(m)

        map_out = st_folium(m, height=340, use_container_width=True, key=f"folium_map_{lang_code}_{selected_cat_key}")
        clicked_obj = map_out.get("last_object_clicked") if isinstance(map_out, dict) else None
        if isinstance(clicked_obj, dict) and clicked_obj.get("lat") is not None and clicked_obj.get("lng") is not None:
            c_lat = round(float(clicked_obj["lat"]), 6)
            c_lng = round(float(clicked_obj["lng"]), 6)
            prev_c = st.session_state.get(f"last_clicked_coords_{lang_code}")
            if prev_c != (c_lat, c_lng):
                st.session_state[f"last_clicked_coords_{lang_code}"] = (c_lat, c_lng)
                nearest = None
                best_d2 = 1e9
                for s in verified_map_sites:
                    d2 = (s["lat"] - c_lat) ** 2 + (s["lon"] - c_lng) ** 2
                    if d2 < best_d2:
                        best_d2 = d2
                        nearest = s
                if nearest and best_d2 < 0.05:
                    st.session_state[f"active_map_site_{lang_code}"] = nearest.get("title", "")
                    cat_of_nearest = nearest.get("category", "zenata")
                    cat_list_n = [x for x in filtered_kb if x.get("category") == cat_of_nearest]
                    for idx_n, item_n in enumerate(cat_list_n):
                        if item_n.get("title") == nearest.get("title"):
                            st.session_state[f"cat_idx_{cat_of_nearest}_{lang_code}"] = idx_n
                            break
                    st.rerun()

        if active_obj:
            act_loc_t, _, _, _, _ = localize_site_entry(
                active_obj.get("title", ""), active_obj.get("fact", ""), active_obj.get("sources", ""),
                lang_code, T["name"], api_key,
                tifinagh_str=active_obj.get("tifinagh", ""), tarifit_str=active_obj.get("tarifit", ""),
                _key_sig=api_sig, allow_ai=False,
            )
            act_loc_t = ensure_display_title(act_loc_t, site_dict=active_obj, active_lang_code=lang_code, fallback_idx=1)
            r_lat, r_lon = extract_verified_coords(active_obj)
            act_link = build_maps_link(r_lat, r_lon)
            if act_link:
                st.link_button(f"{sanitize_text(act_loc_t, 120)} ({r_lat:.4f}, {r_lon:.4f})", act_link, use_container_width=True)

        if len(filtered_kb) >= 2:
            if render_title_toggle(T["compare_title"], f"cmp_toggle_{lang_code}"):
                col_c1, col_c2 = st.columns(2)
                titles_list = [
                    ensure_display_title(x.get("title"), site_dict=x, active_lang_code=lang_code, fallback_idx=i + 1)
                    for i, x in enumerate(filtered_kb)
                ]
                with col_c1:
                    s_a = st.selectbox("A", titles_list, index=0, key=f"cmp_a_{lang_code}", label_visibility="collapsed")
                with col_c2:
                    s_b = st.selectbox("B", titles_list, index=min(1, len(titles_list) - 1), key=f"cmp_b_{lang_code}", label_visibility="collapsed")
                obj_a = filtered_kb[titles_list.index(s_a)]
                obj_b = filtered_kb[titles_list.index(s_b)]
                c_col1, c_col2 = st.columns(2)
                with c_col1:
                    render_styled_card(
                        title_txt=ensure_display_title(obj_a.get("title"), site_dict=obj_a, active_lang_code=lang_code, fallback_idx=1),
                        body_txt=obj_a.get("fact", ""),
                        badge_txt=T["cats"].get(obj_a.get("category", "zenata"), ""),
                        footer_html=wrap_latin_spans(sanitize_text(obj_a.get("sources", ""), 300)),
                    )
                with c_col2:
                    render_styled_card(
                        title_txt=ensure_display_title(obj_b.get("title"), site_dict=obj_b, active_lang_code=lang_code, fallback_idx=2),
                        body_txt=obj_b.get("fact", ""),
                        badge_txt=T["cats"].get(obj_b.get("category", "zenata"), ""),
                        footer_html=wrap_latin_spans(sanitize_text(obj_b.get("sources", ""), 300)),
                    )

        used_img_urls = set()
        cats_to_show = [selected_cat_key] if selected_cat_key != "all" else list(CATEGORY_ORDER)

        for cat_k in cats_to_show:
            cat_sites = [s for s in filtered_kb if s.get("category") == cat_k]
            if not cat_sites:
                continue
            cat_title_txt = T["cats"].get(cat_k, cat_k)
            idx_key = f"cat_idx_{cat_k}_{lang_code}"
            cur_c_idx = int(st.session_state.get(idx_key, 0)) % len(cat_sites)
            st.session_state[idx_key] = cur_c_idx
            site = cat_sites[cur_c_idx]

            loc_t, loc_f, loc_src, loc_tif, loc_tar = localize_site_entry(
                site.get("title", ""), site.get("fact", ""), site.get("sources", ""),
                lang_code, T["name"], api_key,
                tifinagh_str=site.get("tifinagh", ""), tarifit_str=site.get("tarifit", ""),
                _key_sig=api_sig, allow_ai=False,
            )
            loc_t = ensure_display_title(loc_t, site_dict=site, active_lang_code=lang_code, fallback_idx=cur_c_idx + 1)

            st.markdown(
                f'<div class="cat-section-header" dir="{content_dir}">'
                f'<span>{wrap_latin_spans(sanitize_text(cat_title_txt, 140))} ({len(cat_sites)})</span>'
                f'<span>{sanitize_text(T["site_of"].format(cur=cur_c_idx + 1, tot=len(cat_sites)), 60)}</span></div>',
                unsafe_allow_html=True,
            )

            p_col1, p_col2 = st.columns(2)
            with p_col1:
                if st.button(T["prev_page"], key=f"prev_{cat_k}_{lang_code}", use_container_width=True):
                    st.session_state[idx_key] = (cur_c_idx - 1) % len(cat_sites)
                    st.rerun()
            with p_col2:
                if st.button(T["next_page"], key=f"next_{cat_k}_{lang_code}", use_container_width=True):
                    st.session_state[idx_key] = (cur_c_idx + 1) % len(cat_sites)
                    st.rerun()

            img_u = pick_unique_site_image(site.get("img_query", ""), loc_t, used_img_urls)
            if img_u:
                try:
                    st.image(img_u, caption=loc_t, use_container_width=True)
                except Exception:
                    pass

            meta_rows = []
            if loc_tif and is_valid_tifinagh(loc_tif) and lang_code != "ar":
                meta_rows.append((T["tif_lbl"], loc_tif))
            if loc_tar and lang_code != "ar":
                meta_rows.append((T["tarifit_lbl"], loc_tar))

            v_lat, v_lon = extract_verified_coords(site)
            prec_code = normalize_precision(site.get("loc_precision"))
            prec_txt = prec_labels.get(prec_code, prec_code)
            if v_lat is not None and v_lon is not None:
                meta_rows.append((T["loc_prec_lbl"], f"{v_lat:.4f}, {v_lon:.4f} ({prec_txt})"))
            else:
                meta_rows.append((T["loc_prec_lbl"], T["unverified_coords_lbl"]))

            footer_parts = [f"{T['sources_lbl']}: {loc_src}"] if loc_src else []
            render_styled_card(
                title_txt=loc_t,
                body_txt=loc_f,
                badge_txt=cat_title_txt,
                footer_html=" | ".join(footer_parts),
                meta_lines=meta_rows,
            )

            audio_payload = f"{loc_t}. {loc_f}"
            ac1, ac2 = st.columns((2.0, 1.0))
            with ac1:
                render_ondemand_audio(
                    audio_payload, T["tts"],
                    f"site_{cat_k}_{cur_c_idx}_{stable_key_id((loc_t, cur_c_idx))}", T["audio_btn"],
                )
            with ac2:
                render_share_key(
                    loc_t, subtitle_override=loc_f,
                    key_suffix=f"site_{cat_k}_{cur_c_idx}",
                    doc_body_override=f"{loc_f}\n\n{T['sources_lbl']}: {loc_src}",
                    doc_lang_override=lang_code,
                )

        if filtered_kb:
            exp_rows = []
            for r_idx, x in enumerate(filtered_kb):
                rt, rf, rs, rtif, rtar = localize_site_entry(
                    x.get("title", ""), x.get("fact", ""), x.get("sources", ""),
                    lang_code, T["name"], api_key,
                    tifinagh_str=x.get("tifinagh", ""), tarifit_str=x.get("tarifit", ""),
                    _key_sig=api_sig, allow_ai=False,
                )
                rt = ensure_display_title(rt, site_dict=x, active_lang_code=lang_code, fallback_idx=r_idx + 1)
                exp_rows.append({**x, "title": rt, "fact": rf, "sources": rs, "tifinagh": rtif, "tarifit": rtar})
            ex1, ex2 = st.columns((1.2, 2.0))
            with ex1:
                exp_fmt = st.selectbox(T["export_lbl"], ("JSON", "CSV", "TXT"), key=f"exp_fmt_{lang_code}", label_visibility="collapsed")
            with ex2:
                exp_data, exp_mime, exp_name = build_export_payload(exp_rows, exp_fmt, doc_lang_code=lang_code)
                st.download_button(f"{T['export_lbl']} ({exp_fmt})", data=exp_data, file_name=exp_name, mime=exp_mime, key=f"dl_exp_{lang_code}", use_container_width=True)

    elif section == T["nav"][1]:
        st.subheader(T["nav"][1])
        if "messages" not in st.session_state:
            st.session_state.messages = []
        for idx_m, m in enumerate(st.session_state.messages):
            role_m = m.get("role", "assistant")
            raw_m = m.get("content", "")
            with st.chat_message(role_m):
                if role_m == "assistant":
                    clean_m = decode_and_clean_text(raw_m, 12000, active_lang_code=lang_code)
                    render_styled_card(body_txt=clean_m)
                    render_ondemand_audio(clean_m, T["tts"], f"chat_{idx_m}", T["audio_btn"])
                    render_share_key(
                        T["nav"][1], subtitle_override=clean_m,
                        key_suffix=f"chat_{idx_m}", doc_body_override=clean_m, doc_lang_override=lang_code,
                    )
                else:
                    st.write(decode_and_clean_text(raw_m, 4000, active_lang_code=lang_code))

        prompt_q = st.chat_input(T["chat_ph"])
        if prompt_q:
            q_clean = decode_and_clean_text(prompt_q, 2000, active_lang_code=lang_code)
            st.session_state.messages.append({"role": "user", "content": q_clean})
            with st.chat_message("user"):
                st.write(q_clean)
            if not api_key:
                st.warning(T["api_missing"])
            else:
                with st.spinner(T["loading_lbl"]):
                    ctx = "\n".join(
                        f"- {x['title']}: {x['fact']} ({x['sources']})"
                        for x in FULL_KB[:16]
                    )
                    sys_p = (
                        f"You are an academic historian & Amazigh heritage defender. Answer strictly and exclusively in {T['name']} ({lang_code}). "
                        f"Do not mix languages.\n"
                        f"Use structured sections with clear headings and bullet points.\n"
                        f"Reference data:\n{ctx}\n\nQuestion: {q_clean}"
                    )
                    ans_txt = ask_gemini(sys_p, api_key) or T["req_error"]
                    ans_txt = decode_and_clean_text(ans_txt, 12000, active_lang_code=lang_code)
                st.session_state.messages.append({"role": "assistant", "content": ans_txt})
                with st.chat_message("assistant"):
                    render_styled_card(body_txt=ans_txt)
                    render_ondemand_audio(ans_txt, T["tts"], f"chat_new_{len(st.session_state.messages)}", T["audio_btn"])
                    render_share_key(
                        T["nav"][1], subtitle_override=ans_txt,
                        key_suffix=f"chat_new_{len(st.session_state.messages)}",
                        doc_body_override=ans_txt, doc_lang_override=lang_code,
                    )

    elif section == T["nav"][2]:
        st.subheader(T["nav"][2])
        claim_in = st.text_area(T["audit_label"], height=120, key=f"audit_in_{lang_code}")
        if st.button(T["audit_btn"], key=f"audit_btn_{lang_code}"):
            if not api_key:
                st.warning(T["api_missing"])
            elif claim_in.strip():
                with st.spinner(T["loading_lbl"]):
                    p_aud = (
                        f"Audit this claim regarding North Africa, Rif, Amejjaou, Mauri kingdoms, or Amazigh history in {T['name']}. "
                        f"Structure your response with clear section headings and concise bullet points.\n\nClaim:\n{claim_in.strip()}"
                    )
                    res_aud = ask_gemini(p_aud, api_key) or T["req_error"]
                    st.session_state[f"last_audit_txt_{lang_code}"] = decode_and_clean_text(res_aud, 12000, active_lang_code=lang_code)
        if st.session_state.get(f"last_audit_txt_{lang_code}"):
            aud_val = st.session_state[f"last_audit_txt_{lang_code}"]
            render_styled_card(title_txt=T["nav"][2], body_txt=aud_val)
            render_document_download(T["nav"][2], aud_val, doc_lang_code=lang_code, base_filename="audit_report", key_prefix="audit_dl")
            render_share_key(T["nav"][2], subtitle_override=aud_val, key_suffix="audit_res", doc_body_override=aud_val, doc_lang_override=lang_code)

    elif section == T["nav"][3]:
        st.subheader(T["nav"][3])
        d_type = st.selectbox(T["nav"][3], T["dossier_types"], key=f"dos_type_{lang_code}")
        d_lang_lbl = st.selectbox(T["lang_lbl"], T["dossier_langs"], key=f"dos_lang_{lang_code}")
        site_titles = [
            ensure_display_title(x.get("title"), site_dict=x, active_lang_code=lang_code, fallback_idx=i + 1)
            for i, x in enumerate(FULL_KB)
        ]
        d_site = st.selectbox(T["s4_d"], site_titles, key=f"dos_site_{lang_code}")
        if st.button(T["nav"][3], key=f"dos_gen_btn_{lang_code}"):
            if not api_key:
                st.warning(T["api_missing"])
            else:
                with st.spinner(T["loading_lbl"]):
                    p_dos = (
                        f"Write a comprehensive institutional dossier of type '{d_type}' focused on '{d_site}' "
                        f"(covering Greater Rif, Amejjaou, Mauri heritage, and Amazigh history) strictly in {d_lang_lbl}. "
                        f"Use structured headings and bullet points."
                    )
                    dos_out = ask_gemini(p_dos, api_key) or T["req_error"]
                    st.session_state[f"last_dossier_title_{lang_code}"] = f"{d_type} — {d_site}"
                    st.session_state[f"last_dossier_body_{lang_code}"] = decode_and_clean_text(dos_out, 24000, active_lang_code=lang_code)
        if st.session_state.get(f"last_dossier_body_{lang_code}"):
            dt_v = st.session_state[f"last_dossier_title_{lang_code}"]
            db_v = st.session_state[f"last_dossier_body_{lang_code}"]
            render_styled_card(title_txt=dt_v, body_txt=db_v)
            render_document_download(dt_v, db_v, doc_lang_code=lang_code, base_filename="dossier_unesco_un", key_prefix="dos_dl")
            render_share_key(dt_v, subtitle_override=db_v, key_suffix="dos_res", doc_body_override=db_v, doc_lang_override=lang_code)

    elif section == T["nav"][4]:
        st.subheader(T["nav"][4])
        doc_topic = st.text_input(T["adm_topic_lbl"], value=T["hero"], key=f"doc_topic_{lang_code}")
        doc_dur = st.selectbox(T["nav"][4], T["durations"], key=f"doc_dur_{lang_code}")
        if st.button(T["nav"][4], key=f"doc_btn_{lang_code}"):
            if not api_key:
                st.warning(T["api_missing"])
            else:
                with st.spinner(T["loading_lbl"]):
                    p_scr = (
                        f"Write a documentary script and narration for '{doc_topic}' lasting {doc_dur} "
                        f"strictly and exclusively in {T['name']} ({lang_code}). Include scene headings and narration blocks."
                    )
                    scr_out = ask_gemini(p_scr, api_key) or T["req_error"]
                    st.session_state[f"last_doc_title_{lang_code}"] = f"{doc_topic} ({doc_dur})"
                    st.session_state[f"last_doc_script_{lang_code}"] = decode_and_clean_text(scr_out, 18000, active_lang_code=lang_code)
        if st.session_state.get(f"last_doc_script_{lang_code}"):
            ds_t = st.session_state[f"last_doc_title_{lang_code}"]
            ds_b = st.session_state[f"last_doc_script_{lang_code}"]
            render_styled_card(title_txt=ds_t, body_txt=ds_b)
            render_ondemand_audio(ds_b, T["tts"], "doc_script", T["audio_btn"])
            render_document_download(ds_t, ds_b, doc_lang_code=lang_code, base_filename="documentary_script", key_prefix="doc_dl")
            render_share_key(ds_t, subtitle_override=ds_b, key_suffix="doc_res", doc_body_override=ds_b, doc_lang_override=lang_code)

    elif section == T["nav"][5]:
        st.subheader(T["nav"][5])
        myths_src = AR_MYTH_BUSTERS if lang_code == "ar" else (FR_MYTH_BUSTERS if lang_code == "fr" else MYTH_BUSTERS)
        for m_idx, mb in enumerate(myths_src):
            m_claim = mb["myth"] if lang_code in ("ar", "fr") else translate_ui_block(mb["myth"], lang_code, T["name"], api_key, _key_sig=api_sig)
            m_fact = mb["fact"] if lang_code in ("ar", "fr") else translate_ui_block(mb["fact"], lang_code, T["name"], api_key, _key_sig=api_sig)
            m_srcs = mb["sources"] if lang_code in ("ar", "fr") else translate_ui_block(mb["sources"], lang_code, T["name"], api_key, _key_sig=api_sig)
            if render_title_toggle(m_claim, f"myth_open_{m_idx}_{lang_code}", badge_txt=T["myth_lbl"]):
                render_styled_card(
                    title_txt=m_claim,
                    body_txt=f"**{T['fact_lbl']} :** {m_fact}",
                    footer_html=wrap_latin_spans(sanitize_text(f"{T['sources_lbl']} : {m_srcs}", 350)),
                    border_color="#dc2626",
                )
                render_ondemand_audio(f"{m_claim}. {m_fact}", T["tts"], f"myth_{m_idx}", T["audio_btn"])
                render_share_key(m_claim, subtitle_override=m_fact, key_suffix=f"myth_{m_idx}", doc_body_override=f"{m_claim}\n\n{m_fact}\n\n{T['sources_lbl']}: {m_srcs}", doc_lang_override=lang_code)

    elif section == T["nav"][6]:
        st.subheader(T["nav"][6])
        cits_src = AR_ACADEMIC_CITATIONS if lang_code == "ar" else (FR_ACADEMIC_CITATIONS if lang_code == "fr" else ACADEMIC_CITATIONS)
        for c_idx, cit in enumerate(cits_src):
            c_top = cit["topic"] if lang_code in ("ar", "fr") else translate_ui_block(cit["topic"], lang_code, T["name"], api_key, _key_sig=api_sig)
            if render_title_toggle(c_top, f"cit_open_{c_idx}_{lang_code}", badge_txt=T["nav"][6]):
                render_styled_card(title_txt=c_top, body_txt=f"**APA :** {cit['apa']}")
                st.code(cit["bibtex"], language="bibtex")
                render_share_key(c_top, subtitle_override=cit["apa"], key_suffix=f"cit_{c_idx}", doc_body_override=f"{c_top}\n\nAPA:\n{cit['apa']}\n\nBibTeX:\n{cit['bibtex']}", doc_lang_override=lang_code)

    elif section == T["nav"][7]:
        st.subheader(T["nav"][7])
        q_key = f"quiz_item_{lang_code}"
        if st.button(T["quiz_gen_btn"], key=f"q_gen_{lang_code}") or q_key not in st.session_state:
            if api_key:
                with st.spinner(T["loading_lbl"]):
                    pq = (
                        f"Create one multiple-choice heritage question about Greater Rif, Amejjaou, Mauri kingdoms, or Amazigh history in {T['name']} ({lang_code}). "
                        f"Return ONLY valid JSON: {{\"question\": \"...\", \"options\": [\"...\", \"...\", \"...\", \"...\"], \"answer\": \"...\", \"explanation\": \"...\"}}."
                    )
                    qd = parse_json_loose(ask_gemini(pq, api_key))
                    if qd and isinstance(qd.get("options"), list) and len(qd["options"]) >= 2:
                        st.session_state[q_key] = qd
            if q_key not in st.session_state:
                st.session_state[q_key] = {
                    "question": "Quel site rifain a livré les plus anciennes lentilles domestiquées d'Afrique du Nord (7 600 ans AP) ?" if lang_code == "fr" else "Which Rifian site yielded the oldest domesticated lentils in North Africa (7,600 BP)?",
                    "options": ["Ifri Oudadane (Amejjaou)", "Volubilis (Walili)", "Tafoughalt", "Lixus"],
                    "answer": "Ifri Oudadane (Amejjaou)",
                    "explanation": "Ifri Oudadane, situé sur le littoral d'Amejjaou (Aït Saïd), a livré des lentilles domestiquées datées d'environ 7 600 ans avant le présent." if lang_code == "fr" else "Ifri Oudadane on the Amejjaou coast (Ait Said) yielded domesticated lentils dating to ~7,600 BP.",
                }

        q_obj = st.session_state[q_key]
        render_styled_card(title_txt=decode_and_clean_text(q_obj.get("question", ""), 400, active_lang_code=lang_code))
        opts = [decode_and_clean_text(str(o), 200, active_lang_code=lang_code) for o in q_obj.get("options", [])]
        chosen_opt = st.radio(T["quiz_opt_lbl"], opts, key=f"q_radio_{lang_code}")
        if st.button(T["quiz_verify_btn"], key=f"q_ver_{lang_code}"):
            is_ok = _norm_answer(chosen_opt) == _norm_answer(q_obj.get("answer", ""))
            exp_txt = decode_and_clean_text(str(q_obj.get("explanation", "")), 800, active_lang_code=lang_code)
            if is_ok:
                st.success(exp_txt or "Correct")
            else:
                st.error(f"{q_obj.get('answer', '')} — {exp_txt}")

    elif section == T["nav"][8]:
        st.subheader(T["nav"][8])
        tl_src = AR_COSMIC_TIMELINE if lang_code == "ar" else (FR_COSMIC_TIMELINE if lang_code == "fr" else COSMIC_TIMELINE)
        for t_idx, ev in enumerate(tl_src):
            ev_era = ev["era"] if lang_code in ("ar", "fr") else translate_ui_block(ev["era"], lang_code, T["name"], api_key, _key_sig=api_sig)
            ev_tit = ev["title"] if lang_code in ("ar", "fr") else translate_ui_block(ev["title"], lang_code, T["name"], api_key, _key_sig=api_sig)
            ev_det = ev["detail"] if lang_code in ("ar", "fr") else translate_ui_block(ev["detail"], lang_code, T["name"], api_key, _key_sig=api_sig)
            if render_title_toggle(f"{ev_era} — {ev_tit}", f"tl_open_{t_idx}_{lang_code}", badge_txt=ev_era):
                render_styled_card(title_txt=f"{ev_era} — {ev_tit}", body_txt=ev_det, border_color="#0f766e")
                render_ondemand_audio(f"{ev_era}. {ev_tit}. {ev_det}", T["tts"], f"tl_{t_idx}", T["audio_btn"])
                render_share_key(f"{ev_era} — {ev_tit}", subtitle_override=ev_det, key_suffix=f"tl_{t_idx}", doc_body_override=f"{ev_era}\n{ev_tit}\n\n{ev_det}", doc_lang_override=lang_code)

    elif section == T["nav"][9]:
        st.subheader(T["nav"][9])
        today_s = datetime.now().strftime("%Y-%m-%d")
        nonce_k = f"brief_refresh_nonce_{lang_code}"
        if st.button(T["refresh_lbl"], key=f"btn_ref_brief_{lang_code}"):
            st.session_state[nonce_k] = int(st.session_state.get(nonce_k, 0)) + 1
            st.rerun()

        brief_txt = generate_daily_briefing(
            today_s, lang_code, T["name"], api_key,
            _key_sig=api_sig, _refresh_nonce=int(st.session_state.get(nonce_k, 0)),
        )
        if brief_txt:
            render_styled_card(title_txt=f"{T['nav'][9]} ({today_s})", body_txt=brief_txt)
            render_ondemand_audio(brief_txt, T["tts"], f"brief_{today_s}_{st.session_state.get(nonce_k, 0)}", T["audio_btn"])
            render_document_download(f"{T['nav'][9]} ({today_s})", brief_txt, doc_lang_code=lang_code, base_filename="daily_briefing", key_prefix="brief_dl")
            render_share_key(f"{T['nav'][9]} ({today_s})", subtitle_override=brief_txt, key_suffix="brief_res", doc_body_override=brief_txt, doc_lang_override=lang_code)
        else:
            st.info(T["api_missing"] if not api_key else T["req_error"])

        st.divider()
        tr_txt = st.text_area(T["tr_ph"], height=100, key=f"tr_in_{lang_code}")
        if st.button(T["tr_btn"], key=f"tr_btn_{lang_code}") and tr_txt.strip():
            tif_out = latin_to_tifinagh(tr_txt.strip())
            lat_out = tifinagh_to_latin(tr_txt.strip())
            render_styled_card(
                title_txt=T["tr_btn"],
                body_txt=f"**{T['tif_lbl']} :** {tif_out}\n\n**{T['lat_lbl']} :** {lat_out}",
            )

    elif section == T["nav"][10]:
        st.subheader(T["nav"][10])
        st.caption(persist_label)
        topic_in = st.text_input(
            T["adm_topic_lbl"],
            value="Grand Rif (de l'est d'Oran via le sud de Fès et de Meknès jusqu'à l'Atlantique), Amejjaou, Oued Kert, Royaumes maures et Zénètes",
            key=f"adm_topic_{lang_code}",
        )
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            cnt_in = st.number_input(T["adm_count_lbl"], min_value=1, max_value=5, value=2, key=f"adm_cnt_{lang_code}")
        with ac2:
            mins_in = st.number_input(T["adm_mins_lbl"], min_value=5, max_value=240, value=30, key=f"adm_mins_{lang_code}")
        with ac3:
            auto_pub = st.checkbox(T["adm_auto_lbl"], value=True, key=f"adm_auto_{lang_code}")

        cycle_on = st.checkbox(T["adm_cycle_lbl"], value=st.session_state.auto_cycle_active, key=f"adm_cycle_{lang_code}")
        st.session_state.auto_cycle_active = cycle_on
        st.session_state.auto_cycle_minutes = int(mins_in)

        if st.button(T["adm_run_lbl"], key=f"adm_run_{lang_code}"):
            if not api_key:
                st.warning(T["api_missing"])
            else:
                with st.spinner(T["loading_lbl"]):
                    n_saved, s_mode, gen_list = run_knowledge_cycle(
                        topic_in, int(cnt_in), auto_pub, lang_code, T["name"],
                        f"{site_url}/?lang={lang_code}", FULL_KB, api_key,
                    )
                if gen_list:
                    st.success(f"{T['added_prefix']} ({len(gen_list)}) — {s_mode}")
                    FULL_KB = load_full_kb(api_key=api_key, key_sig=api_sig, target_lang_code=lang_code)
                else:
                    st.info(T["no_new_items"])

        pending_items = load_json_list(PENDING_FILE, get_secret)
        if pending_items:
            for p_idx, p_item in enumerate(list(pending_items)):
                p_uid = _pending_item_uid(p_item, p_idx)
                p_title = ensure_display_title(p_item.get("title"), site_dict=p_item, active_lang_code=lang_code, fallback_idx=p_idx + 1)
                tag_lbl = f"{T['upd_tag_prefix']}: {p_item.get('update_target_title')}" if p_item.get("action") == "update" else T["new_tag"]
                render_styled_card(title_txt=p_title, body_txt=p_item.get("fact", ""), badge_txt=tag_lbl)
                b_ap, b_ds = st.columns(2)
                with b_ap:
                    if st.button(T["approve_btn"], key=f"app_{p_uid}_{p_idx}_{lang_code}"):
                        apply_approved_entry_to_archive(p_item, get_secret)
                        rem = [x for i, x in enumerate(pending_items) if _pending_item_uid(x, i) != p_uid]
                        save_json_list(PENDING_FILE, rem, "Approve pending entry", get_secret)
                        st.rerun()
                with b_ds:
                    if st.button(T["discard_btn"], key=f"dis_{p_uid}_{p_idx}_{lang_code}"):
                        rem = [x for i, x in enumerate(pending_items) if _pending_item_uid(x, i) != p_uid]
                        save_json_list(PENDING_FILE, rem, "Discard pending entry", get_secret)
                        st.rerun()

        logs_list = load_publish_log_safe()
        if logs_list:
            for l_idx, lg in enumerate(reversed(logs_list[-8:])):
                l_title = ensure_display_title(lg.get("title"), site_dict=lg, active_lang_code=lang_code, fallback_idx=l_idx + 1)
                l_pack = localize_publish_pack(lg.get("pack", ""), lang_code, T["name"], api_key, _key_sig=api_sig)
                render_styled_card(title_txt=l_title, body_txt=l_pack, badge_txt=lg.get("timestamp", ""))
        else:
            st.caption(T["no_logs"])

    elif section == T["nav"][11]:
        st.subheader(T["nav"][11])
        sector_labels = [get_sector_label(s, lang_code) for s in RIF_SURVEY_SECTORS]
        sec_label_lbl = "Secteur" if lang_code == "fr" else ("القطاع" if lang_code == "ar" else "Sector")
        cands_lbl = "Candidats" if lang_code == "fr" else ("المرشحات" if lang_code == "ar" else "Candidates")
        scan_btn_lbl = "Lancer le scan satellitaire" if lang_code == "fr" else ("بدء المسح الفضائي" if lang_code == "ar" else "Run Satellite Scan")

        sel_sec_lbl = st.selectbox(sec_label_lbl, sector_labels, index=int(st.session_state.sat_sector_cursor) % len(sector_labels), key=f"sat_sec_sel_{lang_code}")
        sel_sec_idx = sector_labels.index(sel_sec_lbl)
        st.session_state.sat_sector_cursor = sel_sec_idx
        n_cands_in = st.number_input(cands_lbl, min_value=1, max_value=4, value=2, key=f"sat_cnt_{lang_code}")

        if st.button(scan_btn_lbl, key=f"sat_run_btn_{lang_code}"):
            with st.spinner(T["loading_lbl"]):
                created_c, s_mode = run_rif_satellite_scan(
                    sector_index=sel_sec_idx,
                    candidates_per_scan=int(n_cands_in),
                    gemini_key=api_key,
                    out_lang_code=lang_code,
                    promote_to_pending=False,
                    auto_publish_to_map=True,
                    kb_list=FULL_KB,
                )
            if created_c:
                st.success(f"{T['added_prefix']} ({len(created_c)}) — {s_mode}")
                FULL_KB = load_full_kb(api_key=api_key, key_sig=api_sig, target_lang_code=lang_code)
            else:
                st.info(T["no_new_items"])

        all_scans = filter_entries_for_lang(load_json_list(SAT_SURVEY_FILE, get_secret), lang_code)
        if all_scans:
            dem_lbl = "Altitude et pente" if lang_code == "fr" else ("الارتفاع والميل" if lang_code == "ar" else "DEM / Slope")
            stac_lbl = "Sentinel-2 / Radar Sentinel-1 / Landsat" if lang_code == "fr" else "Sentinel-2 / SAR / Landsat"
            for sc_idx, sc in enumerate(reversed(all_scans[-12:])):
                sc_title = ensure_display_title(sc.get("title"), site_dict=sc, active_lang_code=lang_code, fallback_idx=sc_idx + 1)
                sc_meta = [
                    (T["loc_prec_lbl"], f"{sc.get('lat', '')}, {sc.get('lon', '')}"),
                    (dem_lbl, f"{sc.get('elevation_m', 'N/D')} m | {sc.get('slope_deg', 'N/D')}°"),
                    (stac_lbl, f"S2: {sc.get('sentinel2_scenes', 0)} | S1: {sc.get('sentinel1_sar_scenes', 0)} | L8: {sc.get('landsat_scenes', 0)}"),
                ]
                render_styled_card(title_txt=sc_title, body_txt=sc.get("fact", ""), meta_lines=sc_meta)
        else:
            no_scan_msg = "Aucun scan satellitaire effectué pour cette langue. Cliquez sur « Lancer le scan satellitaire » pour démarrer." if lang_code == "fr" else ("لم يتم إجراء مسح فضائي لهذه اللغة بعد." if lang_code == "ar" else "No satellite scan run yet for this language.")
            st.info(no_scan_msg)

st.markdown('<div class="site-footer-box">', unsafe_allow_html=True)
f1, f2, f3 = st.columns((1.2, 2.0, 0.8))
with f1:
    st.link_button(T["support_btn"], gumroad_link, use_container_width=True)
with f2:
    nl_email = st.text_input(T["nl_ph"], placeholder=T["nl_ph"], key=f"nl_email_{lang_code}", label_visibility="collapsed")
with f3:
    if st.button(T["nl_btn"], key=f"nl_btn_{lang_code}", use_container_width=True):
        ok_sub, code_sub, _ = save_newsletter_subscriber(nl_email, lang_code)
        if not ok_sub:
            st.warning(T["invalid_email"])
        elif code_sub == "exists":
            st.info(T["exists_email"])
        else:
            st.success(T["sub_ok"])
st.markdown("</div>", unsafe_allow_html=True)

if st.session_state.scroll_target == "content":
    st.session_state.scroll_target = "none"
    components.html(
        """
        <script>
        (function() {
          try {
            const doc = window.parent && window.parent.document ? window.parent.document : document;
            const el = doc.getElementById("archive-content");
            if (el) el.scrollIntoView({behavior: "smooth", block: "start"});
          } catch (e) {}
        })();
        </script>
        """,
        height=0,
    )
