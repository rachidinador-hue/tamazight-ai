import streamlit as st
import folium
from streamlit_folium import st_folium
from gtts import gTTS
import requests
import io
import json
import os
from datetime import datetime
from google import genai

st.set_page_config(
    page_title="Greater Rif & Amazigh Global Portal | ⵜⴰⵏⴰⵢⴰ ⵜⴰⵎⵓⵟⵟⵓⵏⵜ",
    page_icon="ⵣ",
    layout="wide"
)

def get_amazigh_calendar():
    now = datetime.now()
    amazigh_year = now.year + 950 if (now.month > 1 or now.day >= 13) else now.year + 949
    month_seasons = {
        1: ("Yennayer (ⵉⵏⵏⴰⵢⵔ)", "بداية السنة الفلاحية الأمازيغية وإحياء الأرض"),
        2: ("Furar (ⴼⵓⵕⴰⵕ)", "موسم الأمطار الشتوية وتجديد ينابيع الريف"),
        3: ("Meɣres (ⵎⴰⵖⵔⵙ)", "انبعاث الربيع واخضرار جبال الريف (Tafsut)"),
        4: ("Ibrir (ⵉⴱⵔⵉⵔ)", "موسم الإزهار وتلقيح الأشجار المثمرة"),
        5: ("Mayyu (ⵎⴰⵢⵢⵓ)", "نضج السنابل وبدايات الحصاد المبكر"),
        6: ("Yunyu (ⵢⵓⵏⵢⵓ)", "موسم الحصاد والدرس (Anbddu)"),
        7: ("Yulyuz (ⵢⵓⵍⵢⵓⵣ)", "فصل الصيف وجني التين والثمار"),
        8: ("Ɣuct (ⵖⵓⵛⵜ)", "السمائم وجني العنب واللوز بالريف"),
        9: ("Cutanbir (ⵛⵓⵜⴰⵏⴱⵉⵔ)", "اعتدال الخريف (Amenzu n lexrif) وتهيئة التربة"),
        10: ("Ktuber (ⴽⵟⵓⴱⵕ)", "موسم الحرث والبذر (Tayuga)"),
        11: ("Nuwanbir (ⵏⵓⵡⴰⵏⴱⵉⵔ)", "جني الزيتون وعصره بالمعاصر التقليدية"),
        12: ("Dujanbir (ⴷⵓⵊⴰⵏⴱⵉⵔ)", "الليالي الشتوية والدفء العائلي حول الحكايات (Tiḥuja)")
    }
    m_name, m_desc = month_seasons.get(now.month, ("Yennayer", ""))
    return amazigh_year, m_name, m_desc

LANGUAGES = {
    "ar": {"name": "العربية", "tts": "ar", "dir": "rtl", "hero": "ⵣ البوابة العالمية للهوية الأمازيغية وتاريخ الريف الكبير", "sub": "منظومة أكاديمية ودبلوماسية ذاتية التوسع لتوثيق حضارة الريف أمام العالم والمؤسسات الدولية"},
    "zgh": {"name": "ⵜⴰⵎⴰⵣⵉⵖⵜ (Tifinagh / Tarifit)", "tts": "fr", "dir": "ltr", "hero": "ⵣ ⵜⴰⵡⵡⵓⵔⵜ ⵜⴰⵎⴰⴹⵍⴰⵏⵜ ⵏ ⵜⵎⴰⴳⵉⵜ ⴷ ⵓⵎⵣⵔⵓⵢ ⵏ ⴰⵔⵔⵉⴼ", "sub": "Aɣrab ussnan d udiblumasi i uḥraz n tmagit n Imaziɣen zdat n timura d tuddsiwin timaḍlanin"},
    "en": {"name": "English (UN Official)", "tts": "en", "dir": "ltr", "hero": "ⵣ Global Portal of Amazigh Identity & Greater Rif History", "sub": "Self-expanding academic & diplomatic reference documenting indigenous Rifian civilization for global institutions"},
    "fr": {"name": "Français (ONU / UNESCO)", "tts": "fr", "dir": "ltr", "hero": "ⵣ Portail Mondial de l'Identité Amazighe et de l'Histoire du Grand Rif", "sub": "Référence académique et institutionnelle documentant la civilisation autochtone rifaine"},
    "es": {"name": "Español (ONU / UNESCO)", "tts": "es", "dir": "ltr", "hero": "ⵣ Portal Global de la Identidad Amazigh e Historia del Gran Rif", "sub": "Referencia académica e institucional que documenta la civilización indígena rifeña"},
    "nl": {"name": "Nederlands", "tts": "nl", "dir": "ltr", "hero": "ⵣ Wereldportaal voor Amazigh Identiteit & Geschiedenis van de Grote Rif", "sub": "Wetenschappelijke en institutionele referentie voor de inheemse Riffijnse beschaving"},
    "de": {"name": "Deutsch", "tts": "de", "dir": "ltr", "hero": "ⵣ Weltportal für Amazigh-Identität & Geschichte des Großen Rif", "sub": "Wissenschaftliche und institutionelle Referenz für die indigene Kultur und Geschichte des Rif"}
}

def detect_browser_lang():
    try:
        accept_lang = st.context.headers.get("Accept-Language", "")
        if accept_lang:
            primary = accept_lang.split(",")[0].split("-")[0].lower()
            if primary in LANGUAGES:
                return primary
    except Exception:
        pass
    return "ar"

if "selected_lang" not in st.session_state:
    st.session_state.selected_lang = detect_browser_lang()

