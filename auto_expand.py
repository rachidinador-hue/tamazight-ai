import os
import json
import random
import requests
from datetime import datetime
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Missing GEMINI_API_KEY in GitHub Secrets!")

client = genai.Client(api_key=api_key)

# 1. تصفح الكتب والمخطوطات المفتوحة في Internet Archive عبر مكتبة requests
books_found = []
try:
    query_terms = [
        "Rif Berber archaeology",
        "Tarifit Berber",
        "Taforalt",
        "Nekor Rif",
        "Libyco-Berber inscriptions",
        "Mauretania Tingitana"
    ]
    chosen_q = random.choice(query_terms)
    ia_url = "https://archive.org"
    ia_params = {
        "q": chosen_q,
        "fl[]": ["title", "creator", "year", "identifier"],
        "rows": 3,
        "output": "json"
    }
    r_ia = requests.get(ia_url, params=ia_params, timeout=10)
    if r_ia.status_code == 200:
        docs = r_ia.json().get("response", {}).get("docs", [])
        for d in docs:
            ident = d.get("identifier", "")
            books_found.append(
                f"Book/Archive: {d.get('title')} by {d.get('creator', 'Unknown')} ({d.get('year', 'N/A')}) - https://archive.org{ident}"
            )
except Exception:
    pass

# 2. تصفح الأبحاث الأكاديمية المحكمة في OpenAlex عبر مكتبة requests
papers_found = []
try:
    oa_url = "https://openalex.org"
    oa_params = {
        "search": "Rif Amazigh archaeology OR Tarifit",
        "per-page": 4,
        "sort": "publication_year:desc"
    }
    r_oa = requests.get(oa_url, params=oa_params, timeout=10)
    if r_oa.status_code == 200:
        for w in r_oa.json().get("results", []):
            if w.get("title"):
                papers_found.append(f"Academic Paper: {w.get('title')} ({w.get('publication_year')})")
except Exception:
    pass

web_sources_context = "\n".join(books_found + papers_found)

file_path = "archive_data.json"
existing_data = []
if os.path.exists(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        try:
            existing_data = json.load(f)
        except Exception:
            existing_data = []

existing_titles = [item.get("title", "") for item in existing_data]

prompt = f"""You are an autonomous academic researcher and digital archivist of the Greater Rif and Amazigh civilization.
You just browsed open digital libraries and retrieved these real sources:
{web_sources_context}

Already documented items in our portal: {json.dumps(existing_titles, ensure_ascii=False)}.
Select ONE new, authentic Amazigh archaeological site, historical fortress, ancient Libyco-Berber inscription site, or historical tribe in the Greater Rif (from Tangier & Ghomara in the west to Oran, Tlemcen, and Beni Snous in the east, e.g., Bades, Qalat Sanhaja, Ras El Ma, Moulouya, Temsamane, Mount Tidighine, Arkman, Beni Ouriaghel, Ait Touzine, Guelaya, Kebdana, Nedroma, Honaine, Siga).
Return ONLY valid JSON with no markdown formatting:
{{
  "title": "Site or Discovery Name in English & Arabic",
  "tifinagh": "Name in Standard Tifinagh",
  "fact": "Peer-reviewed historical/archaeological fact refuting falsification and proving indigenous Amazigh heritage",
  "tarifit": "Summary sentence in Tarifit (Rifian Amazigh)",
  "sources": "Verified academic sources, books, or digital archive links retrieved",
  "lat": 35.1500,
  "lon": -3.5000
}}"""

response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
text = response.text.strip()
if text.startswith("```"):
    text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()

new_entry = json.loads(text)
new_entry["date_added"] = datetime.utcnow().strftime("%Y-%m-%d")

existing_data.append(new_entry)
with open(file_path, "w", encoding="utf-8") as f:
    json.dump(existing_data, f, ensure_ascii=False, indent=2)
