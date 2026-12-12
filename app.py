import streamlit as st
import re
import json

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
        "title": "Ifri Oudadane (Amejjaou) — مغارة إفري أودادان بأمجاو (قلب الريف)",
        "tifinagh": "ⵉⴼⵔⵉ ⵓⴷⴰⴷⴰⵏ ⴷⵉ ⴰⵎⵊⴰⵡ",
        "keywords": "ifri oudadane amejjaou amjaw lentils neolithic rif امجاو افري اودادان عدس",
        "ar": "تضم مغارة إفري أودادان بأمجاو (آيث سعيذ - الريف) أقدم دليل على تدجين العدس في شمال إفريقيا (7600 سنة)، مما يثبت التحول الزراعي الذاتي للسكان الأمازيغ دون استبدال خارجي.",
        "en": "Holds the oldest evidence of domesticated lentils in North Africa (7,600 BP), proving indigenous agricultural transition.",
        "tarifit": "Ifri Udadane di Amjaw (Ait Said) yessken-d amezruy aqbur n Imaziɣen.",
        "sources": "Linstädter et al. (2012) Journal of Archaeological Science; Morales et al. (2013)",
        "lat": 35.2069, "lon": -3.1847
    },
    {
        "title": "Ifri n'Ammar (Afso) — مغارة إفري نعمار بأفسو",
        "tifinagh": "ⵉⴼⵔⵉ ⵏ ⵄⵎⵎⴰⵔ ⴷⵉ ⴰⴼⵙⵓ",
        "keywords": "ifri ammar afso aterian shell beads افسو نعمار حلي",
        "ar": "توثق مغارة إفري نعمار بأفسو 175 ألف سنة من الاستيطان البشري المتواصل، وتضم أقدم حلي صدفية في العالم (80 ألف سنة) وأقدم رسوم صخرية (14 ألف سنة).",
        "en": "Documents 175,000 years of continuous human occupation, including 80,000-year-old shell ornaments.",
        "tarifit": "Ifri n Ɛemmar di Afsu yessken-d tudert n Imaziɣen seg 175,000 n iseggusa.",
        "sources": "INSAP / DAI Joint Archaeological Mission; Nami & Moser (2010)",
        "lat": 34.7833, "lon": -3.0167
    },
    {
        "title": "Oued Kert & Mauri Tumuli — وادي كرت والمدافن المورية",
        "tifinagh": "ⴰⵙⵉⴼ ⵏ ⴽⵔⵜ ⴷ ⵉⵙⵎⴹⴰⵍ ⵉⵎⴰⵣⵉⵖⵏ",
        "keywords": "kert oued tumuli megalithic mauri phoenician كرت مقابر مورية فينيقيين",
        "ar": "تعود المقابر الميغاليتية والرجوم على ضفاف وادي كرت والريف الشرقي للسكان الموريين (الأمازيغ) الأصليين، مما يدحض الأساطير الاستعمارية حول الاستيطان الفينيقي.",
        "en": "Ancient tumuli along Oued Kert belong to indigenous Mauri (Amazigh) populations, refuting outdated colonial myths of Phoenician settler colonies.",
        "tarifit": "Iɣzar n Kert d isemḍal n Imaziɣen imezwura (Imuriyen).",
        "sources": "INSAP Archaeological Surveys; Youssef Bokbot - Protohistoire du Maroc",
        "lat": 35.2167, "lon": -3.1333
    },
    {
        "title": "Beni Snous & Trara (East Oran / Tlemcen) — بني سنوس وترارة (الامتداد الشرقي للريف)",
        "tifinagh": "ⴰⵢⵜ ⵙⵏⵓⵙ ⴷ ⵜⵔⴰⵔⴰ (ⵡⴰⵀⵔⴰⵏ - ⵜⵍⵎⵙⴰⵏ)",
        "keywords": "oran tlemcen beni snous trara zenata tarifit وهران تلمسان بني سنوس ترارة",
        "ar": "يمثل مجال بني سنوس وترارة وجبال تلمسان إلى شرق وهران الامتداد الجغرافي واللساني الطبيعي للريف الكبير، حيث يتحدث السكان لهجة زناتية-ريفية متطابقة مع تاريفيت.",
        "en": "Beni Snous and Trara (Tlemcen/Oran) represent the eastern linguistic and cultural continuum of the Greater Rifian-Zenati sphere.",
        "tarifit": "Ayt Snus d Trara d amur seg tmeslayt d umezruy n Arrif ameqqran.",
        "sources": "Edmond Destaing (1907) Étude sur le dialecte berbère des Beni-Snous; Maarten Kossmann",
        "lat": 34.6500, "lon": -1.5500
    },
    {
        "title": "Taforalt Cave (Beni Iznassen) — مغارة تافوغالت والاستمرارية الجينية",
        "tifinagh": "ⵜⴰⴼⵓⵖⴰⵍⵜ ⴷ ⵓⵥⵓⵕ ⴰⵊⵉⵏⵉ ⵏ ⵉⵎⴰⵣⵉⵖⵏ",
        "keywords": "taforalt dna iberomaurusian ancestry continuity تافوغالت جينات بني يزناسن",
        "ar": "يثبت الحمض النووي القديم (15 ألف سنة) من مغارة تافوغالت بجبال بني يزناسن الاستمرارية الجينية العميقة للسكان الأمازيغ الأصليين دون استبدال بشري خارجي.",
        "en": "15,000-year-old ancient DNA confirms deep genetic continuity of indigenous North African (Amazigh) populations.",
        "tarifit": "Tafuɣalt di Ayt Iznassen tessken-d aẓuṛ ajini aqbur n Imaziɣen.",
        "sources": "van de Loosdrecht et al. (2018) Science; Simões et al. (2023) Nature",
        "lat": 34.8056, "lon": -2.4083
    },
    {
        "title": "Rusaddir & Tazuda — روصادير وحصن تازودة",
        "tifinagh": "ⵔⵓⵚⴰⴷⵉⵔ ⴷ ⵜⴰⵣⵓⴷⴰ ⵏ ⵜⴳⵍⴷⵉⵜ ⵜⴰⵎⵓⵔⵉⵜ",
        "keywords": "rusaddir melilla tazuda gourougou mauri kingdom روصادير تازودة غوروغو",
        "ar": "كانت حاضرة روصادير (مليلية) وقلعة تازودة بجبل غوروغو مراكز حضرية مورية (أمازيغية) مستقلة تصك عملتها الخاصة قبل الضم الروماني.",
        "en": "Rusaddir (Melilla) and Tazuda on Mount Gourougou were independent Mauri urban centers minting their own coinage prior to Roman annexation.",
        "tarifit": "Ruṣadir d Tazuda di Gurgur llan d timdinin n tgeldit tamurit.",
        "sources": "INSAP / Complutense University Archaeological Reports; Gabriel Camps (1980)",
        "lat": 35.2923, "lon": -2.9381
    },
    {
        "title": "Emirate of Nekor — إمارة نكور بالريف",
        "tifinagh": "ⵜⴰⴳⵍⴷⵉⵜ ⵏ ⵏⴽⵓⵔ ⴷⵉ ⴰⵔⵔⵉⴼ",
        "keywords": "nekor nkur rif hoceima temsamane نكور الريف تمسمان",
        "ar": "تأسست إمارة نكور في الريف عام 710م كأول دولة مستقلة في المغرب الوسيط، وسيطرت على الموانئ المتوسطية مثل تمسمان ومليلية وأمجاو.",
        "en": "Founded in 710 CE in the Rif, the Emirate of Nekor was the earliest independent medieval state in Morocco.",
        "tarifit": "Tageldit n Nkur di Arrif tella d tamzwarut di Lmeɣrib.",
        "sources": "Al-Bakri (1068) Al-Masalik wa Al-Mamalik; Patrice Cressier (1992)",
        "lat": 35.1250, "lon": -3.8167
    },
    {
        "title": "Ghomara & Western Rif — غمارة وجبال الريف الغربي",
        "tifinagh": "ⵉⵖⵎⴰⵔⵏ ⴷ ⴰⵔⵔⵉⴼ ⴰⵎⴰⵍⵓ",
        "keywords": "ghomara chefchaouen tetouan rif غمارة شفشاون تطوان الريف الغربي",
        "ar": "اتحاد قبلي أمازيغي عريق يمتد في السلسلة الجبلية للريف الغربي بين الحسيمة وتطوان وشفشاون، حافظ على أسماء الأماكن والخصوصية الثقافية الأمازيغية العريقة.",
        "en": "Ancient Amazigh confederation spanning the western Rif mountains from Al Hoceima to Tetouan and Chefchaouen.",
        "tarifit": "Iɣmaren d tiqbilin tiqburin n Arrif amalu.",
        "sources": "Ibn Khaldun - Kitab al-Ibar; Jamal El Hannouche (2008) Ghomara Berber",
        "lat": 35.1688, "lon": -5.2636
    },
    {
        "title": "Tingis (Tangier) & Achakar Caves — طنجة ومغارات أشقار (الحد الغربي)",
        "tifinagh": "ⵟⵉⵏⵊⵉⵙ (ⵟⴰⵏⵊⴰ) ⴷ ⵉⴼⵔⴰⵏ ⵏ ⴰⵛⵇⴰⵔ",