lang_code = st.session_state.selected_lang
lang_info = LANGUAGES[lang_code]
is_rtl = lang_info["dir"] == "rtl"
align = "right" if is_rtl else "left"
border_side = "right" if is_rtl else "left"
font_host = "fonts.googleapis" + ".com"
font_url = f"https://{font_host}/css2?family=Cairo:wght@400;600;700;900&family=Inter:wght@400;600;700&display=swap"

st.markdown(f"""
<style>
    @import url('{font_url}');
    html, body, [class*="css"] {{
        font-family: 'Cairo', 'Inter', sans-serif;
        direction: {lang_info['dir']};
        text-align: {align};
    }}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div {{
        background-color: #090e1a !important;
        color: #f8fafc !important;
    }}
    p, span, label, div, h1, h2, h3, h4, li {{
        color: #f8fafc;
    }}
    input, textarea, select, [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-testid="stChatInput"] textarea {{
        background-color: #1e293b !important;
        color: #ffffff !important;
        border: 1px solid #38bdf8 !important;
        border-radius: 10px !important;
    }}
    input::placeholder, textarea::placeholder {{
        color: #94a3b8 !important;
    }}
    div[data-baseweb="popover"], ul[role="listbox"], li[role="option"] {{
        background-color: #1e293b !important;
        color: #ffffff !important;
    }}
    li[role="option"]:hover {{
        background-color: #0284c7 !important;
    }}
    div[role="radiogroup"] label {{
        background-color: #162032 !important;
        border: 1px solid #334155 !important;
        padding: 8px 14px !important;
        border-radius: 12px !important;
        margin: 4px !important;
        color: #f8fafc !important;
    }}
    div[role="radiogroup"] label:has(input:checked) {{
        border: 2px solid #f59e0b !important;
        background-color: #1e3a8a !important;
    }}
    .stButton > button, .stDownloadButton > button {{
        background: linear-gradient(90deg, #0284c7, #0d9488) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: bold !important;
        padding: 0.55rem 1.2rem !important;
    }}
    [data-testid="stExpander"] {{
        background-color: #162032 !important;
        border: 1px solid #334155 !important;
        border-radius: 12px !important;
    }}
    pre, code {{
        background-color: #0f172a !important;
        color: #38bdf8 !important;
    }}
    [data-testid="stAlert"] {{
        background-color: #1e293b !important;
        border: 1px solid #f59e0b !important;
        color: #ffffff !important;
    }}
    [data-testid="stChatMessage"] {{
        background-color: #162032 !important;
        border: 1px solid #2d3b55 !important;
        border-radius: 14px !important;
        padding: 1rem !important;
    }}
    .hero-box {{
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 50%, #0f766e 100%);
        padding: 2.2rem 1.5rem;
        border-radius: 20px;
        color: #ffffff;
        text-align: center;
        margin-bottom: 1.5rem;
        box-shadow: 0 12px 30px rgba(0,0,0,0.45);
        border: 1px solid rgba(255,255,255,0.15);
        border-bottom: 5px solid #f59e0b;
    }}
    .hero-title {{
        font-size: 1.9rem;
        font-weight: 900;
        margin-bottom: 0.6rem;
        color: #ffffff !important;
    }}
    .hero-sub {{
        font-size: 1.05rem;
        color: #e2e8f0 !important;
        max-width: 850px;
        margin: 0 auto;
    }}
    .stat-card {{
        background: #162032;
        border-top: 4px solid #f59e0b;
        padding: 1rem;
        border-radius: 14px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.25);
        margin-bottom: 0.8rem;
        color: #f8fafc !important;
    }}
    .reading-card {{
        background: #162032;
        border: 1px solid #2d3b55;
        border-{border_side}: 6px solid #38bdf8;
        padding: 1.4rem;
        border-radius: 14px;
        margin-bottom: 1.1rem;
        line-height: 1.85;
        font-size: 1.05rem;
        color: #f1f5f9 !important;
    }}
    .tifinagh-badge {{
        background: rgba(245, 158, 11, 0.15);
        color: #fbbf24 !important;
        border: 1px solid rgba(245, 158, 11, 0.35);
        padding: 4px 14px;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
        margin-bottom: 10px;
    }}
</style>
""", unsafe_allow_html=True)
TIFINAGH_TO_LATIN = {
    'ⴰ': 'a', 'ⴱ': 'b', 'ⴳ': 'g', 'ⴳⵯ': 'gʷ', 'ⴷ': 'd', 'ⴹ': 'ḍ',
    'ⴻ': 'e', 'ⴼ': 'f', 'ⴽ': 'k', 'ⴽⵯ': 'kʷ', 'ⵀ': 'h', 'ⵃ': 'ḥ',
    'ⵄ': 'ɛ', 'ⵅ': 'x', 'ⵇ': 'q', 'ⵉ': 'i', 'ⵊ': 'j', 'ⵍ': 'l',
    'ⵎ': 'm', 'ⵏ': 'n', 'ⵓ': 'u', 'ⵔ': 'r', 'ⵕ': 'ṛ', 'ⵖ': 'ɣ',
    'ⵙ': 's', 'ⵚ': 'ṣ', 'ⵛ': 'c', 'ⵜ': 't', 'ⵟ': 'ṭ', 'ⵡ': 'w',
    'ⵢ': 'y', 'ⵣ': 'z', 'ⵥ': 'ẓ'
}
LATIN_TO_TIFINAGH = {v: k for k, v in TIFINAGH_TO_LATIN.items()}

