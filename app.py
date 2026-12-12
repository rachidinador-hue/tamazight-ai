import streamlit as st
import re, json
from dataclasses import dataclass

TIFINAGH_TO_LATIN = {
    'ⴰ': 'a', 'ⴱ': 'b', 'ⴳ': 'g', 'ⴳⵯ': 'gʷ', 'ⴷ': 'd', 'ⴹ': 'ḍ',
    'ⴻ': 'e', 'ⴼ': 'f', 'ⴽ': 'k', 'ⴽⵯ': 'kʷ', 'ⵀ': 'h', 'ⵃ': 'ḥ',
    'ⵄ': 'ɛ', 'ⵅ': 'x', 'ⵇ': 'q', 'ⵉ': 'i', 'ⵊ': 'j', 'ⵍ': 'l',
    'ⵎ': 'm', 'ⵏ': 'n', 'ⵓ': 'u', 'ⵔ': 'r', 'ⵕ': 'ṛ', 'ⵖ': 'ɣ',
    'ⵙ': 's', 'ⵚ': 'ṣ', 'ⵛ': 'c', 'ⵜ': 't', 'ⵟ': 'ṭ', 'ⵡ': 'w',
    'ⵢ': 'y', 'ⵣ': 'z', 'ⵥ': 'ẓ'
}
LATIN_TO_TIFINAGH = {v: k for k, v in TIFINAGH_TO_LATIN.items()}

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

st.set_page_config(page_title="Amazigh AI Sovereignty", layout="centered")
st.title("ⵜⴰⵎⴰⵣⵉⵖⵜ | منظومة السيادة الرقمية للأمازيغية")

t1, t2, t3 = st.tabs(["المحول الكتابي", "المحلل الصرفي", "السجل الأثري الموثق"])

with t1:
    d = st.radio("الاتجاه:", ["لاتيني ➔ تيفيناغ", "تيفيناغ ➔ لاتيني"])
    txt = st.text_area("أدخل النص:", "Ifri Udadane di Amjaw")
    if st.button("تحويل النص"):
        st.success(latin_to_tifinagh(txt) if d == "لاتيني ➔ تيفيناغ" else tifinagh_to_latin(txt))

with t2:
    w = st.text_input("أدخل اسماً أمازيغياً:", "tamurt")
    if st.button("تحليل الكلمة"):
        tif, lat, gen, num, stt, root = analyze_noun(w)
        st.metric("الجذر الصامت (Root)", root)
        st.info(f"{gen} | {num} | {stt}")
        st.write(f"**تيفيناغ:** {tif} — **لاتيني:** {lat}")

with t3:
    q = st.text_input("ابحث (مثال: أمجاو، كرت، تافوغالت، أفسو):", "أمجاو")
    try:
        with open("data/amazigh_corpus.jsonl", "r", encoding="utf-8") as f:
            kb = [json.loads(line) for line in f if line.strip()]
        for rec in kb:
            blob = f"{rec.get('entity_name','')} {rec.get('translations',{}).get('ar','')} {' '.join(rec.get('keywords',[]))}".lower()
            if q.lower() in blob:
                st.subheader(f"{rec['entity_name']} ({rec['scripts']['neo_tifinagh']})")
                st.write(rec['translations']['ar'])
                st.caption(f"المصادر: {', '.join(rec['epistemic_verification']['sources'])}")
    except FileNotFoundError:
        st.warning("يرجى التأكد من إضافة ملف data/amazigh_corpus.jsonl في المستودع.")
