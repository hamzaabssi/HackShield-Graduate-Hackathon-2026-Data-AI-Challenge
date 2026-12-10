import json
from collections import Counter
from pathlib import Path

path = Path("data/vehide/0Train_via_annos.json")
with open(path, encoding="utf-8") as f:
    data = json.load(f)

classes = Counter()
for entry in data.values():
    for r in entry.get("regions", []):
        cls = r.get("class", "UNKNOWN")
        classes[cls] += 1

print(f"Nombre de classes uniques : {len(classes)}")
print("\n=== TOUTES LES CLASSES (avec fréquence) ===")
for cls, count in classes.most_common():
    print(f"  {cls!r}: {count} régions")