COSMIC_TIMELINE = (
    {"era": "5.33M Years Ago", "title": "Geological Formation of the Rif Arc & Alboran Sea", "tifinagh": "ⴰⵔⵔⵉⴼ ⴷ ⵢⵉⵍⵍ ⴰⴳⵔⴰⴽⴰⵍ", "detail": "Opening of the Strait of Gibraltar after the Messinian Salinity Crisis, forging the Greater Rif mountain range as a natural Mediterranean bridge."},
    {"era": "175,000 BP", "title": "Oldest Continuous Human Settlement at Ifri n'Ammar (Afso)", "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ", "detail": "Documents 175,000 years of uninterrupted indigenous human presence in the Rif."},
    {"era": "82,000 BP", "title": "World's Oldest Symbolic Shell Jewelry", "tifinagh": "ⵜⵉⵥⵓⵏⵉⵏ ⵜⵉⵇⴱⵓⵔⵉⵏ ⵏ ⵉⵎⴰⵣⵉⵖⵏ", "detail": "Perforated Nassarius shell beads stained with red ochre discovered at Taforalt and Ifri n'Ammar, marking the dawn of human symbolic thought."},
    {"era": "15,000 BP", "title": "Deep Genetic Continuity (Taforalt Ancient DNA)", "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ ⴷ ⵓⵥⵓⵕ ⴰⵊⵉⵏⵉ", "detail": "Peer-reviewed genomics (Science & Nature) proves direct indigenous Amazigh continuity without population replacement."},
    {"era": "7,600 BP", "title": "Earliest Indigenous Agriculture at Ifri Oudadane (Amjaw)", "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷⵉ ⴰⵎⵊⴰⵡ", "detail": "Oldest domesticated lentils in North Africa, proving local agricultural innovation in the Rif."},
    {"era": "1st Millennium BCE", "title": "Sovereign Mauri Kingdoms (Rusaddir, Tazuda, Tingis)", "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵜⴰⵎⵓⵔⵉⵜ", "detail": "Independent Amazigh urban centers minting their own coinage and building megalithic tumuli along Oued Kert."},
    {"era": "710 CE", "title": "Emirate of Nekor in the Rif", "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵏ ⵏⴽⵓⵔ", "detail": "First independent medieval state in Morocco, commanding Mediterranean trade via Temsamane, Amjaw, and Melilla."},
    {"era": "1921 - 1926 CE", "title": "Confederal Republic of the Rif", "tifinagh": "ⵜⴰⴳⴷⵓⴷⴰ ⵏ ⴰⵔⵔⵉⴼ", "detail": "First modern constitutional anti-colonial republic in North Africa led by Mohamed Ben Abdelkrim El Khattabi."},
    {"era": "2026 & Beyond", "title": "Global Institutional Recognition & Digital Sovereignty", "tifinagh": "ⵜⴰⵏⴰⵢⴰ ⵜⴰⵎⵓⵟⵟⵓⵏⵜ ⵏ ⵜⵎⴰⵣⵉⵖⵜ", "detail": "Preserving Rifian heritage under UNDRIP & UNESCO frameworks and advancing Amazigh AI."}
)

MYTH_BUSTERS = (
    {
        "myth": "Myth: «Rifian coastal cities like Rusaddir (Melilla) and Tingis (Tangier) were founded by Phoenicians»",
        "tifinagh": "ⵔⵓⵚⴰⴷⵉⵔ ⴷ ⵜⴰⵣⵓⴷⴰ ⵏ ⵉⵎⴰⵣⵉⵖⵏ",
        "fact": "Archaeological excavations (INSAP) at Tazuda (Mount Gourougou), Rusaddir, and Oued Kert prove independent Mauri (Amazigh) cities minting native coins and continuous Neolithic habitation long before transient Phoenician trade.",
        "sources": "Youssef Bokbot (Protohistoire du Maroc); Gabriel Camps (1980); INSAP Reports"
    },
    {
        "myth": "Myth: «Amazigh populations migrated from outside North Africa»",
        "tifinagh": "ⴰⵥⵓⵕ ⴰⵊⵉⵏⵉ ⵏ ⵉⵎⴰⵣⵉⵖⵏ ⴷⵉ ⵜⴰⴼⵓⵖⴰⵍⵜ",
        "fact": "Ancient DNA studies in Science and Nature on Taforalt (15,000 BP) and Ifri Oudadane in Amjaw (7,600 BP) confirm deep local genetic continuity of indigenous North Africans without external replacement.",
        "sources": "van de Loosdrecht et al. (2018) Science; Simões et al. (2023) Nature"
    },
    {
        "myth": "Myth: «Fragmenting the Greater Rif from its natural linguistic continuum»",
        "tifinagh": "ⴰⵔⵔⵉⴼ ⴰⵎⵇⵇⵔⴰⵏ: ⵙⴳ ⵟⴰⵏⵊⴰ ⴰⵔ ⵜⵍⵎⵙⴰⵏ",
        "fact": "The Greater Rif forms an unbroken linguistic and historical sphere (Rifian-Zenati) stretching from Tangier, Achakar, and Ghomara in the west, through Al Hoceima, Nekor, Amjaw, Kert, and Melilla, to Taforalt, Beni Snous, and Trara (Tlemcen/Oran) in the east.",
        "sources": "Edmond Destaing (1907); Maarten Kossmann; Al-Bakri (1068)"
    }
)

