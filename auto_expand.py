import os
import json
from datetime import datetime
from google import genai

api_key = os.environ.get("GEMINI_API_KEY")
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

prompt = f"""أنت باحث أكاديمي في تاريخ وآثار ولسان الريف الكبير وشمال إفريقيا.
المواقع المسجلة مسبقاً هي: {json.dumps(existing_titles, ensure_ascii=False)}.
اختر موقعاً أثرياً أو تاريخياً أو قبيلة أو معلمة حضارية أمازيغية جديدة ومختلفة في مجال الريف الكبير (من طنجة وغمارة غرباً إلى وهران وتلمسان وبني سنوس شرقاً، مثل: باديس، قلعة سناذة، رأس الماء، ملوية، تمسمان، جبل تيدغين، أركمان، بني ورياغل، آيث توزين، قلعية، كبدانة، ندرومة، هنين...).
أعد النتيجة بصيغة JSON صالحة فقط بدون أي نص إضافي:
{{
  "title": "اسم الموقع بالإنجليزية والعربية",
  "tifinagh": "اسم الموقع بخط تيفيناغ المعياري",
  "fact": "فقرة علمية موثقة تدحض أي تزوير حول هذا الموقع وتثبت أصالته الأمازيغية",
  "tarifit": "جملة تعريفية بالأمازيغية الريفية (تاريفيت)",
  "sources": "المصادر الأكاديمية والتاريخية الموثقة",
  "lat": 35.1500,
  "lon": -3.5000
}}"""

response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
clean_json = response.text.strip().removeprefix("```json").removesuffix("```").strip()
new_entry = json.loads(clean_json)
new_entry["date_added"] = datetime.utcnow().strftime("%Y-%m-%d")

existing_data.append(new_entry)
with open(file_path, "w", encoding="utf-8") as f:
    json.dump(existing_data, f, ensure_ascii=False, indent=2)
