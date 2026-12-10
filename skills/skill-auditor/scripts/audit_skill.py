#!/usr/bin/env python3
import argparse
import json
import os
import re
from pathlib import Path

PERSONAL_PATH = re.compile(r"(?:/" + r"home/[^/\s]+|/" + r"Users/[^/\s]+|[A-Z]:\\Users\\[^\\\s]+)")

def read_frontmatter(text):
    if not text.startswith("---\n"):
        return {}, text
    match = re.search(r"(?m)^---\s*$", text[4:])
    if not match:
        return {}, text
    block = text[4:4 + match.start()].splitlines()
    body = text[4 + match.end():]
    values = {}
    index = 0
    while index < len(block):
        found = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", block[index])
        index += 1
        if not found:
            continue
        key, value = found.group(1), found.group(2).strip()
        if value in {">", "|", ">-", "|-"}:
            parts = []
            while index < len(block) and (not block[index].strip() or block[index][0] in " \t"):
                parts.append(block[index].strip())
                index += 1
            value = " ".join(part for part in parts if part)
        values[key] = value.strip("\"'")
    return values, body

def read_metadata(path):
    values = {}
    if not path.is_file():
        return values
    in_summary = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        found = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if found:
            key, value = found.groups()
            values[key] = value.strip()
            in_summary = key == "summary"
        elif in_summary:
            found = re.match(r"^\s+(en|sk):\s*(.+?)\s*$", line)
            if found:
                values["summary." + found.group(1)] = found.group(2).strip("\"'")
    return values

def load_categories(skill):
    for parent in (skill.resolve(), *skill.resolve().parents):
        path = parent / "catalog" / "categories.yaml"
        if path.is_file():
            categories = set(re.findall(r"\bid:\s*([a-z][a-z0-9-]*)", path.read_text(encoding="utf-8", errors="replace")))
            if categories:
                return categories, "catalog/categories.yaml", []
    return set(), "none", ["catalog/categories.yaml not found; category not validated."]

def add(checks, name, score, maximum, evidence, suggestion):
    status = "pass" if score == maximum else "needs work" if score else "fail"
    checks.append({"check": name, "score": score, "maximum": maximum, "status": status, "evidence": evidence, "suggestion": suggestion})