ACADEMIC_CITATIONS = (
    {
        "topic": "Taforalt Ancient DNA & Indigenous Continuity (15,000 BP)",
        "apa": "van de Loosdrecht, M., Bouzouggar, A., Humphrey, L., Posth, C., Barton, N., Aximu-Petri, A., ... & Krause, J. (2018). Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations. Science, 360(6388), 548-552.",
        "bibtex": "@article{vandeloosdrecht2018,\n  title={Pleistocene North African genomes link Near Eastern and sub-Saharan African human populations},\n  author={van de Loosdrecht, Marieke and Bouzouggar, Abdeljalil and others},\n  journal={Science},\n  volume={360},\n  pages={548--552},\n  year={2018}\n}"
    },
    {
        "topic": "Ifri Oudadane (Amjaw) Earliest Agriculture in North Africa (7,600 BP)",
        "apa": "Morales, J., Pérez-Jordà, G., Peña-Chocarro, L., Zapata, L., Ruíz-Alonso, M., López-Sáez, J. A., & Linstädter, J. (2013). The origins of agriculture in North-West Africa: macro-botanical remains from Epipalaeolithic and Early Neolithic levels of Ifri Oudadane (Morocco). Journal of Archaeological Science, 40(6), 2659-2669.",
        "bibtex": "@article{morales2013ifri,\n  title={The origins of agriculture in North-West Africa: Ifri Oudadane},\n  author={Morales, Jacob and Linstadter, Jorg and others},\n  journal={Journal of Archaeological Science},\n  volume={40},\n  pages={2659--2669},\n  year={2013}\n}"
    },
    {
        "topic": "Ifri n'Ammar (Afso) 175,000 Years Occupation & 82,000 BP Shell Beads",
        "apa": "Nami, M., & Moser, J. (2010). La Grotte d'Ifri n'Ammar: Tome 2, Le Paléolithique Moyen. Reichert Verlag / INSAP.",
        "bibtex": "@book{nami2010ifri,\n  title={La Grotte d'Ifri n'Ammar: Le Paleolithique Moyen},\n  author={Nami, Mustapha and Moser, Johannes},\n  year={2010},\n  publisher={Reichert Verlag / INSAP}\n}"
    }
)

BASE_KB = (
    {"title": "Ifri Oudadane Cave (Amjaw)", "img_query": "Nador Morocco coast", "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷⵉ ⴰⵎⵊⴰⵡ", "fact": "Oldest domesticated lentils in North Africa (7,600 BP) on the Ait Said coast.", "tarifit": "Ifri Udadane di Amjaw yessken-d amezruy aqbur n Imaziɣen.", "sources": "Linstädter et al. (2012)", "lat": 35.2214, "lon": -3.1731},
    {"title": "Ifri n'Ammar Cave (Afso)", "img_query": "Rif mountains Morocco", "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ", "fact": "175,000 years of continuous human occupation & 82,000 BP shell beads.", "tarifit": "Ifri n Ɛemmar di Afsu seg 175,000 n iseggusa.", "sources": "INSAP / DAI", "lat": 34.7836, "lon": -3.0219},
    {"title": "Oued Kert Estuary & Tumuli", "img_query": "Rif valley Morocco", "tifinagh": "ⴰⵙⵉⴼ ⵏ ⴽⵔⵜ", "fact": "Indigenous Mauri megalithic tumuli along Oued Kert.", "tarifit": "Iɣzar n Kert d isemḍal n Imuriyen.", "sources": "Youssef Bokbot", "lat": 35.2189, "lon": -3.1536},
    {"title": "Beni Snous & Trara (Tlemcen/Oran)", "img_query": "Tlemcen mountains", "tifinagh": "ⴰⵢⵜ ⵙⵏⵓⵙ ⴷ ⵜⵔⴰⵔⴰ", "fact": "Eastern linguistic continuum of the Greater Rifian-Zenati sphere.", "tarifit": "Ayt Snus d Trara d amur seg Arrif ameqqran.", "sources": "Edmond Destaing (1907)", "lat": 34.6500, "lon": -1.5500},
    {"title": "Taforalt Cave (Grotte des Pigeons)", "img_query": "Taforalt", "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ", "fact": "15,000-year-old ancient DNA confirming direct indigenous continuity.", "tarifit": "Tafuɣalt di Ayt Iznassen tessken-d aẓuṛ ajini aqbur.", "sources": "Science (2018)", "lat": 34.8058, "lon": -2.4086},
    {"title": "Rusaddir & Tazuda Fortress (Gourougou)", "img_query": "Melilla la Vieja", "tifinagh": "ⵔⵓⵚⴰⴷⵉⵔ ⴷ ⵜⴰⵣⵓⴷⴰ", "fact": "Independent Mauri urban centers minting native coinage.", "tarifit": "Ruṣadir d Tazuda di Gurgur llan d timdinin n tgeldit tamurit.", "sources": "INSAP Reports", "lat": 35.2923, "lon": -2.9381},
    {"title": "Al-Mazamma / Emirate of Nekor", "img_query": "Al Hoceima bay", "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵏ ⵏⴽⵓⵔ", "fact": "Earliest independent medieval state in Morocco (710 CE).", "tarifit": "Tageldit n Nkur di Arrif tella d tamzwarut di Lmeɣrib.", "sources": "Al-Bakri (1068)", "lat": 35.1972, "lon": -3.8614},
    {"title": "Ghomara & Western Rif Mountains", "img_query": "Chefchaouen Rif", "tifinagh": "ⵉⵖⵎⴰⵔⵏ ⴷ ⴰⵔⵔⵉⴼ ⴰⵎⴰⵍⵓ", "fact": "Ancient Amazigh confederation spanning the western Rif mountains.", "tarifit": "Iɣmaren d tiqbilin tiqburin n Arrif amalu.", "sources": "Ibn Khaldun", "lat": 35.1688, "lon": -5.2636},
    {"title": "Tingis (Tangier) & Achakar Caves", "img_query": "Caves of Hercules Tangier", "tifinagh": "ⵟⵉⵏⵊⵉⵙ ⴷ ⴰⵛⵇⴰⵔ", "fact": "Western boundary of the ancient Rifian-Mauri sphere.", "tarifit": "Ṭanja d ifran n Acqar d amur seg umezruy aqbur.", "sources": "INSAP / Jodin (1958)", "lat": 35.7595, "lon": -5.9333}
)
@st.cache_data(ttl=604800, show_spinner=False)
def fetch_wikimedia_image(search_term):
    try:
        clean_term = next(iter(search_term.split("("))).strip()
        wiki_host = "commons.wikimedia" + ".org"
        wiki_api = f"https://{wiki_host}/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {clean_term}",
            "gsrnamespace": 6,
            "gsrlimit": 1,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": 640,
            "format": "json"
        }
        headers = {"User-Agent": "AmazighDigitalSovereigntyBot/1.0"}
        r = requests.get(wiki_api, params=params, headers=headers, timeout=5)
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        for p in pages.values():
            info_list = p.get("imageinfo", list())
            first_info = next(iter(info_list), None)
            if first_info:
                return first_info.get("thumburl") or first_info.get("url")
    except Exception:
        pass
    return None

