import streamlit as st
import re

TIFINAGH_TO_LATIN = {
    'ⴰ': 'a', 'ⴱ': 'b', 'ⴳ': 'g', 'ⴳⵯ': 'gʷ', 'ⴷ': 'd', 'ⴹ': 'ḍ',
    'ⴻ': 'e', 'ⴼ': 'f', 'ⴽ': 'k', 'ⴽⵯ': 'kʷ', 'ⵀ': 'h', 'ⵃ': 'ḥ',
    'ⵄ': 'ɛ', 'ⵅ': 'x', 'ⵇ': 'q', 'ⵉ': 'i', 'ⵊ': 'j', 'ⵍ': 'l',
    'ⵎ': 'm', 'ⵏ': 'n', 'ⵓ': 'u', 'ⵔ': 'r', 'ⵕ': 'ṛ', 'ⵖ': 'ɣ',
    'ⵙ': 's', 'ⵚ': 'ṣ', 'ⵛ': 'c', 'ⵜ': 't', 'ⵟ': 'ṭ', 'ⵡ': 'w',
    'ⵢ': 'y', 'ⵣ': 'z', 'ⵥ': 'ẓ'
}
LATIN_TO_TIFINAGH = {v: k for k, v in TIFINAGH_TO_LATIN.items()}

VERIFIED_KB = [
    {
        "title": "Ifri Oudadane (Amejjaou) — مغارة إفري أودادان بأمجاو",
        "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷⵉ ⴰⵎⵊⴰⵡ",
        "keywords": "ifri oudadane amejjaou amjaw lentils neolithic rif امجاو افري اودادان عدس",
        "ar": "تضم مغارة إفري أودادان بأمجاو (الريف) أقدم دليل على تدجين العدس في شمال إفريقيا (7600 سنة)، مما يثبت التحول الزراعي الذاتي للسكان الأمازيغ دون استبدال خارجي.",
        "en": "Holds the oldest evidence of domesticated lentils in North Africa (7,600 BP), proving indigenous agricultural transition.",
        "tarifit": "Ifri Udadane di Amjaw (Ait Said) yessken-d amezruy aqbur n Imaziɣen.",
        "sources": "Linstädter et al. (2012) Journal of Archaeological Science; Morales et al. (2013)"
    },
    {
        "title": "Ifri n'Ammar (Afso) — مغارة إفري نعمار بأفسو",
        "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ",
        "keywords": "ifri ammar afso aterian shell beads افسو نعمار حلي",
        "ar": "توثق مغارة إفري نعمار بأفسو 175 ألف سنة من الاستيطان البشري المتواصل، وتضم أقدم حلي صدفية في العالم (80 ألف سنة) وأقدم رسوم صخرية (14 ألف سنة).",
        "en": "Documents 175,000 years of continuous human occupation, including 80,000-year-old shell ornaments.",
        "tarifit": "Ifri n Ɛemmar di Afsu yessken-d tudert n Imaziɣen seg 175,000 n iseggusa.",
        "sources": "INSAP / DAI Joint Archaeological Mission; Nami & Moser (2010)"
    },
    {
        "title": "Oued Kert & Mauri Tumuli — وادي كرت والمدافن المورية",
        "tifinagh": "ⴰⵙⵉⴼ ⵏ ⴽⵔⵜ ⴷ ⵉⵙⵎⴹⴰⵍ ⵉⵎⴰⵣⵉⵖⵏ",
        "keywords": "kert oued tumuli megalithic mauri phoenician كرت مقابر مورية فينيقيين",
        "ar": "تعود المقابر الميغاليتية والرجوم على ضفاف وادي كرت والريف الشرقي للسكان الموريين (الأمازيغ) الأصليين، مما يدحض الأساطير الاستعمارية حول الاستيطان الفينيقي.",
        "en": "Ancient tumuli along Oued Kert belong to indigenous Mauri (Amazigh) populations, refuting outdated colonial myths of Phoenician settler colonies.",
        "tarifit": "Iɣzar n Kert d isemḍal n Imaziɣen imezwura (Imuriyen).",
        "sources": "INSAP Archaeological Surveys; Youssef Bokbot - Protohistoire du Maroc"
    },
    {
        "title": "Taforalt Cave — مغارة تافوغالت والاستمرارية الجينية",
        "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ ⴷ ⵓⵥⵓⵕ ⴰⵊⵉⵏⵉ ⵏ ⵉⵎⴰⵣⵉⵖⵏ",
        "keywords": "taforalt dna iberomaurusian ancestry continuity تافوغالت جينات",
        "ar": "يثبت الحمض النووي القديم (15 ألف سنة) من مغارة تافوغالت الاستمرارية الجينية العميقة للسكان الأمازيغ الأصليين في شمال إفريقيا دون استبدال بشري خارجي.",
        "en": "15,000-year-old ancient DNA confirms deep genetic continuity of indigenous North African (Amazigh) populations.",
        "tarifit": "Tafuɣalt tessken-d aẓuṛ ajini aqbur n Imaziɣen.",
        "sources": "van de Loosdrecht et al. (2018) Science; Simões et al. (2023) Nature"
    },
    {
        "title": "Rusaddir & Tazuda — روصادير وحصن تازودة",
        "tifinagh": "ⵔⵓⵚⴰⴷⵉⵔ ⴷ ⵜⴰⵣⵓⴷⴰ ⵏ ⵜⴳⵍⴷⵉⵜ ⵜⴰⵎⵓⵔⵉⵜ",
        "keywords": "rusaddir melilla tazuda gourougou mauri kingdom روصادير تازودة غوروغو",
        "ar": "كانت حاضرة روصادير (مليلية) وقلعة تازودة بجبل غوروغو مراكز حضرية مورية (أمازيغية) مستقلة تصك عملتها الخاصة قبل الضم الروماني.",
        "en": "Rusaddir (Melilla) and Tazuda on Mount Gourougou were independent Mauri urban centers minting their own coinage prior to Roman annexation.",
        "tarifit": "Ruṣadir d Tazuda di Gurgur llan d timdinin n tgeldit tamurit.",
        "sources": "INSAP / Complutense University Archaeological Reports; Gabriel Camps (1980)"
    },
    {
        "title": "Emirate of Nekor — إمارة نكور بالريف",
        "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵏ ⵏⴽⵓⵔ ⴷⵉ ⴰⵔⵔⵉⴼ",
        "keywords": "nekor nkur rif hoceima temsamane نكور الريف تمسمان",
        "ar": "تأسست إمارة نكور في الريف عام 710م كأول دولة مستقلة في المغرب الوسيط، وسيطرت على الموانئ المتوسطية مثل تمسمان ومليلية وأمجاو.",
        "en": "Founded in 710 CE in the Rif, the Emirate of Nekor was the earliest independent medieval state in Morocco.",
        "tarifit": "Tageldit n Nkur di Arrif tella d tamzwarut di Lmeɣrib.",
        "sources": "Al-Bakri (1068) Al-Masalik wa Al-Mamalik; Patrice Cressier (1992)"
    }
]

