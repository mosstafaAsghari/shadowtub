import os
import json
from deep_translator import GoogleTranslator
from seed_data import catalog

CACHE_DIR = os.path.join(os.path.dirname(__file__), "data", "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

translator = GoogleTranslator(source='en', target='fa')

def batch_translate(texts, chunk_size=12):
    results = []
    for i in range(0, len(texts), chunk_size):
        chunk = texts[i:i+chunk_size]
        combined = '\n---SPLIT---\n'.join(chunk)
        try:
            res = translator.translate(combined)
            parts = res.split('---SPLIT---')
            if len(parts) == len(chunk):
                results.extend([p.strip() for p in parts])
            else:
                for t in chunk:
                    try:
                        results.append(translator.translate(t))
                    except:
                        results.append("")
        except Exception as e:
            for t in chunk:
                try:
                    results.append(translator.translate(t))
                except:
                    results.append("")
    return results

print("Starting fast batch translation...")
for vid, s_list in catalog:
    texts = [s["text"] for s in s_list]
    fa_translations = batch_translate(texts)
    
    for idx, (s, fa) in enumerate(zip(s_list, fa_translations)):
        s["id"] = idx + 1
        s["persian"] = fa

    data = {
        "videoId": vid,
        "language": "en",
        "isGenerated": False,
        "totalSentences": len(s_list),
        "sentences": s_list
    }
    
    for suffix in ["grouped_fa", "raw_fa", "grouped_en", "raw_en"]:
        path = os.path.join(CACHE_DIR, f"{vid}_{suffix}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Saved {vid}: {len(s_list)} sentences.")

print("All curated video transcripts generated and cached successfully!")
