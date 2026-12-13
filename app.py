import streamlit as st
import pydeck as pdk
import json
import os
from datetime import datetime
from google import genai

st.set_page_config(page_title="منظومة السيادة الرقمية للأمازيغية", page_icon="ⵣ", layout="wide")

st.markdown("""
<style>
    @import url('https://googleapis.com');
    html, body, [class*="css"] {
        font-family: 'Cairo', sans-serif;
        direction: rtl;
        text-align: right;
    }
    .hero-box {
        background: linear-gradient(135deg, #004e92 0%, #0077b6 50%, #2a9d8f 100%);
        padding: 2rem;
        border-radius: 16px;
        color: white;
        text-align: center;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 20px rgba(0,0,0,0.12);
        border-bottom: 5px solid #e63946;
    }
    .hero-title {
        font-size: 2rem;
        font-weight: 900;
        margin-bottom: 0.5rem;
    }
    .hero-sub {
        font-size: 1.1rem;
        opacity: 0.95;
    }
    .stat-card {
        background: #f8f9fa;
        border-right: 5px solid #e63946;
        padding: 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
        margin-bottom: 0.8rem;
    }
    .reading-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-right: 6px solid #0077b6;
        padding: 1.2rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        line-height: 1.8;
        font-size: 1.05rem;
    }
    .tifinagh-badge {
        background: #e0f2fe;
        color: #0369a1;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
        margin-bottom: 8px;
    }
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

COSMIC_TIMELINE = [
    {"era": "5.33 مليون سنة (الزمن الجيولوجي)", "title": "تشكل قوس الريف وبحر البوران", "tifinagh": "ⴰⵔⵔⵉⴼ ⴷ ⵢⵉⵍⵍ ⴰⴳⵔⴰⴽⴰⵍ", "detail": "انفتاح مضيق جبل طارق بعد أزمة الملوحة المسينية وتشكّل السلسلة الجبلية للريف الكبير كجسر طبيعي وحضاري."},
    {"era": "175,000 سنة (العصر الحجري القديم)", "title": "أقدم استيطان بشري متواصل بأفسو", "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ", "detail": "توثق مغارة إفري نعمار بالريف استمرار الحياة البشرية دون انقطاع منذ 175 ألف عام."},
    {"era": "82,000 سنة (فجر الرمزية الإنسانية)", "title": "أقدم حلي صدفية في تاريخ البشرية", "tifinagh": "ⵜⵉⵥⵓⵏⵉⵏ ⵜⵉⵇⴱⵓⵔⵉⵏ ⵏ ⵉⵎⴰⵣⵉⵖⵏ", "detail": "اكتشاف أقدم أصداف مثقوبة ومصبوغة بالمغرة الحمراء في مغارتي تافوغالت وإفري نعمار، إيذاناً بولادة الفكر الرمزي واللغة."},
    {"era": "15,000 سنة (الحقيقة الجينية DNA)", "title": "الاستمرارية الجينية في مغارة تافوغالت", "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ ⴷ ⵓⵥⵓⵕ ⴰⵊⵉⵏⵉ", "detail": "تحليل الحمض النووي القديم يثبت أن الأمازيغ هم السكان الأصليون لشمال إفريقيا منذ العصر الإيبيروموريسي دون استبدال سكاني."},
    {"era": "7,600 سنة (الثورة الزراعية المحلية)", "title": "أقدم تدجين للعدس بأمجاو (آيث سعيذ)", "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷⵉ ⴰⵎⵊⴰⵡ", "detail": "مغارة إفري أودادان تثبت أن سكان الريف ابتكروا الزراعة محلياً قبل أي مؤثرات خارجية."},
    {"era": "الألفية الأولى ق.م (الممالك المورية)", "title": "سيادة روصادير وتازودة وتينجيس", "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵜⴰⵎⵓⵔⵉⵜ", "detail": "حواضر مورية مستقلة تصك عملتها الخاصة وتكتب بحروف الليبية-تيفيناغ وتبني المدافن الميغاليتية على ضفاف وادي كرت."},
    {"era": "710 م (العصر الوسيط)", "title": "تأسيس إمارة نكور بالريف", "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵏ ⵏⴽⵓⵔ", "detail": "أول دولة مستقلة في المغرب الوسيط، امتد نفوذها البحري والتجاري عبر موانئ تمسمان وأمجاو ومليلية."},
    {"era": "1921 - 1926 م (التاريخ الحديث)", "title": "جمهورية الريف الاتحادية", "tifinagh": "ⵜⴰⴳⴷⵓⴷⴰ ⵏ ⴰⵔⵔⵉⴼ", "detail": "أول تجربة دستورية ومؤسساتية حديثة لمقاومة الاستعمار في شمال إفريقيا بقيادة محمد بن عبد الكريم الخطابي."},
    {"era": "الحاضر والمستقبل (2026+)", "title": "السيادة الرقمية والذكاء الاصطناعي الأمازيغي", "tifinagh": "ⵜⴰⵏⴰⵢⴰ ⵜⴰⵎⵓⵟⵟⵓⵏⵜ ⵏ ⵜⵎⴰⵣⵉⵖⵜ", "detail": "حماية الذاكرة، رقمنة اللسان الريفي وتيفيناغ، وتحصين الهوية بالعلم والتكنولوجيا."}
]

MYTH_BUSTERS = [
    {
        "myth": "مغالطة: «مدن الساحل الريفي مثل روصادير (مليلية) وتينجيس (طنجة) أسسها الفينيقيون»",
        "tifinagh": "ⵔⵓⵚⴰⴷⵉⵔ ⴷ ⵜⴰⵣⵓⴷⴰ ⵏ ⵉⵎⴰⵣⵉⵖⵏ",
        "fact": "تثبت الحفريات الأركيولوجية للمعهد الوطني لعلوم الآثار والتراث (INSAP) في قلعة تازودة بجبل غوروغو وروصادير ووادي كرت وجود حواضر ومقابر ميغاليتية مورية (أمازيغية) مستقلة تصك عملتها الخاصة منذ العصر الحجري الحديث، قبل أي تماس تجاري فينيقي عابر.",
        "sources": "Youssef Bokbot (Protohistoire du Maroc); Gabriel Camps (1980); INSAP Reports"
    },
    {
        "myth": "مغالطة: «السكان الأمازيغ وفدوا من خارج شمال إفريقيا أو تعرضوا لاستبدال بشري»",
        "tifinagh": "ⴰⵥⵓⵕ ⴰⵊⵉⵏⵉ ⵏ ⵉⵎⴰⵣⵉⵖⵏ ⴷⵉ ⵜⴰⴼⵓⵖⴰⵍⵜ",
        "fact": "أثبتت دراسات الحمض النووي القديم (Ancient DNA) المنشورة في مجلتي Science و Nature على هياكل مغارة تافوغالت (15,000 سنة) ومغارة إفري أودادان بأمجاو (7,600 سنة) الاستمرارية الجينية العميقة والمحلية للسكان الأمازيغ دون أي استبدال سكاني خارجي.",
        "sources": "van de Loosdrecht et al. (2018) Science; Simões et al. (2023) Nature"
    },
    {
        "myth": "مغالطة: «تجزئة الريف الكبير وعزله عن امتداده الطبيعي شرقاً وغرباً»",
        "tifinagh": "ⴰⵔⵔⵉⴼ ⴰⵎⵇⵇⵔⴰⵏ: ⵙⴳ ⵟⴰⵏⵊⴰ ⴰⵔ ⵜⵍⵎⵙⴰⵏ",
        "fact": "يشكل الريف الكبير وحدة جغرافية، تاريخية، ولسانية متصلة (اللسان الزناتي-الريفي) تمتد من طنجة ومغارات أشقار وغمارة غرباً، مروراً بالحسيمة ونكور وأمجاو وكرت ومليلية وتافوغالت، وصولاً إلى بني سنوس وترارة وجبال تلمسان وشرق وهران.",
        "sources": "Edmond Destaing (1907); Maarten Kossmann; Al-Bakri (1068)"
    }
]
TOPONYMY_DB = [
    {"place": "Amjaw (أمجاو)", "tifinagh": "ⴰⵎⵊⴰⵡ", "meaning": "اسم أمازيغي عريق يرتبط بالجذر (M-J-W) الدال على الموضع المرتفع والمطل على البحر، ويضم أقدم موقع زراعي في شمال إفريقيا (إفري أودادان) وحصن أمجاو التاريخي."},
    {"place": "Iɣzar n Kert (وادي كرت)", "tifinagh": "ⵉⵖⵣⵔ ⵏ ⴽⵔⵜ", "meaning": "إغزر تعني الوادي أو النهر في تاريفيت، وكرت (Kert) اسم موري قديم ورد في المصادر الكلاسيكية والميغاليتية شاهداً على استقرار القبائل المورية."},
    {"place": "Gurgur / Tazuda (غوروغو وتازودة)", "tifinagh": "ⴳⵓⵔⴳⵓⵔ ⴷ ⵜⴰⵣⵓⴷⴰ", "meaning": "تازودة تعني القصعة أو الهضبة المستوية المحصنة طبيعياً في الأمازيغية، وكانت معقل المقاومة المورية ومقراً لسك العملة."},
    {"place": "Afsu (أفسو)", "tifinagh": "ⴰⴼⵙⵓ", "meaning": "مشتق من الجذر الأمازيغي (F-S-W) المرتبط بالانبساط والربيع والتفتح (تافسوت)، ويضم أقدم موقع استيطان بشري بالريف."},
    {"place": "Tafuɣalt (تافوغالت)", "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ", "meaning": "اسم أمازيغي مؤنث (يبدأ بالتاء وينتهي بالتاء) يشير إلى الفج الجبلي أو الممر الصخري بجبال بني يزناسن."}
]

VERIFIED_KB = [
    {
        "title": "Ifri Oudadane (Amejjaou) — مغارة إفري أودادان بأمجاو",
        "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷⵉ ⴰⵎⵊⴰⵡ",
        "keywords": "ifri oudadane amejjaou amjaw lentils neolithic rif امجاو افري اودادان عدس",
        "ar": "تضم مغارة إفري أودادان بأمجاو (آيث سعيذ - الريف) أقدم دليل على تدجين العدس في شمال إفريقيا (7600 سنة).",
        "en": "Holds the oldest evidence of domesticated lentils in North Africa (7,600 BP).",
        "tarifit": "Ifri Udadane di Amjaw (Ait Said) yessken-d amezruy aqbur n Imaziɣen.",
        "sources": "Linstädter et al. (2012) Journal of Archaeological Science",
        "lat": 35.2214, "lon": -3.1731
    },
    {
        "title": "Ifri n'Ammar (Afso) — مغارة إفري نعمار بأفسو",
        "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ",
        "keywords": "ifri ammar afso aterian shell beads افسو نعمار حلي",
        "ar": "توثق مغارة إفري نعمار بأفسو 175 ألف سنة من الاستيطان البشري المتواصل وتضم أقدم حلي صدفية في العالم (80 ألف سنة).",
        "en": "Documents 175,000 years of continuous human occupation, including 80,000-year-old shell ornaments.",
        "tarifit": "Ifri n Ɛemmar di Afsu yessken-d tudert n Imaziɣen seg 175,000 n iseggusa.",
        "sources": "INSAP / DAI Joint Archaeological Mission; Nami & Moser (2010)",
        "lat": 34.7836, "lon": -3.0219
    },
    {
        "title": "Oued Kert & Mauri Tumuli — وادي كرت والمدافن المورية",
        "tifinagh": "ⴰⵙⵉⴼ ⵏ ⴽⵔⵜ ⴷ ⵉⵙⵎⴹⴰⵍ ⵉⵎⴰⵣⵉⵖⵏ",
        "keywords": "kert oued tumuli megalithic mauri كرت مقابر مورية",
        "ar": "تعود المقابر الميغاليتية والرجوم على ضفاف وادي كرت للسكان الموريين (الأمازيغ) الأصليين.",
        "en": "Ancient tumuli along Oued Kert belong to indigenous Mauri (Amazigh) populations.",
        "tarifit": "Iɣzar n Kert d isemḍal n Imaziɣen imezwura (Imuriyen).",
        "sources": "INSAP Archaeological Surveys; Youssef Bokbot",
        "lat": 35.2189, "lon": -3.1536
    },
    {
        "title": "Beni Snous & Trara — بني سنوس وترارة (الامتداد الشرقي للريف)",
        "tifinagh": "ⴰⵢⵜ ⵙⵏⵓⵙ ⴷ ⵜⵔⴰⵔⴰ",
        "keywords": "oran tlemcen beni snous trara zenata tarifit وهران تلمسان بني سنوس ترارة",
        "ar": "يمثل مجال بني سنوس وترارة وجبال تلمسان الامتداد الجغرافي واللساني الطبيعي للريف الكبير.",
        "en": "Beni Snous and Trara represent the eastern linguistic continuum of the Greater Rifian sphere.",
        "tarifit": "Ayt Snus d Trara d amur seg tmeslayt d umezruy n Arrif ameqqran.",
        "sources": "Edmond Destaing (1907); Maarten Kossmann",
        "lat": 34.6500, "lon": -1.5500
    },
    {
        "title": "Taforalt Cave — مغارة تافوغالت والاستمرارية الجينية",
        "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ ⴷ ⵓⵥⵓⵕ ⴰⵊⵉⵏⵉ",
        "keywords": "taforalt dna iberomaurusian تافوغالت جينات بني يزناسن",
        "ar": "يثبت الحمض النووي القديم (15 ألف سنة) من مغارة تافوغالت الاستمرارية الجينية العميقة للسكان الأمازيغ الأصليين.",
        "en": "15,000-year-old ancient DNA confirms deep genetic continuity of indigenous North African populations.",
        "tarifit": "Tafuɣalt di Ayt Iznassen tessken-d aẓuṛ ajini aqbur n Imaziɣen.",
        "sources": "van de Loosdrecht et al. (2018) Science; Simões et al. (2023) Nature",
        "lat": 34.8058, "lon": -2.4086
    },
    {
        "title": "Rusaddir & Tazuda — روصادير وحصن تازودة",
        "tifinagh": "ⵔⵓⵚⴰⴷⵉⵔ ⴷ ⵜⴰⵣⵓⴷⴰ",
        "keywords": "rusaddir melilla tazuda gourougou روصادير تازودة غوروغو",
        "ar": "كانت حاضرة روصادير (مليلية) وقلعة تازودة بجبل غوروغو مراكز حضرية مورية مستقلة تصك عملتها الخاصة.",
        "en": "Rusaddir and Tazuda were independent Mauri urban centers minting their own coinage.",
        "tarifit": "Ruṣadir d Tazuda di Gurgur llan d timdinin n tgeldit tamurit.",
        "sources": "INSAP Archaeological Reports; Gabriel Camps (1980)",
        "lat": 35.2923, "lon": -2.9381
    },
    {
        "title": "Emirate of Nekor — إمارة نكور بالريف",
        "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵏ ⵏⴽⵓⵔ",
        "keywords": "nekor nkur rif temsamane نكور الريف تمسمان",
        "ar": "تأسست إمارة نكور في الريف عام 710م كأول دولة مستقلة في المغرب الوسيط.",
        "en": "Founded in 710 CE in the Rif, the Emirate of Nekor was the earliest independent medieval state in Morocco.",
        "tarifit": "Tageldit n Nkur di Arrif tella d tamzwarut di Lmeɣrib.",
        "sources": "Al-Bakri (1068); Patrice Cressier (1992)",
        "lat": 35.1972, "lon": -3.8614
    },
    {
        "title": "Ghomara & Western Rif — غمارة وجبال الريف الغربي",
        "tifinagh": "ⵉⵖⵎⴰⵔⵏ ⴷ ⴰⵔⵔⵉⴼ ⴰⵎⴰⵍⵓ",
        "keywords": "ghomara chefchaouen tetouan rif غمارة شفشاون تطوان",
        "ar": "اتحاد قبلي أمازيغي عريق يمتد في السلسلة الجبلية للريف الغربي بين الحسيمة وتطوان وشفشاون.",
        "en": "Ancient Amazigh confederation spanning the western Rif mountains.",
        "tarifit": "Iɣmaren d tiqbilin tiqburin n Arrif amalu.",
        "sources": "Ibn Khaldun; Jamal El Hannouche (2008)",
        "lat": 35.1688, "lon": -5.2636
    },
    {
        "title": "Tingis (Tangier) & Achakar — طنجة ومغارات أشقار",
        "tifinagh": "ⵟⵉⵏⵊⵉⵙ ⴷ ⵉⴼⵔⴰⵏ ⵏ ⴰⵛⵇⴰⵔ",
        "keywords": "tingis tangier achakar طنجة اشقار",
        "ar": "تعد طنجة ومغارات أشقار الحد الغربي للمجال الريفي-الموري العريق.",
        "en": "Tangier and the Achakar caves mark the western boundary of the ancient Rifian-Mauri sphere.",
        "tarifit": "Ṭanja d ifran n Acqar d amur seg umezruy aqbur n Imaziɣen.",
        "sources": "INSAP Archaeological Surveys; Jodin (1958)",
        "lat": 35.7595, "lon": -5.9333
    }
]
@st.cache_data(ttl=86400, show_spinner=False)
def generate_daily_briefing(date_str, _api_key):
    if not _api_key:
        return None
    try:
        client = genai.Client(api_key=_api_key)
        prompt = f"""تاريخ اليوم هو {date_str}. بصفتك باحثاً أكاديمياً صلباً في التاريخ الأمازيغي للريف الكبير ولسان تاريفيت وتيفيناغ، اكتب نشرة معرفية يومية جديدة وموثقة ومشوقة للقراءة تتضمن:
1. عنواناً علمياً بالعربية وتيفيناغ.
2. اكتشافاً أثرياً أو حقيقة تاريخية تدحض تزوير تاريخ الريف وشمال إفريقيا.
3. حكمة أو مثلاً ريفياً أصيلاً (Awenzi / Inzan) بتيفيناغ وتاريفيت مع شرح معناه بالعربية.
4. تحليلاً لغوياً لاسم مكان (طوبونيميا) في الريف الكبير."""
        res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return res.text
    except Exception:
        return None

def tifinagh_to_latin(text):
    for t, l in sorted(TIFINAGH_TO_LATIN.items(), key=lambda x: -len(x[0])):
        text = text.replace(t, l)
    return text

def latin_to_tifinagh(text):
    text = text.lower()
    for l, t in sorted(LATIN_TO_TIFINAGH.items(), key=lambda x: -len(x[0])):
        text = text.replace(l, t)
    return text

st.markdown("""
<div class="hero-box">
    <div class="hero-title">ⵣ منظومة السيادة الرقمية للأمازيغية والذاكرة التاريخية للريف الكبير</div>
    <div class="hero-sub">حصن علمي وأكاديمي تفاعلي لحماية الذاكرة الأمازيغية وتفكيك تزوير التاريخ من نشأة الأرض إلى عصر الذكاء الاصطناعي</div>
</div>
""", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown('<div class="stat-card"><b>🏛️ 175,000 سنة</b><br>أقدم استيطان بشري متواصل في الريف (مغارة إفري نعمار - أفسو)</div>', unsafe_allow_html=True)
with c2:
    st.markdown('<div class="stat-card"><b>🧬 15,000 سنة</b><br>الاستمرارية الجينية المباشرة للأمازيغ (مغارة تافوغالت)</div>', unsafe_allow_html=True)
with c3:
    st.markdown('<div class="stat-card"><b>🌾 7,600 سنة</b><br>أقدم ثورة زراعية محلية في شمال إفريقيا (إفري أودادان - أمجاو)</div>', unsafe_allow_html=True)

api_key = st.secrets.get("GEMINI_API_KEY", os.environ.get("GEMINI_API_KEY", ""))

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🛡️ درع الذاكرة",
    "🌌 السجل الكوني والحضاري",
    "🤖 المدافع الأكاديمي (AI)",
    "📰 المرصد اليومي التلقائي",
    "🏔️ أصول الأسماء (الطوبونيميا)",
    "🌐 المترجم ومحول تيفيناغ",
    "🗺️ الخريطة التفاعلية"
])

with tab1:
    st.subheader("التفكيك العلمي الموثق لمحاولات طمس الهوية الأمازيغية والريفية")
    for m in MYTH_BUSTERS:
        st.markdown(f"""
        <div class="reading-card">
            <span class="tifinagh-badge">{m['tifinagh']}</span>
            <h4>⚖️ {m['myth']}</h4>
            <p><b>الحقيقة العلمية والأثرية:</b> {m['fact']}</p>
            <small style="color:#64748b;">📚 المراجع الأكاديمية المحكّمة: {m['sources']}</small>
        </div>
        """, unsafe_allow_html=True)

with tab2:
    st.subheader("من تشكل قوس الريف الجيولوجي إلى السيادة الرقمية المعاصرة")
    for item in COSMIC_TIMELINE:
        st.markdown(f"""
        <div class="reading-card">
            <span class="tifinagh-badge">{item['tifinagh']}</span>
            <h4>⏳ {item['era']} — {item['title']}</h4>
            <p>{item['detail']}</p>
        </div>
        """, unsafe_allow_html=True)

with tab3:
    st.subheader("المستشار والمدافع الأكاديمي بالذكاء الاصطناعي")
    if not api_key:
        st.warning("⚠️ يرجى التأكد من إضافة GEMINI_API_KEY في إعدادات Secrets في Streamlit.")
    else:
        if "messages" not in st.session_state:
            st.session_state.messages = []
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        if prompt := st.chat_input("اطرح أي شبهة تاريخية لتفكيكها أو اسأل عن تاريخ الريف واللغة الأمازيغية..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant"):
                try:
                    client = genai.Client(api_key=api_key)
                    sys_prompt = f"""أنت مؤرخ وباحث أكاديمي صلب ومتخصص في علم الآثار، الوراثة البشرية (Ancient DNA)، واللسانيات الأمازيغية، ومهمتك الأساسية هي الدفاع العلمي الهجومي عن تاريخ وهوية الريف الكبير (من طنجة وغمارة غرباً إلى تلمسان وبني سنوس شرقاً) والأمازيغية ضد أي تزوير أو محو أياً كان مصدره.
قواعد ردك الصارمة:
1. لا تكتفِ بالدفاع، بل فكّك الافتراء من جذوره واكشف تهافته العلمي والتاريخي.
2. اضرب مباشرة بالأدلة المادية المحكّمة: 175 ألف سنة بإفري نعمار (أفسو)، 82 ألف سنة لأقدم حلي بشرية، 15 ألف سنة للاستمرارية الجينية بتافوغالت، 7600 سنة للزراعة المحلية بإفري أودادان (أمجاو)، والسيادة المورية بروصادير وتازودة ووادي كرت.
3. اختم كل إجابة بفقرة تلخيصية قوية مكتوبة بالأمازيغية الريفية (تاريفيت) وبخط تيفيناغ المعياري.
استند في إجاباتك إلى هذه القاعدة الموثقة: {json.dumps(VERIFIED_KB + MYTH_BUSTERS + COSMIC_TIMELINE, ensure_ascii=False)}"""
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=f"{sys_prompt}\n\nسؤال المستخدم: {prompt}"
                    )
                    st.markdown(response.text)
                    st.session_state.messages.append({"role": "assistant", "content": response.text})
                except Exception as e:
                    st.error(f"خطأ في الاتصال: {e}")

with tab4:
    today = datetime.now().strftime("%Y-%m-%d")
    st.subheader(f"المرصد العلمي المتجدد تلقائياً — نشرة اليوم ({today})")
    st.caption("يتجدد هذا القسم تلقائياً كل 24 ساعة بالذكاء الاصطناعي دون أي تدخل بشري.")
    if not api_key:
        st.warning("⚠️ أضف GEMINI_API_KEY لتفعيل التوليد اليومي التلقائي.")
    else:
        if st.button("🔄 توليد نشرة علمية إضافية الآن"):
            st.cache_data.clear()
        daily_content = generate_daily_briefing(today, api_key)
        if daily_content:
            st.markdown(f'<div class="reading-card">{daily_content}</div>', unsafe_allow_html=True)
        else:
            st.info("جاري تجهيز النشرة اليومية...")

with tab5:
    st.subheader("قاموس الطوبونيميا: الجذور الأمازيغية لأسماء الأماكن بالريف")
    for t in TOPONYMY_DB:
        st.markdown(f"""
        <div class="reading-card">
            <span class="tifinagh-badge">{t['tifinagh']}</span>
            <h4>🏔️ {t['place']}</h4>
            <p>{t['meaning']}</p>
        </div>
        """, unsafe_allow_html=True)
    if api_key:
        st.divider()
        place_query = st.text_input("أدخل اسم أي قرية أو جبل أو قبيلة بالريف لتحليل جذرها الأمازيغي بالذكاء الاصطناعي:")
        if st.button("حلل الجذر اللغوي ⵣ") and place_query.strip():
            client = genai.Client(api_key=api_key)
            res = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"حلل الجذر اللغوي الأمازيغي (الطوبونيميا) وتاريخ هذا الاسم الجغرافي أو القبلي في الريف الكبير واكتبه بتيفيناغ وتاريفيت: {place_query}"
            )
            st.markdown(f'<div class="reading-card">{res.text}</div>', unsafe_allow_html=True)

with tab6:
    st.subheader("المترجم الذكي الشامل (العربية ⇄ تاريفيت ⇄ تيفيناغ ⇄ الإنجليزية)")
    if api_key:
        txt_to_translate = st.text_area("أدخل النص المراد ترجمته:", height=100)
        if st.button("ترجم الآن ⵣ") and txt_to_translate.strip():
            client = genai.Client(api_key=api_key)
            t_prompt = f"""ترجم النص التالي بدقة لغوية عالية مع الحفاظ على أصالة المعجم الريفي الأمازيغي إلى:
1. الأمازيغية الريفية (تاريفيت بالخط اللاتيني المعياري)
2. الأمازيغية بخط تيفيناغ المعياري (IRCAM)
3. العربية الفصحى
4. الإنجليزية
النص: {txt_to_translate}"""
            res = client.models.generate_content(model="gemini-2.5-flash", contents=t_prompt)
            st.markdown(f'<div class="reading-card">{res.text}</div>', unsafe_allow_html=True)
    st.divider()
    st.subheader("المحول الحرفي الفوري")
    col1, col2 = st.columns(2)
    with col1:
        t_input = st.text_area("من تيفيناغ إلى اللاتيني:", height=80)
        if t_input:
            st.success(tifinagh_to_latin(t_input))
    with col2:
        l_input = st.text_area("من اللاتيني إلى تيفيناغ:", height=80)
        if l_input:
            st.success(latin_to_tifinagh(l_input))

with tab7:
    st.subheader("الخريطة التفاعلية للمواقع الأثرية للريف الكبير")
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=VERIFIED_KB,
        get_position="[lon, lat]",
        get_color="[220, 38, 38, 220]",
        get_radius=4500,
        pickable=True,
    )
    view_state = pdk.ViewState(latitude=35.15, longitude=-3.45, zoom=6.8, pitch=0)
    st.pydeck_chart(pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": "{title}\n{tifinagh}"}
    ))