def load_full_kb():
    combined = list(BASE_KB)
    if os.path.exists("archive_data.json"):
        try:
            with open("archive_data.json", "r", encoding="utf-8") as f:
                dynamic_items = json.load(f)
                if isinstance(dynamic_items, list):
                    combined.extend(dynamic_items)
        except Exception:
            pass
    return combined

def text_to_audio(text_content, tts_lang):
    try:
        clean = "".join(ch for ch in text_content if ord(ch) < 0x2D30 or ord(ch) > 0x2D7F)
        clean = clean.replace("*", "").replace("#", "")[:1200]
        if not clean.strip():
            return None
        tts = gTTS(text=clean, lang=tts_lang, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception:
        return None

@st.cache_data(ttl=86400, show_spinner=False)
def translate_ui_block(text_block, target_lang_name, _api_key):
    if not _api_key or target_lang_name.startswith("English"):
        return text_block
    try:
        client = genai.Client(api_key=_api_key)
        res = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=f"Translate the following academic text accurately into {target_lang_name}. Keep Tifinagh script intact and preserve scientific tone:\n\n{text_block}"
        )
        return res.text
    except Exception:
        return text_block

@st.cache_data(ttl=86400, show_spinner=False)
def generate_daily_briefing(date_str, target_lang_name, _api_key):
    if not _api_key:
        return None
    try:
        client = genai.Client(api_key=_api_key)
        prompt = f"""Today is {date_str}. Write a peer-reviewed daily research briefing in {target_lang_name} about Greater Rif & Amazigh history, archaeology, or intangible heritage:
1. Title in {target_lang_name} and Tifinagh.
2. Archaeological or genetic evidence refuting historical erasure of the Rif.
3. Authentic Rifian oral poetry (Izran) or proverb (Inzan) in Tifinagh & Tarifit with translation in {target_lang_name}.
4. Etymological analysis of an Amazigh place name in the Greater Rif."""
        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
        return res.text
    except Exception:
        return None

def tifinagh_to_latin(text):
    for t, l in sorted(TIFINAGH_TO_LATIN.items(), key=lambda x: -len(next(iter(x)))):
        text = text.replace(t, l)
    return text

def latin_to_tifinagh(text):
    text = text.lower()
    for l, t in sorted(LATIN_TO_TIFINAGH.items(), key=lambda x: -len(next(iter(x)))):
        text = text.replace(l, t)
    return text

FULL_KB = load_full_kb()
amz_year, amz_month, amz_season_desc = get_amazigh_calendar()

col_top1, col_top2 = st.columns((3, 1))
with col_top1:
    st.markdown(f"📅 **Assegwas Amaziɣ: {amz_year}** | **{amz_month}** — *{amz_season_desc}*")
with col_top2:
    chosen = st.selectbox(
        "🌍 Language / اللغة / ⵜⵓⵜⵍⴰⵢⵜ",
        options=list(LANGUAGES.keys()),
        format_func=lambda k: LANGUAGES[k]["name"],
        index=list(LANGUAGES.keys()).index(lang_code)
    )
    if chosen != st.session_state.selected_lang:
        st.session_state.selected_lang = chosen
        st.rerun()

