import streamlit as st

st.set_page_config(page_title="منظومة السيادة الرقمية للأمازيغية", page_icon="ⵣ", layout="wide")

TIFINAGH_TO_LATIN = {
    'ⴰ': 'a', 'ⴱ': 'b', 'ⴳ': 'g', 'ⴳⵯ': 'gʷ', 'ⴷ': 'd', 'ⴹ': 'ḍ',
    'ⴻ': 'e', 'ⴼ': 'f', 'ⴽ': 'k', 'ⴽⵯ': 'kʷ', 'ⵀ': 'h', 'ⵃ': 'ḥ',
    'ⵄ': 'ɛ', 'ⵅ': 'x', 'ⵇ': 'q', 'ⵉ': 'i', 'ⵊ': 'j', 'ⵍ': 'l',
    'ⵎ': 'm', 'ⵏ': 'n', 'ⵓ': 'u', 'ⵔ': 'r', 'ⵕ': 'ṛ', 'ⵖ': 'ɣ',
    'ⵙ': 's', 'ⵚ': 'ṣ', 'ⵛ': 'c', 'ⵜ': 't', 'ⵟ': 'ṭ', 'ⵡ': 'w',
    'ⵢ': 'y', 'ⵣ': 'z', 'ⵥ': 'ẓ'
}
LATIN_TO_TIFINAGH = {v: k for k, v in TIFINAGH_TO_LATIN.items()}

