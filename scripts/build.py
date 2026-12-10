import re
import shutil
import sys
import yaml
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
EXTERNAL_FILE = ROOT / "catalog" / "external.yaml"
EXTERNAL_DIR = ROOT / "catalog" / "external"


def load_external():
    merged = {"skills": [], "collections": []}
    files = [EXTERNAL_FILE] + sorted(EXTERNAL_DIR.glob("*.yaml"))
    for path in files:
        if not path.is_file():
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        merged["skills"] += data.get("skills") or []
        merged["collections"] += data.get("collections") or []
    return merged
REPO_URL = "https://github.com/krivanikm/claude-skills"
RAW_INSTALL = "https://raw.githubusercontent.com/krivanikm/claude-skills/main/install.sh"

LANGUAGES = yaml.safe_load((ROOT / "catalog" / "languages.yaml").read_text(encoding="utf-8"))
I18N_DIR = ROOT / "catalog" / "i18n"
CATEGORIES = yaml.safe_load((ROOT / "catalog" / "categories.yaml").read_text(encoding="utf-8"))
CATEGORY_IDS = {c["id"] for c in CATEGORIES}

FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)


def read_frontmatter(path):
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER.match(text)
    if not match:
        return None
    data = yaml.safe_load(match.group(1))
    return data if isinstance(data, dict) else None


def read_yaml(path):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def skill_folders():
    if not SKILLS_DIR.is_dir():
        return []
    return sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())



SITE = ROOT / "site"


def clean_text(value):
    return " ".join(str(value or "").split())


def list_files(folder):
    return sorted(
        str(p.relative_to(folder)) for p in folder.rglob("*")
        if p.is_file() and p.name != "meta.yaml" and "__pycache__" not in p.parts
    )


def build_ours(folder):
    front = read_frontmatter(folder / "SKILL.md") or {}
    description = clean_text(front.get("description"))
    meta_path = folder / "meta.yaml"
    if meta_path.is_file():
        meta = read_yaml(meta_path)
    else:
        print(f"warning: {folder.name} has no meta.yaml", file=sys.stderr)
        meta = {"category": "meta", "tags": [], "requires": [], "origin": "original",
                "summary": {"en": description, "sk": description}}
    summary = meta.get("summary") or {}
    skill_id = folder.name
    return {
        "id": skill_id,
        "name": front.get("name") or skill_id,
        "source": "ours",
        "origin": meta.get("origin", "original"),
        "category": meta.get("category", "meta"),
        "tags": list(meta.get("tags") or []),
        "requires": list(meta.get("requires") or []),
        "summary": {"en": clean_text(summary.get("en")) or description,
                    "sk": clean_text(summary.get("sk")) or description},
        "description": description,
        "author": "krivanikm",
        "license": "MIT",
        "url": f"{REPO_URL}/tree/main/skills/{skill_id}",
        "skill_md": f"skills/{skill_id}/SKILL.md",
        "files": list_files(folder),
        "install": f"curl -fsSL {RAW_INSTALL} | bash -s {skill_id}",
    }


def build_external(entry):
    repo = entry["repo"].rstrip("/")
    owner_repo = "/".join(repo.split("/")[-2:])
    branch = entry.get("branch", "main")
    path = (entry.get("path") or "").strip("/")
    tree = f"{repo}/tree/{branch}" + (f"/{path}" if path else "")
    raw = f"https://raw.githubusercontent.com/{owner_repo}/{branch}" + (f"/{path}" if path else "")
    spec = f"gh:{owner_repo}" + (f"/{path}" if path else "") + f"@{branch}"
    summary = entry.get("summary") or {}
    return {
        "id": entry["id"],
        "name": entry.get("name", entry["id"]),
        "source": "external",
        "origin": "external",
        "category": entry.get("category", "meta"),
        "tags": list(entry.get("tags") or []),
        "requires": [],
        "summary": {"en": clean_text(summary.get("en")), "sk": clean_text(summary.get("sk"))},
        "description": clean_text(summary.get("en")),
        "author": entry.get("author", ""),
        "license": entry.get("license", ""),
        "url": tree,
        "skill_md": f"{raw}/SKILL.md",
        "files": [],
        "stars": entry.get("stars"),
        "install": f"curl -fsSL {RAW_INSTALL} | bash -s {spec}",
    }


def unique_collections(items):
    seen = set()
    result = []
    for item in items:
        key = item["url"].rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def apply_translations(skills, collections, categories):
    for language in LANGUAGES:
        code = language["code"]
        path = I18N_DIR / f"{code}.yaml"
        if code in ("en", "sk") or not path.is_file():
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        summaries = data.get("summaries") or {}
        names = data.get("categories") or {}
        for item in skills + collections:
            text = summaries.get(item["id"])
            if text:
                item["summary"][code] = clean_text(text)
        for category in categories:
            if names.get(category["id"]):
                category[code] = names[category["id"]]


def sort_key(skill):
    if skill["source"] == "ours":
        rank = 0 if skill["origin"] == "original" else 1
    else:
        rank = 2
    return (rank, skill["id"].lower())


def main():
    ours = [build_ours(f) for f in skill_folders() if (f / "SKILL.md").is_file()]
    external_data = load_external()
    external = [build_external(e) for e in external_data.get("skills") or []]
    collections = [
        {"id": c["id"], "name": c["name"], "url": c["url"],
         "summary": {"en": clean_text(c["summary"]["en"]), "sk": clean_text(c["summary"]["sk"])}}
        for c in unique_collections(external_data.get("collections") or [])
    ]
    skills = sorted(ours + external, key=sort_key)
    apply_translations(skills, collections, CATEGORIES)
    output = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": REPO_URL,
        "languages": LANGUAGES,
        "categories": CATEGORIES,
        "skills": skills,
        "collections": collections,
    }
    import json
    (SITE / "data").mkdir(parents=True, exist_ok=True)
    (SITE / "data" / "skills.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    target = SITE / "skills"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(SKILLS_DIR, target, ignore=shutil.ignore_patterns("__pycache__"))
    print(f"built {len(skills)} skills ({len(ours)} ours, {len(external)} external), "
          f"{len(collections)} collections")


if __name__ == "__main__":
    main()