st.markdown(f"""
<div class="hero-box">
    <div class="hero-title">{lang_info['hero']}</div>
    <div class="hero-sub">{lang_info['sub']}</div>
</div>
""", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown('<div class="stat-card"><b>🏛️ 175,000 Years</b><br>Ifri n\'Ammar (Afso) Continuous Habitation</div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="stat-card"><b>🧬 15,000 Years</b><br>Taforalt Direct Amazigh Genetic Continuity</div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="stat-card"><b>🌾 7,600 Years</b><br>Ifri Oudadane (Amjaw) Indigenous Agriculture</div>', unsafe_allow_html=True)
with c4:
    st.markdown(f'<div class="stat-card"><b>📡 {len(FULL_KB)} Sites</b><br>Self-Expanding Photo & Map Archive</div>', unsafe_allow_html=True)

api_key = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", ""))

section = st.radio(
    "🧭 Navigation",
    (
        "🤖 AI Academic Defender (Audio + Text)",
        "🗺️ Satellite Map & Photo Archive",
        "🎬 AI Documentary & Video Director",
        "⚖️ Misinformation & Bias Radar",
        "🏛️ UNESCO & UN Dossier Generator",
        "🛡️ Memory Shield (Debunking Myths)",
        "🎓 Academic Citations (APA / BibTeX)",
        "🎯 Interactive Heritage Quiz",
        "🌌 Cosmic & Civilizational Timeline",
        "🌐 Daily Observatory & Translator"
    ),
    horizontal=True,
    label_visibility="collapsed"
)

st.divider()
if section == "🤖 AI Academic Defender (Audio + Text)":
    st.subheader(f"🤖 AI Academic Defender ({lang_info['name']})")
    if not api_key:
        st.warning("Please configure GEMINI_API_KEY in Streamlit Secrets.")
    else:
        if "messages" not in st.session_state:
            st.session_state.messages = list()
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant":
                    audio_fp = text_to_audio(msg["content"], lang_info["tts"])
                    if audio_fp:
                        st.audio(audio_fp, format="audio/mp3")
        if prompt := st.chat_input("Ask any historical, legal, linguistic, or archaeological question..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                try:
                    client = genai.Client(api_key=api_key)
                    sys_prompt = f"""You are a fierce, rigorous academic historian, archaeologist, and international heritage expert representing the Greater Rif (from Tangier & Ghomara to Tlemcen & Beni Snous) and indigenous Amazigh identity before global institutions (UNESCO, UNPFII, universities).
Rules:
1. Respond fluently and authoritatively in {lang_info['name']}.
2. Dismantle historical falsifications aggressively with peer-reviewed evidence: 175,000 BP at Ifri n'Ammar (Afso), 82,000 BP shell beads, 15,000 BP Taforalt DNA, 7,600 BP agriculture at Ifri Oudadane (Amjaw), sovereign Mauri cities (Rusaddir, Tazuda, Oued Kert), Emirate of Nekor (710 CE).
3. Conclude every response with a strong summary in Tarifit and Tifinagh script.
Data: {json.dumps(list(FULL_KB) + list(MYTH_BUSTERS) + list(COSMIC_TIMELINE), ensure_ascii=False)}"""
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=f"{sys_prompt}\n\nQuestion: {prompt}"
                    )
                    st.markdown(response.text)
                    audio_fp = text_to_audio(response.text, lang_info["tts"])
                    if audio_fp:
                        st.audio(audio_fp, format="audio/mp3")
                    st.session_state.messages.append({"role": "assistant", "content": response.text})
                except Exception as e:
                    st.error(f"Error: {e}")

elif section == "🗺️ Satellite Map & Photo Archive":
    st.subheader(f"🗺️ High-Precision Satellite Map & Photo Archive ({len(FULL_KB)} Sites)")
    map_style = st.radio("Map Layer:", ("Satellite (قمر اصطناعي دقيق)", "Street & Terrain (خريطة التضاريس)"), horizontal=True)
    m = folium.Map(location=(35.15, -3.45), zoom_start=7, tiles="OpenStreetMap")
    if map_style.startswith("Satellite"):
        esri_host = "server.arcgisonline" + ".com"
        esri_tiles = f"https://{esri_host}/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}"
        folium.TileLayer(
            tiles=esri_tiles,
            attr="Esri World Imagery",
            name="Satellite",
            overlay=False,
            control=True
        ).add_to(m)
    for site in FULL_KB:
        popup_html = f"""
        <div style="width:230px; font-family:sans-serif; color:#0f172a;">
            <b style="color:#b45309;">{site.get('tifinagh', '')}</b><br>
            <b style="color:#0f172a;">{site.get('title', '')}</b><br>
            <small style="color:#334155;">{site.get('fact', '')}</small><br>
            <i style="color:#0369a1;">{site.get('tarifit', '')}</i>
        </div>
        """
        folium.Marker(
            location=(site["lat"], site["lon"]),
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=f"{site.get('title', '')} | {site.get('tifinagh', '')}",
            icon=folium.Icon(color="orange" if "date_added" in site else "red", icon="info-sign")
        ).add_to(m)
    st_folium(m, width=None, height=480, returned_objects=list())
    st.divider()
    search_kb = st.text_input("🔍 Search archive by site, tribe, or keyword (e.g., Amjaw, Taforalt, Nekor, Tlemcen):")
    filtered_kb = list(
        s for s in reversed(FULL_KB)
        if not search_kb or search_kb.lower() in (s.get("title", "") + s.get("fact", "") + s.get("tarifit", "")).lower()
    )
    for site in filtered_kb:
        badge = f"🆕 Added {site['date_added']} | " if "date_added" in site else ""
        img_url = fetch_wikimedia_image(site.get("img_query") or site.get("title", ""))
        col_img, col_txt = st.columns((1, 2))
        with col_img:
            if img_url:
                st.image(img_url, use_container_width=True)
            else:
                st.info(f"📍 {site.get('tifinagh', '')}")
        with col_txt:
            st.markdown(f"""
            <div class="reading-card">
                <span class="tifinagh-badge">{badge}{site.get('tifinagh', '')}</span>
                <h4>📍 {site.get('title', '')}</h4>
                <p>{site.get('fact', '')}</p>
                <p><i>Tarifit: {site.get('tarifit', '')}</i></p>
                <small style="color:#94a3b8;">📚 {site.get('sources', '')}</small>
            </div>
            """, unsafe_allow_html=True)

elif section == "🎬 AI Documentary & Video Director":
    st.subheader(f"🎬 AI Documentary Script & Visual Storyboard Generator ({lang_info['name']})")
    if api_key:
        vid_topic = st.text_input("Enter documentary topic (e.g., 7,600 Years of Agriculture in Amjaw, Emirate of Nekor, Taforalt DNA):")
        vid_duration = st.selectbox("Video Format:", ("Short Reel / TikTok (60 Seconds)", "YouTube Mini-Documentary (5 Minutes)"))
        if st.button("Generate Video Script & Storyboard 🎬") and vid_topic.strip():
            with st.spinner("Directing documentary script & visual prompts..."):
                client = genai.Client(api_key=api_key)
                v_prompt = f"""Create a professional documentary video production script in {lang_info['name']} for a {vid_duration} video about: {vid_topic}.
Include:
1. Compelling Title in {lang_info['name']} & Tifinagh.
2. Scene-by-Scene Breakdown (Visual description + AI Image/Video generation prompt in English + Voiceover narration in {lang_info['name']} AND Tarifit).
3. Cited archaeological/genetic sources."""
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=v_prompt)
                st.markdown(f'<div class="reading-card">{res.text}</div>', unsafe_allow_html=True)
                audio_fp = text_to_audio(res.text, lang_info["tts"])
                if audio_fp:
                    st.audio(audio_fp, format="audio/mp3")
                st.download_button("📥 Download Video Script", data=res.text, file_name="Rif_Documentary_Script.txt")
