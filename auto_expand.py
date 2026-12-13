import os
import json
from datetime import datetime
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise ValueError("Missing GEMINI_API_KEY in GitHub Secrets!")

client = genai.Client(api_key=api_key)

file_path = "archive_data.json"
existing_data = []
if os.path.exists(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        try:
            existing_data = json.load(f)
        except Exception:
            existing_data = []

existing_titles = [item.get("title", "") for item in existing_data]

prompt = f"""You are an academic archaeologist and historian of the Greater Rif and Amazigh civilization.
Already documented sites: {json.dumps(existing_titles, ensure_ascii=False)}.
Select ONE new, authentic Amazigh archaeological site, historical fortress, or ancient tribe in the Greater Rif (from Tangier & Ghomara in the west to Oran, Tlemcen, and Beni Snous in the east, e.g., Bades, Qalat Sanhaja, Ras El Ma, Moulouya, Temsamane, Mount Tidighine, Arkman, Beni Ouriaghel, Ait Touzine, Guelaya, Kebdana, Nedroma, Honaine).
Return ONLY valid JSON with no markdown formatting:
{{
  "title": "Site Name in English & Arabic",
  "tifinagh": "Site Name in Standard Tifinagh",
  "fact": "Peer-reviewed historical/archaeological fact refuting falsification and proving indigenous Amazigh heritage",
  "tarifit": "Summary sentence in Tarifit (Rifian Amazigh)",
  "sources": "Verified academic and historical sources",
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
