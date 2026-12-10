#!/usr/bin/env python3
import argparse
import math
import os
import re
import subprocess
import sys
from collections import Counter

PATTERNS = [
    ("AWS access key", "high", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), 0),
    ("AWS secret key", "high", re.compile(r"(?i)aws[_-]?secret[_-]?(?:access[_-]?)?key\s*[:=]\s*[\"']?([A-Za-z0-9/+=]{40})\b"), 1),
    ("GitHub token", "high", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"), 0),
    ("GitLab token", "high", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"), 0),
    ("Slack token", "high", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b"), 0),
    ("Stripe key", "high", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}\b"), 0),
    ("Google API key", "high", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), 0),
    ("OpenAI or Anthropic key", "high", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{32,}\b"), 0),
    ("JWT", "medium", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), 0),
    ("Private key", "high", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY(?: BLOCK)?-----"), 0),
    ("Bearer token", "medium", re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._~+/=-]{24,})"), 1),
    ("Credentials in URL", "high", re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^/\s:@]+:([^/\s@]{3,})@"), 1),
    ("Password assignment", "medium", re.compile(r"(?i)\b(?:password|passwd|pwd|secret)\w*\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']"), 1),
    ("Generic API key", "medium", re.compile(r"(?i)\b(?:api[_-]?key|client[_-]?secret|access[_-]?token|auth[_-]?token)\s*[:=]\s*[\"']?([A-Za-z0-9_./+=-]{16,})"), 1),
]
PLACEHOLDER = re.compile(r"(?i)example|your[_-]|changeme|placeholder|xxxx|<[^>]+>|\$\{|\{\{|dummy|sample|redacted|\*{4}")
TOKEN = re.compile(r"[A-Za-z0-9+/=_-]{24,}")
ENV_NAME = re.compile(r"^\.env(?:\..+)?$")
ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
SKIPPED_DIRS = {".git", ".hg", ".svn", "node_modules", "__pycache__"}
MAX_SIZE = 5_000_000


def entropy(value):
    counts = Counter(value)
    total = len(value)
    return -sum(c / total * math.log2(c / total) for c in counts.values())


def redact(value):
    return value[:4] + "... (" + str(len(value)) + " chars)"


def is_env_file(path):
    name = path.rsplit("/", 1)[-1]
    return bool(ENV_NAME.match(name)) and name not in ENV_TEMPLATES


def scan_line(line):
    hits = []
    for detector, confidence, pattern, group in PATTERNS:
        for match in pattern.finditer(line):
            value = match.group(group)
            if group and PLACEHOLDER.search(value):
                continue
            hits.append((detector, confidence, redact(value) if detector != "Private key" else "header"))
    if hits:
        return hits
    for token in TOKEN.findall(line):
        if "//" in token or token.startswith("/") or re.fullmatch(r"[0-9a-fA-F]+", token):
            continue
        if not (re.search(r"\d", token) and re.search(r"[a-z]", token) and re.search(r"[A-Z]", token)):
            continue
        if PLACEHOLDER.search(token):
            continue
        if entropy(token) >= 4.3:
            hits.append(("High entropy string", "low", redact(token)))
    return hits


def scan_worktree(root):
    rows = []
    skipped = []
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS and not os.path.islink(os.path.join(directory, d)))
        for name in sorted(files):
            path = os.path.join(directory, name)
            relative = os.path.relpath(path, root)
            if os.path.islink(path):
                continue
            if is_env_file(relative):
                rows.append(("working tree", relative, "-", "Environment file", "high", "not shown"))
            try:
                if os.path.getsize(path) > MAX_SIZE:
                    skipped.append(relative + " (too large)")
                    continue
                with open(path, "rb") as handle:
                    data = handle.read()
            except OSError:
                skipped.append(relative + " (unreadable)")
                continue
            if b"\0" in data[:8192]:
                continue
            for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
                for detector, confidence, shown in scan_line(line):
                    rows.append(("working tree", relative, str(number), detector, confidence, shown))
    return rows, skipped


def scan_history(root):
    rows = []
    command = ["git", "-C", root, "log", "--all", "--no-ext-diff", "--text", "-U0", "--format=commit %H", "-p"]
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        raise RuntimeError("git is not installed")
    commit = path = ""
    number = 0
    for raw in process.stdout:
        line = raw.decode("utf-8", errors="replace").rstrip("\n")
        if line.startswith("commit ") and len(line) == 47:
            commit = line[7:15]
            path = ""
        elif line.startswith("diff --git "):
            path = ""
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else ""
            if path and is_env_file(path):
                rows.append(("commit " + commit, path, "-", "Environment file", "high", "not shown"))
        elif line.startswith("@@"):
            match = re.search(r"\+(\d+)", line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and path:
            for detector, confidence, shown in scan_line(line[1:]):
                rows.append(("commit " + commit, path, str(number), detector, confidence, shown))
            number += 1
    error = process.stderr.read().decode("utf-8", errors="replace")
    if process.wait() != 0:
        raise RuntimeError("git log failed: " + error.strip().splitlines()[-1] if error.strip() else "git log failed")
    return rows


def render(rows, notes):
    lines = ["| Source | File | Line | Detector | Confidence | Value (redacted) |", "|---|---|---:|---|---|---|"]
    for row in sorted(set(rows)):
        lines.append("| " + " | ".join(v.replace("|", "\\|") for v in row) + " |")
    lines.append("")
    lines.append("Findings: " + str(len(set(rows))))
    lines.extend(notes)
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Built-in secret scanner (fallback when gitleaks or trufflehog is missing).")
    parser.add_argument("--root", default=".")
    parser.add_argument("--no-history", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print("Error: --root is not a directory", file=sys.stderr)
        return 2
    notes = []
    try:
        rows, skipped = scan_worktree(root)
        if skipped:
            notes.append("Skipped files (scan incomplete): " + ", ".join(skipped))
        if args.no_history:
            notes.append("History NOT scanned (--no-history).")
        elif os.path.isdir(os.path.join(root, ".git")):
            rows.extend(scan_history(root))
        else:
            notes.append("History NOT scanned: no .git directory in root.")
    except RuntimeError as error:
        print("Error: " + str(error), file=sys.stderr)
        return 2
    output = render(rows, notes)
    if args.output:
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(output)
        print("Findings: " + str(len(set(rows))) + " (report written to " + args.output + ")")
    else:
        sys.stdout.write(output)
    return 1 if rows else 0


if __name__ == "__main__":
    raise SystemExit(main())