def audit(skill):
    skill = Path(skill)
    skill_text_path = skill / "SKILL.md"
    text = skill_text_path.read_text(encoding="utf-8", errors="replace") if skill_text_path.is_file() else ""
    frontmatter, body = read_frontmatter(text)
    metadata = read_metadata(skill / "meta.yaml")
    checks = []

    frontmatter_score = 20
    frontmatter_issues = []
    if not text.startswith("---\n") or not frontmatter:
        frontmatter_score -= 8
        frontmatter_issues.append("Add a valid YAML frontmatter block delimited by ---.")
    if frontmatter.get("name") != skill.name:
        frontmatter_score -= 6
        frontmatter_issues.append("Set frontmatter name to " + skill.name + ".")
    if not frontmatter.get("description"):
        frontmatter_score -= 6
        frontmatter_issues.append("Add a non-empty description field.")
    add(checks, "Frontmatter", frontmatter_score, 20, "name=" + str(frontmatter.get("name")) + ", description present=" + str(bool(frontmatter.get("description"))), " ".join(frontmatter_issues) or "Keep the valid frontmatter and folder name aligned.")

    description = frontmatter.get("description", "")
    description_score = 15
    description_issues = []
    if not 80 <= len(description) <= 500:
        description_score -= 7
        description_issues.append("Keep the description between 80 and 500 characters.")
    has_purpose = len(description.split()) >= 8
    has_trigger = bool(re.search(r"(?i)\b(use (?:when|for|this|it|before|after|whenever)|when (?:the user|asked|asking|you)|triggers?\b|whenever|before |after |if the user)", description))
    if not has_purpose:
        description_score -= 4
        description_issues.append("State the task the skill performs in one full sentence.")
    if not has_trigger:
        description_score -= 4
        description_issues.append("Add a clear use-when sentence with concrete trigger phrases.")
    add(checks, "Description and triggers", description_score, 15, "description length=" + str(len(description)) + ", purpose=" + str(has_purpose) + ", trigger=" + str(has_trigger), " ".join(description_issues) or "Keep the purpose and concrete use-when triggers explicit.")

    body_lines = len(body.splitlines())
    ordered_steps = bool(re.search(r"(?m)^\s*1\.\s+\S+", body))
    procedure = "## Procedure" in body
    procedure_score = 20
    procedure_issues = []
    if not 60 <= body_lines <= 150:
        procedure_score -= 8
        procedure_issues.append("Keep the procedure body between 60 and 150 lines.")
    if not ordered_steps or not procedure:
        procedure_score -= 12
        procedure_issues.append("Add an imperative, numbered procedure under ## Procedure.")
    add(checks, "Procedure quality", procedure_score, 20, "body lines=" + str(body_lines) + ", procedure heading=" + str(procedure) + ", numbered steps=" + str(ordered_steps), " ".join(procedure_issues) or "Keep the ordered procedure concise and actionable.")

    safety_section = re.search(r"(?im)^#{1,4}\s+.*(safety|rules|guardrail|constraint|important|do not|never)", body) is not None
    approval_rule = bool(re.search(r"(?i)(approval|approved|permission|authorization)", body))
    sensitive_rule = bool(re.search(r"(?i)(redact|sensitive|personal data|secret|privacy)", body))
    safety_score = 15
    safety_issues = []
    if not safety_section:
        safety_score -= 5
        safety_issues.append("Add a Safety or Rules section.")
    if not approval_rule:
        safety_score -= 5
        safety_issues.append("State which changes or destructive actions require approval.")
    if not sensitive_rule:
        safety_score -= 5
        safety_issues.append("Add explicit handling rules for sensitive information.")
    add(checks, "Safety", safety_score, 15, "section=" + str(safety_section) + ", approval rule=" + str(approval_rule) + ", sensitive-data rule=" + str(sensitive_rule), " ".join(safety_issues) or "Keep approval and sensitive-data handling rules explicit.")

    scripts_dir = skill / "scripts"
    scripts = sorted(path for path in scripts_dir.iterdir() if path.is_file() and path.suffix in {".py", ".sh"}) if scripts_dir.is_dir() else []
    executable = all(os.access(path, os.X_OK) for path in scripts)
    missing_references = [path.name for path in scripts if "scripts/" + path.name not in body]
    code_blocks = re.findall(r"```(?:bash|sh)\s*\n(.*?)```", body, re.S)
    concrete_commands = any(re.search(r"(?m)^\s*(?:python3|bash|git|command|exiftool|gitleaks|trufflehog)\s+", block) for block in code_blocks)
    command_score = 15
    command_issues = []
    if not concrete_commands:
        command_score -= 5
        command_issues.append("Include copyable shell commands in bash or sh code fences.")
    if not executable:
        command_score -= 5
        command_issues.append("Make each bundled Python or shell script executable.")
    if missing_references:
        command_score -= 5
        command_issues.append("Reference bundled scripts relatively as " + ", ".join("scripts/" + name for name in missing_references) + ".")
    add(checks, "Commands and scripts", command_score, 15, "scripts=" + str(len(scripts)) + ", executable=" + str(executable) + ", concrete commands=" + str(concrete_commands), " ".join(command_issues) or "Keep commands copyable and bundled script references skill-relative.")

    disclosure_score = 10
    disclosure_issues = []
    if len(text.encode("utf-8")) > 12000:
        disclosure_score -= 5
        disclosure_issues.append("Move detailed reference material to separate files under the skill folder.")
    if body.count("## ") < 4:
        disclosure_score -= 5
        disclosure_issues.append("Use clear sections to keep instructions scannable.")
    add(checks, "Progressive disclosure", disclosure_score, 10, "SKILL.md bytes=" + str(len(text.encode("utf-8"))) + ", sections=" + str(body.count("## ")), " ".join(disclosure_issues) or "Keep the main instructions focused and move lengthy references out.")

    categories, category_source, warnings = load_categories(skill)
    category_ok = metadata.get("category") in categories if categories else bool(metadata.get("category"))
    origin_ok = metadata.get("origin") in {"original", "new"}
    tags_ok = metadata.get("tags", "").startswith("[") and metadata.get("tags", "").endswith("]")
    requires_ok = metadata.get("requires", "").startswith("[") and metadata.get("requires", "").endswith("]")
    summaries_ok = bool(metadata.get("summary.en")) and bool(metadata.get("summary.sk"))
    text_files = [text]
    for path in skill.rglob("*"):
        if path.is_file() and path != skill_text_path and path.suffix in {".md", ".yaml", ".yml", ".py", ".sh", ".txt"}:
            text_files.append(path.read_text(encoding="utf-8", errors="replace"))
    personal_paths = any(PERSONAL_PATH.search(content) for content in text_files)
    metadata_score = 5
    metadata_issues = []
    for valid, message in ((category_ok, "Use a category listed in the contract."), (origin_ok, "Set origin to original or new."), (tags_ok and requires_ok, "Provide tags and requires as YAML arrays."), (summaries_ok, "Provide non-empty summary.en and summary.sk values."), (not personal_paths, "Replace hardcoded personal home paths with generic paths.")):
        if not valid:
            metadata_score -= 1
            metadata_issues.append(message)
    add(checks, "Metadata and privacy", metadata_score, 5, "category=" + str(metadata.get("category")) + ", category source=" + category_source + ", category entries=" + str(len(categories)) + ", origin=" + str(metadata.get("origin")) + ", summaries=" + str(summaries_ok) + ", personal paths=" + str(bool(personal_paths)), " ".join(metadata_issues) or "Keep metadata contract-compliant and free of personal paths.")

    total = sum(item["score"] for item in checks)
    maximum = sum(item["maximum"] for item in checks)
    return {"skill": skill.name, "checks": checks, "total": total, "maximum": maximum, "warnings": warnings}

def markdown(result):
    lines = ["| Check | Score | Status | Evidence | Concrete diff suggestion |", "|---|---:|---|---|---|"]
    for row in result["checks"]:
        values = [row["check"], str(row["score"]) + "/" + str(row["maximum"]), row["status"], row["evidence"], row["suggestion"]]
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in values) + " |")
    lines.extend("" if not result["warnings"] else ["", "Warnings: " + "; ".join(result["warnings"])])
    lines.extend(["", "Total: " + str(result["total"]) + "/" + str(result["maximum"])])
    blocking = [row for row in result["checks"] if row["status"] == "fail"]
    lines.extend(["", "Blocking issues: " + ("; ".join(row["check"] for row in blocking) if blocking else "None")])
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser(description="Mechanical quality checks for an Agent Skill folder.")
    parser.add_argument("--skill", required=True)
    parser.add_argument("--json")
    args = parser.parse_args()
    if not os.path.isfile(os.path.join(args.skill, "SKILL.md")):
        print("Error: no SKILL.md in " + args.skill)
        return 2
    result = audit(args.skill)
    print(markdown(result), end="")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
    return 1 if any(row["status"] == "fail" for row in result["checks"]) else 0

if __name__ == "__main__":
    raise SystemExit(main())
