import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "site" / "data" / "skills.json").read_text(encoding="utf-8"))
code = sys.argv[1] if len(sys.argv) > 1 else None
existing = {}
if code:
    path = ROOT / "catalog" / "i18n" / f"{code}.yaml"
    if path.is_file():
        import yaml
        existing = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("summaries") or {}
missing = {item["id"]: item["summary"]["en"] for item in data["skills"] + data["collections"] if item["id"] not in existing}
print(json.dumps({"categories": {c["id"]: c["en"] for c in data["categories"]}, "summaries": missing}, ensure_ascii=False, indent=1))