elif section == "⚖️ Misinformation & Bias Radar":
    st.subheader(f"⚖️ Academic Fact-Checker & Historical Distortion Radar ({lang_info['name']})")
    if api_key:
        suspect_text = st.text_area("Paste claim or text to audit:", height=130)
        if st.button("Audit & Dismantle Distortions ⵣ") and suspect_text.strip():
            with st.spinner("Auditing against archaeological, genetic, and historical records..."):
                client = genai.Client(api_key=api_key)
                audit_prompt = f"""Analyze the following text critically in {lang_info['name']}. Identify every historical, linguistic, or archaeological distortion regarding Amazigh or Greater Rifian identity, and provide a rigorous point-by-point scientific rebuttal citing peer-reviewed evidence. End with a Tarifit & Tifinagh summary:\n\n{suspect_text}"""
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=audit_prompt)
                st.markdown(f'<div class="reading-card">{res.text}</div>', unsafe_allow_html=True)
                st.download_button("📥 Download Rebuttal Report", data=res.text, file_name="Rif_Fact_Check_Rebuttal.txt")

elif section == "🏛️ UNESCO & UN Dossier Generator":
    st.subheader("🏛️ Official Dossier & Policy Brief Generator (UNESCO / UNPFII)")
    if api_key:
        dossier_type = st.selectbox(
            "Select Institutional Document Type:",
            (
                "UNESCO World Heritage Tentative Nomination (e.g., Ifri Oudadane, Ifri n'Ammar, Emirate of Nekor)",
                "UNESCO Intangible Cultural Heritage Dossier (Tarifit Language, Izran Oral Poetry, Traditional Water Systems)",
                "UNPFII / UN Human Rights Cultural & Linguistic Rights Policy Brief",
                "Academic Rebuttal Brief for International Journals & Museums"
            )
        )
        subject_input = st.text_input("Specify the site, heritage element, or issue:")
        target_un_lang = st.selectbox("Official Diplomatic Language:", ("English", "French", "Spanish", "Arabic"))
        if st.button("Generate Official Dossier ⵣ") and subject_input.strip():
            with st.spinner("Drafting formal institutional document..."):
                client = genai.Client(api_key=api_key)
                doc_prompt = f"""Draft a formal diplomatic and academic dossier in {target_un_lang} suitable for submission to {dossier_type}.
Subject: {subject_input}
Include: 1. Executive Summary (with Tifinagh header), 2. Archaeological & Genetic Justification, 3. UNDRIP (2007) & UNESCO (1972/2003) Legal Alignment, 4. Recommendations."""
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=doc_prompt)
                st.markdown(f'<div class="reading-card">{res.text}</div>', unsafe_allow_html=True)
                st.download_button("📥 Download Official Dossier (.txt)", data=res.text, file_name=f"Amazigh_Rif_Dossier_{datetime.now().strftime('%Y%m%d')}.txt")

elif section == "🛡️ Memory Shield (Debunking Myths)":
    st.subheader(f"🛡️ Memory Shield ({lang_info['name']})")
    for idx, m in enumerate(MYTH_BUSTERS):
        raw_text = f"**{m['myth']}**\n\n{m['fact']}\n\n*Sources: {m['sources']}*"
        translated = translate_ui_block(raw_text, lang_info["name"], api_key) if lang_code != "en" else raw_text
        st.markdown(f'<div class="reading-card"><span class="tifinagh-badge">{m["tifinagh"]}</span><br>{translated}</div>', unsafe_allow_html=True)
        st.download_button("📥 Download Fact Sheet", data=f"{m['tifinagh']}\n\n{translated}", file_name=f"Rif_Fact_{idx+1}.txt", key=f"dl_m_{idx}")

elif section == "🎓 Academic Citations (APA / BibTeX)":
    st.subheader("🎓 Peer-Reviewed Academic Citations for Researchers & Universities")
    for c in ACADEMIC_CITATIONS:
        st.markdown(f'<div class="reading-card"><b>📚 {c["topic"]}</b><br><br><b>APA 7th:</b> {c["apa"]}</div>', unsafe_allow_html=True)
        with st.expander("BibTeX Format"):
            st.code(c["bibtex"], language="bibtex")