def tifinagh_to_latin(text: str) -> str:
    keys = sorted(TIFINAGH_TO_LATIN.keys(), key=len, reverse=True)
    return re.compile('|'.join(re.escape(k) for k in keys)).sub(lambda m: TIFINAGH_TO_LATIN[m.group(0)], text)

def latin_to_tifinagh(text: str) -> str:
    keys = sorted(LATIN_TO_TIFINAGH.keys(), key=len, reverse=True)
    return re.compile('|'.join(re.escape(k) for k in keys)).sub(lambda m: LATIN_TO_TIFINAGH[m.group(0)], text.lower())

def analyze_noun(word: str):
    is_tif = any('\u2d30' <= ch <= '\u2d7f' for ch in word)
    w = tifinagh_to_latin(word).lower().strip() if is_tif else word.lower().strip()
    tif = word.strip() if is_tif else latin_to_tifinagh(w)
    gender, number, state, stem = "مذكر (Masculine)", "مفرد (Singular)", "حالة الإرسال (État libre)", w
    if w.startswith("t") and w.endswith("t") and len(w) > 3:
        gender, stem = "مؤنث (Feminine)", w[1:-1]
    elif w.startswith("ti") and (w.endswith("in") or w.endswith("en")):
        gender, number, state, stem = "مؤنث (Feminine)", "جمع (Plural)", "حالة الإلحاق (État d'annexion)", w[2:-2]
    elif w.startswith("t") and (w.endswith("in") or w.endswith("en")):
        gender, number, stem = "مؤنث (Feminine)", "جمع (Plural)", w[1:-2]
    elif w.startswith(("u", "w", "yi", "we")) and len(w) > 3:
        state, stem = "حالة الإلحاق (État d'annexion)", re.sub(r"^(u|w|yi|we)", "", w)
    elif w.startswith("i") and (w.endswith("en") or w.endswith("an")):
        number, stem = "جمع (Plural)", w[1:-2]
    elif w.startswith(("a", "i", "u")) and len(w) > 2:
        stem = w[1:]
    consonants = set("bcdfghjklmnpqrstvwxyzɣɛḥṣḍṭẓṛ")
    cons = [c for c in stem if c in consonants]
    dedup = [c for i, c in enumerate(cons) if i == 0 or cons[i-1] != c]
    root = "-".join(dedup).upper() or stem.upper()
    return tif, w, gender, number, state, root

