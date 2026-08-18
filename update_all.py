import json, os

# Read cached datasets
cache_dir = "app/data/cache"
embedded_db = {}
for f in os.listdir(cache_dir):
    if f.endswith("_grouped_fa.json"):
        vid = f.replace("_grouped_fa.json", "")
        with open(os.path.join(cache_dir, f), "r", encoding="utf-8") as fp:
            embedded_db[vid] = json.load(fp)

print("Embedded datasets available:", list(embedded_db.keys()))

with open("app/data/embedded_db.json", "w", encoding="utf-8") as fp:
    json.dump(embedded_db, fp, ensure_ascii=False)
