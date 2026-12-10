import re
import sys
import yaml
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
EXTERNAL_FILE = ROOT / "catalog" / "external.yaml"
REPO_URL = "https://github.com/krivanikm/claude-skills"
RAW_INSTALL = "https://raw.githubusercontent.com/krivanikm/claude-skills/main/install.sh"

CATEGORIES = [
    {"id": "dev-workflow", "en": "Developer workflow", "sk": "Vývojársky workflow"},
    {"id": "testing", "en": "Testing & quality", "sk": "Testovanie a kvalita"},
    {"id": "linux", "en": "Linux & sysadmin", "sk": "Linux a správa systému"},
    {"id": "productivity", "en": "Productivity", "sk": "Produktivita"},
    {"id": "learning", "en": "Learning", "sk": "Učenie"},
    {"id": "documents", "en": "Documents & office", "sk": "Dokumenty a kancelária"},
    {"id": "design", "en": "Design & frontend", "sk": "Dizajn a frontend"},
    {"id": "writing", "en": "Writing", "sk": "Písanie"},
    {"id": "ai-agents", "en": "AI agents & orchestration", "sk": "AI agenti a orchestrácia"},
    {"id": "security", "en": "Security & privacy", "sk": "Bezpečnosť a súkromie"},
    {"id": "meta", "en": "Skills about skills", "sk": "Skilly o skilloch"},
]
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



EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PRIVATE_IP = re.compile(
    r"\b(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
HOME_PATH = re.compile(r"/home/(?!<)[A-Za-z0-9_.-]+")
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TEXT_SUFFIXES = {"", ".md", ".sh", ".py", ".yaml", ".yml", ".txt", ".json", ".toml", ".js", ".css", ".html"}


def check_summary(summary, label, errors):
    if not isinstance(summary, dict):
        errors.append(f"{label}: summary must be a mapping with en and sk")
        return
    for lang in ("en", "sk"):
        if not str(summary.get(lang) or "").strip():
            errors.append(f"{label}: summary.{lang} missing")


def check_skills(errors, ids):
    for folder in skill_folders():
        skill_id = folder.name
        label = f"skills/{skill_id}"
        ids.append(skill_id)
        skill_md = folder / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{label}: SKILL.md missing")
        else:
            front = read_frontmatter(skill_md)
            if front is None:
                errors.append(f"{label}: SKILL.md frontmatter missing or invalid")
            else:
                if front.get("name") != skill_id:
                    errors.append(f"{label}: frontmatter name {front.get('name')!r} != folder")
                description = " ".join(str(front.get("description") or "").split())
                if not 20 <= len(description) <= 1024:
                    errors.append(f"{label}: description length {len(description)} not in 20-1024")
        meta_path = folder / "meta.yaml"
        if not meta_path.is_file():
            errors.append(f"{label}: meta.yaml missing")
            continue
        meta = read_yaml(meta_path)
        if meta.get("category") not in CATEGORY_IDS:
            errors.append(f"{label}: invalid category {meta.get('category')!r}")
        if meta.get("origin") not in ("original", "new"):
            errors.append(f"{label}: origin must be original or new")
        check_summary(meta.get("summary"), label, errors)


def check_external(errors, ids):
    if not EXTERNAL_FILE.is_file():
        errors.append("catalog/external.yaml missing")
        return
    data = read_yaml(EXTERNAL_FILE)
    for entry in data.get("skills") or []:
        entry_id = entry.get("id")
        label = f"external {entry_id}"
        if not entry_id or not KEBAB.match(str(entry_id)):
            errors.append(f"{label}: id must be kebab-case")
        ids.append(entry_id)
        if entry.get("category") not in CATEGORY_IDS:
            errors.append(f"{label}: invalid category {entry.get('category')!r}")
        for field in ("repo", "path", "name"):
            if not entry.get(field):
                errors.append(f"{label}: {field} missing")
        if not str(entry.get("repo", "")).startswith("https://"):
            errors.append(f"{label}: repo must be https")
        check_summary(entry.get("summary"), label, errors)
    for entry in data.get("collections") or []:
        label = f"collection {entry.get('id')}"
        if not str(entry.get("url", "")).startswith("https://"):
            errors.append(f"{label}: url must be https")
        check_summary(entry.get("summary"), label, errors)


def check_unique(ids, errors):
    seen = set()
    for item in ids:
        if item in seen:
            errors.append(f"duplicate id {item}")
        seen.add(item)


def privacy_targets():
    targets = []
    skills_dir = ROOT / "skills"
    if skills_dir.is_dir():
        targets.extend(p for p in skills_dir.rglob("*") if p.is_file())
    targets.extend(p for p in ROOT.glob("README*") if p.is_file())
    return [p for p in targets if p.suffix.lower() in TEXT_SUFFIXES]


def check_privacy(errors):
    for path in privacy_targets():
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = path.relative_to(ROOT)
        for number, line in enumerate(text.splitlines(), 1):
            for pattern, kind in ((EMAIL, "email"), (PRIVATE_IP, "private IP"), (HOME_PATH, "home path")):
                for match in pattern.finditer(line):
                    errors.append(f"{rel}:{number}: {kind} {match.group(0)!r}")


def main():
    errors = []
    ids = []
    check_skills(errors, ids)
    check_external(errors, ids)
    check_unique(ids, errors)
    check_privacy(errors)
    for error in errors:
        print(f"error: {error}")
    if errors:
        print(f"{len(errors)} error(s)")
        sys.exit(1)
    print(f"ok: {len(ids)} entries")


if __name__ == "__main__":
    main()