st.set_page_config(page_title="Tamazight AI Sovereignty", layout="wide")
st.title("ⵜⴰⵎⴰⵣⵉⵖⵜ | منظومة السيادة الرقمية والذكاء الاصطناعي للأمازيغية")
st.markdown("**مشروع مفتوح المصدر لصيانة اللغة الأمازيغية (تاريفيت، تاشلحيت، تمازيغت، تماشق) وتوثيق التاريخ الأركيولوجي والجيني لشمال إفريقيا.**")

st.divider()

t1, t2, t3, t4 = st.tabs([
    "1. السجل الأثري والطبونيمي الموثق",
    "2. المحول الكتابي الفوري (Tifinagh ↔ Latin)",
    "3. المحلل الصرفي واستخراج الجذور",
    "4. الورقة الهندسية (AI Whitepaper)"
])

with t1:
    st.subheader("المواقع الأثرية والجينية الموثقة بالمصادر العلمية المحكّمة")
    q = st.text_input("ابحث في السجل (مثال: أمجاو، كرت، تافوغالت، أفسو، روصادير، نكور):", "")
    for rec in VERIFIED_KB:
        if not q or q.lower() in f"{rec['title']} {rec['keywords']} {rec['ar']}".lower():
            with st.expander(f"📍 {rec['title']} — ({rec['tifinagh']})", expanded=True):
                st.write(f"**العربية:** {rec['ar']}")
                st.write(f"**English:** {rec['en']}")
                st.write(f"**تاريفيت:** {rec['tarifit']}")
                st.caption(f"📚 المصادر العلمية: {rec['sources']}")

with t2:
    st.subheader("التحويل الفوري بين تيفيناغ واللاتيني الأمازيغي")
    d = st.radio("اختر اتجاه التحويل:", ["لاتيني أمازيغي ➔ تيفيناغ", "تيفيناغ ➔ لاتيني أمازيغي"], horizontal=True)
    txt = st.text_area("اكتب النص هنا (يظهر التحويل تلقائياً بالأسفل):", "Ifri Udadane di Amjaw yessken-d amezruy aqbur n Imaziɣen")
    result = latin_to_tifinagh(txt) if d == "لاتيني أمازيغي ➔ تيفيناغ" else tifinagh_to_latin(txt)
    st.success(f"**النتيجة:**\n\n{result}")

with t3:
    st.subheader("التحليل الصرفي الآلي واستخراج الجذور الصامتة")
    w = st.text_input("اكتب اسماً أمازيغياً (مثال: tamurt, isemḍal, tasedda, uẓuṛ):", "tamurt")
    if w:
        tif, lat, gen, num, stt, root = analyze_noun(w)
        c1, c2, c3 = st.columns(3)
        c1.metric("الجذر الصامت (Root)", root)
        c2.metric("الجنس والعدد", f"{gen} | {num}")
        c3.metric("الحالة الإعرابية", stt)
        st.info(f"**تيفيناغ:** {tif}  |  **اللاتيني:** {lat}")

with t4:
    st.subheader("المخطط الهندسي لإدماج الأمازيغية في الذكاء الاصطناعي")
    st.markdown("""
    ### محاور السيادة الرقمية للأمازيغية:
    1. **توحيد التمثيل الكتابي (Cross-Script Tokenization):** ربط خط تيفيناغ المعياري (`U+2D30..U+2D7F`) بالكتابة اللاتينية الأمازيغية لتعزيز كثافة البيانات في النماذج اللغوية.
    2. **الشمولية اللهجية (Multi-Dialectal Coverage):** تمثيل كافة الفروع الأمازيغية (**تاريفيت، تاشلحيت، تمازيغت الأطلس، وتماشق**) في قواعد التدريب الصوتية والنصية.
    3. **التدقيق المعرفي (Epistemic RAG Guardrails):** ربط النماذج الذكية بالمصادر الأثرية والجينية الحديثة لتفكيك السرديات الاستعمارية والمؤدلجة القديمة وإبراز الاستمرارية الحضارية للإنسان الأمازيغي.
    """)