TIFINAGH_ALPHABET = [
    {"الحرف": "ⴰ", "الاسم": "Ya", "اللاتيني": "a", "النطق العربي": "أ / ا", "مثال": "Aman (أمان - الماء)"},
    {"الحرف": "ⴱ", "الاسم": "Yab", "اللاتيني": "b", "النطق العربي": "ب", "مثال": "Baba (بابا - أبي)"},
    {"الحرف": "ⴳ", "الاسم": "Yag", "اللاتيني": "g", "النطق العربي": "گ (جيم مصرية)", "مثال": "Agadir (أگادير - الحصن)"},
    {"الحرف": "ⴷ", "الاسم": "Yad", "اللاتيني": "d", "النطق العربي": "د / ذ", "مثال": "Adrar (أدرار - الجبل)"},
    {"الحرف": "ⴹ", "الاسم": "Yaḍ", "اللاتيني": "ḍ", "النطق العربي": "ض", "مثال": "Aḍaṛ (أضار - القدم)"},
    {"الحرف": "ⴻ", "الاسم": "Yey", "اللاتيني": "e", "النطق العربي": "حركة خفيفة (شوا)", "مثال": "Asemḍel (أسمضل - القبر)"},
    {"الحرف": "ⴼ", "الاسم": "Yaf", "اللاتيني": "f", "النطق العربي": "ف", "مثال": "Afus (أفوس - اليد)"},
    {"الحرف": "ⴽ", "الاسم": "Yak", "اللاتيني": "k", "النطق العربي": "ك", "مثال": "Akal (أكال - التراب/الأرض)"},
    {"الحرف": "ⵀ", "الاسم": "Yah", "اللاتيني": "h", "النطق العربي": "هـ", "مثال": "Tihuna (تيهونا - الدكاكين)"},
    {"الحرف": "ⵃ", "الاسم": "Yaḥ", "اللاتيني": "ḥ", "النطق العربي": "ح", "مثال": "Aḥidus (أحيدوس)"},
    {"الحرف": "ⵄ", "الاسم": "Yaɛ", "اللاتيني": "ɛ", "النطق العربي": "ع", "مثال": "Aɛessas (أعساس - الحارس)"},
    {"الحرف": "ⵅ", "الاسم": "Yax", "اللاتيني": "x", "النطق العربي": "خ", "مثال": "Axam (أخام - البيت)"},
    {"الحرف": "ⵇ", "الاسم": "Yaq", "اللاتيني": "q", "النطق العربي": "ق", "مثال": "Aqbur (أقبور - القديم)"},
    {"الحرف": "ⵉ", "الاسم": "Yi", "اللاتيني": "i", "النطق العربي": "ي / إ", "مثال": "Ifri (إفري - المغارة)"},
    {"الحرف": "ⵊ", "الاسم": "Yaj", "اللاتيني": "j", "النطق العربي": "ج", "مثال": "Amjaw (أمجاو)"},
    {"الحرف": "ⵍ", "الاسم": "Yal", "اللاتيني": "l", "النطق العربي": "ل", "مثال": "Ilel (إيلل - البحر)"},
    {"الحرف": "ⵎ", "الاسم": "Yam", "اللاتيني": "m", "النطق العربي": "م", "مثال": "Tamurt (تامورت - الوطن)"},
    {"الحرف": "ⵏ", "الاسم": "Yan", "اللاتيني": "n", "النطق العربي": "ن", "مثال": "Nkur (نكور)"},
    {"الحرف": "ⵓ", "الاسم": "Yu", "اللاتيني": "u", "النطق العربي": "و / أُ", "مثال": "Udad (أوداد - الأروي)"},
    {"الحرف": "ⵔ", "الاسم": "Yar", "اللاتيني": "r", "النطق العربي": "ر", "مثال": "Arrif (أريف - الريف)"},
    {"الحرف": "ⵕ", "الاسم": "Yaṛ", "اللاتيني": "ṛ", "النطق العربي": "ر مفخمة", "مثال": "Aẓuṛ (أظور - الجذر)"},
    {"الحرف": "ⵖ", "الاسم": "Yaɣ", "اللاتيني": "ɣ", "النطق العربي": "غ", "مثال": "Iɣzar (إغزار - الوادي)"},
    {"الحرف": "ⵙ", "الاسم": "Yas", "اللاتيني": "s", "النطق العربي": "س", "مثال": "Asif (أسيف - النهر)"},
    {"الحرف": "ⵚ", "الاسم": "Yaṣ", "اللاتيني": "ṣ", "النطق العربي": "ص", "مثال": "Ruṣadir (روصادير)"},
    {"الحرف": "ⵛ", "الاسم": "Yac", "اللاتيني": "c", "النطق العربي": "ش", "مثال": "Acengu (أشنغو)"},
    {"الحرف": "ⵜ", "الاسم": "Yat", "اللاتيني": "t", "النطق العربي": "ت / ث", "مثال": "Tafukt (تافوكت - الشمس)"},
    {"الحرف": "ⵟ", "الاسم": "Yaṭ", "اللاتيني": "ṭ", "النطق العربي": "ط", "مثال": "Tiṭ (تيط - العين)"},
    {"الحرف": "ⵡ", "الاسم": "Yaw", "اللاتيني": "w", "النطق العربي": "و", "مثال": "Awal (أوال - الكلام)"},
    {"الحرف": "ⵢ", "الاسم": "Yay", "اللاتيني": "y", "النطق العربي": "ي", "مثال": "Ayur (أيور - القمر)"},
    {"الحرف": "ⵣ", "الاسم": "Yaz", "اللاتيني": "z", "النطق العربي": "ز", "مثال": "Amaziɣ (أمازيغ)"},
    {"الحرف": "ⵥ", "الاسم": "Yaẓ", "اللاتيني": "ẓ", "النطق العربي": "ز مفخمة", "مثال": "Iẓi (إظي - المرارة)"}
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
        "lat": 35.2069, "lon": -3.1847
    },
    {
        "title": "Ifri n'Ammar (Afso) — مغارة إفري نعمار بأفسو",
        "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ",
        "keywords": "ifri ammar afso aterian shell beads افسو نعمار حلي",
        "ar": "توثق مغارة إفري نعمار بأفسو 175 ألف سنة من الاستيطان البشري المتواصل وتضم أقدم حلي صدفية في العالم (80 ألف سنة).",
        "en": "Documents 175,000 years of continuous human occupation, including 80,000-year-old shell ornaments.",
        "tarifit": "Ifri n Ɛemmar di Afsu yessken-d tudert n Imaziɣen seg 175,000 n iseggusa.",
        "sources": "INSAP / DAI Joint Archaeological Mission; Nami & Moser (2010)",
        "lat": 34.7833, "lon": -3.0167
    },
    {
        "title": "Oued Kert & Mauri Tumuli — وادي كرت والمدافن المورية",
        "tifinagh": "ⴰⵙⵉⴼ ⵏ ⴽⵔⵜ ⴷ ⵉⵙⵎⴹⴰⵍ ⵉⵎⴰⵣⵉⵖⵏ",
        "keywords": "kert oued tumuli megalithic mauri كرت مقابر مورية",
        "ar": "تعود المقابر الميغاليتية والرجوم على ضفاف وادي كرت للسكان الموريين (الأمازيغ) الأصليين.",
        "en": "Ancient tumuli along Oued Kert belong to indigenous Mauri (Amazigh) populations.",
        "tarifit": "Iɣzar n Kert d isemḍal n Imaziɣen imezwura (Imuriyen).",
        "sources": "INSAP Archaeological Surveys; Youssef Bokbot",
        "lat": 35.2167, "lon": -3.1333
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
        "lat": 34.8056, "lon": -2.4083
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
        "lat": 35.1250, "lon": -3.8167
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

def tifinagh_to_latin(text):
    for t, l in sorted(TIFINAGH_TO_LATIN.items(), key=lambda x: -len(x[0])):
        text = text.replace(t, l)
    return text

def latin_to_tifinagh(text):
    text = text.lower()
    for l, t in sorted(LATIN_TO_TIFINAGH.items(), key=lambda x: -len(x[0])):
        text = text.replace(l, t)
    return text

st.title("ⵣ منظومة السيادة الرقمية للأمازيغية والذاكرة التاريخية")
st.markdown("منصة معرفية ولغوية لتوثيق التاريخ الأمازيغي العريق للريف الكبير ومعالجة الكتابة بتيفيناغ.")

tab1, tab2, tab3, tab4 = st.tabs([
    "🏛️ الموسوعة التاريخية",
    "🔤 محول تيفيناغ / اللاتيني",
    "📖 أبجدية تيفيناغ",
    "🗺️ الخريطة التفاعلية"
])

with tab1:
    st.subheader("البحث في الأرشيف التاريخي والأثري الموثق")
    query = st.text_input("ابحث باسم الموقع أو الموضوع (مثال: أمجاو، تافوغالت، نكور، روصادير):")
    results = [
        item for item in VERIFIED_KB
        if not query or query.lower() in (item["title"] + item["keywords"] + item["ar"]).lower()
    ]
    for item in results:
        with st.expander(f"📍 {item['title']}  |  {item['tifinagh']}", expanded=True):
            st.markdown(f"**بالعربية:** {item['ar']}")
            st.markdown(f"**بالتاريفيت (الريفية):** *{item['tarifit']}*")
            st.markdown(f"**بالإنجليزية:** {item['en']}")
            st.caption(f"📚 المصادر الأكاديمية: {item['sources']}")

with tab2:
    st.subheader("المحول الفوري بين خط تيفيناغ والكتابة اللاتينية")
    col1, col2 = st.columns(2)
    with col1:
        t_input = st.text_area("أدخل نصاً بتيفيناغ (مثال: ⴰⵣⵓⵍ ⴼⵍⵍⴰⵡⵏ):", height=120)
        if t_input:
            st.success(f"النتيجة باللاتينية: {tifinagh_to_latin(t_input)}")
    with col2:
        l_input = st.text_area("أدخل نصاً باللاتينية (مثال: Azul fellawen):", height=120)
        if l_input:
            st.success(f"النتيجة بتيفيناغ: {latin_to_tifinagh(l_input)}")

with tab3:
    st.subheader("جدول حروف تيفيناغ المعيارية وطريقة نطقها")
    st.dataframe(TIFINAGH_ALPHABET, use_container_width=True)

with tab4:
    st.subheader("التوزيع الجغرافي للمواقع التاريخية والأثرية للريف الكبير")
    map_data = [{"lat": item["lat"], "lon": item["lon"]} for item in VERIFIED_KB]
    st.map(map_data)