elif section == "🎯 Interactive Heritage Quiz":
    st.subheader(f"🎯 Test Your Knowledge: Greater Rif & Amazigh Civilization ({lang_info['name']})")
    if api_key:
        if st.button("🎲 Generate New Challenge Question") or "quiz_data" not in st.session_state:
            with st.spinner("Preparing academic challenge..."):
                client = genai.Client(api_key=api_key)
                q_prompt = f"""Create 1 multiple-choice question in {lang_info['name']} about Greater Rif archaeology, genetics, or Tarifit/Tifinagh (e.g., Ifri Oudadane, Taforalt, Ifri n'Ammar, Nekor, Rusaddir, Tazuda).
Return ONLY valid JSON:
{{"question": "...", "options": ["A", "B", "C", "D"], "answer": "exact matching option string", "explanation": "detailed scientific explanation with Tifinagh"}}"""
                res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=q_prompt)
                txt = res.text.strip()
                if txt.startswith("```"):
                    txt = txt.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                try:
                    st.session_state.quiz_data = json.loads(txt)
                except Exception:
                    pass
        if "quiz_data" in st.session_state:
            qd = st.session_state.quiz_data
            st.markdown(f'<div class="reading-card"><h4>❓ {qd["question"]}</h4></div>', unsafe_allow_html=True)
            choice = st.radio("Choose your answer:", qd["options"], key="quiz_radio")
            if st.button("Verify Answer ⵣ"):
                if choice == qd["answer"]:
                    st.success(f"✅ Correct! {qd['explanation']}")
                else:
                    st.error(f"❌ Incorrect. The right answer is: {qd['answer']}\n\n{qd['explanation']}")

elif section == "🌌 Cosmic & Civilizational Timeline":
    st.subheader(f"🌌 Cosmic & Civilizational Timeline ({lang_info['name']})")
    for item in COSMIC_TIMELINE:
        raw_text = f"**{item['era']} — {item['title']}**\n\n{item['detail']}"
        translated = translate_ui_block(raw_text, lang_info["name"], api_key) if lang_code != "en" else raw_text
        st.markdown(f'<div class="reading-card"><span class="tifinagh-badge">{item["tifinagh"]}</span><br>{translated}</div>', unsafe_allow_html=True)

elif section == "🌐 Daily Observatory & Translator":
    today = datetime.now().strftime("%Y-%m-%d")
    st.subheader(f"📰 Daily Observatory — {today} ({lang_info['name']})")
    if api_key:
        if st.button("🔄 Generate New Briefing"):
            st.cache_data.clear()
        daily = generate_daily_briefing(today, lang_info["name"], api_key)
        if daily:
            st.markdown(f'<div class="reading-card">{daily}</div>', unsafe_allow_html=True)
    st.divider()
    st.subheader("🌐 AI Translator & Tifinagh Converter")
    if api_key:
        txt = st.text_area("Enter text in any language:", height=90)
        if st.button("Translate ⵣ") and txt.strip():
            client = genai.Client(api_key=api_key)
            res = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=f"Translate accurately into: 1. Tarifit (Rifian Amazigh Latin), 2. Standard Tifinagh (IRCAM), 3. {lang_info['name']}, 4. Arabic, 5. English:\n\n{txt}"
            )
            st.markdown(f'<div class="reading-card">{res.text}</div>', unsafe_allow_html=True)
    c_t1, c_t2 = st.columns(2)
    with c_t1:
        t_in = st.text_area("Tifinagh → Latin:", height=80)
        if t_in:
            st.success(tifinagh_to_latin(t_in))
    with c_t2:
        l_in = st.text_area("Latin → Tifinagh:", height=80)
        if l_in:
            st.success(latin_to_tifinagh(l_in))

st.divider()
gm_user = "rachidiverse2"
gm_domain = "gumroad" + ".com"
gm_slug = "yzuzs"
gumroad_link = f"https://{gm_user}.{gm_domain}/l/{gm_slug}"

col_sup1, col_sup2 = st.columns((1, 1))
with col_sup1:
    st.markdown(f"""
    <div class="reading-card" style="border-color: #f59e0b; text-align: center;">
        <span class="tifinagh-badge">ⵣ ⵜⴰⵡⵉⵣⴰ ⴷ ⵓⵙⵏⴰⵍ — SUPPORT THE ARCHIVE</span>
        <h4>💎 ساهم في استمرار الأرشيف وتطوير الذكاء الاصطناعي الأمازيغي</h4>
        <p>Support independent Rifian & Amazigh historical research, open-access digital preservation, and multilingual AI.</p>
        <a href="{gumroad_link}" target="_blank" style="display:inline-block; background:linear-gradient(90deg, #f59e0b, #d97706); color:#090e1a; font-weight:900; padding:12px 24px; border-radius:12px; text-decoration:none; margin-top:8px;">
            💛 Support Now / ادعم المشروع الآن ⵣ
        </a>
    </div>
    """, unsafe_allow_html=True)

with col_sup2:
    st.markdown("""
    <div class="reading-card" style="border-color: #38bdf8; text-align: center;">
        <span class="tifinagh-badge">📢 ⴰⵙⵓⵙⵙⵏ — ADVERTISING & SPONSORSHIP</span>
        <h4>🏛️ مساحة إشهارية للمؤسسات، دور النشر، والشركات</h4>
        <p>Reach researchers, universities, and the global Rifian & Amazigh diaspora across Europe, North America, and North Africa.</p>
        <p style="color:#fbbf24; font-weight:bold;">📩 للإشهار والرعاية الرسمية / Sponsor Inquiries: rachidiverse2@gmail.com</p>
    </div>
    """, unsafe_allow_html=True)
