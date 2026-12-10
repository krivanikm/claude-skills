#!/usr/bin/env python3
import argparse
import math
import os
import re
import subprocess
import sys
from collections import Counter

PATTERNS = {
    "AWS access key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "AWS secret assignment": re.compile(r"(?i)(aws[_-]?secret[_-]?access[_-]?key|aws_secret_key)\s*[:=]\s*[\"']?([A-Za-z0-9/+=]{32,})"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "GitLab token": re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "Bearer token": re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    "Private key": re.compile(r"-----BEGIN(?: RSA| EC| OPENSSH| DSA)? PRIVATE KEY-----"),
    "Password assignment": re.compile(r"(?i)(password|passwd|pwd|secret)\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']"),
    "Credential URL": re.compile(r"(?i)\b(?:https?|ftp)://[^/\s:@]+:[^/\s@]+@"),
    "Generic API key": re.compile(r"(?i)(api[_-]?key|client[_-]?secret|access[_-]?token)\s*[:=]\s*[\"']([A-Za-z0-9_.-]{16,})[\"']"),
}
SKIPPED_DIRS = {".git", ".hg", ".svn"}
ENVIRONMENT_FILE = re.compile(r"^\.env(?:\..+)?$")

def entropy(value):
    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum((count / length) * math.log2(count / length) for count in counts.values())

def decode(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1", errors="replace")

def scan_text(text, location, history=False):
    findings = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for name, pattern in PATTERNS.items():
            if pattern.search(line):
                findings.append([location, str(line_number), name, "high" if name != "Generic API key" else "medium", "git-history" if history else "working-tree"])
        token_matches = re.findall(r"[A-Za-z0-9+/=_-]{24,}", line)
        for token in token_matches:
            if entropy(token) >= 4.5:
                findings.append([location, str(line_number), "High entropy token", "medium", "git-history" if history else "working-tree"])
    return findings

def scan_worktree(root):
    findings = []
    skipped = 0
    def walk_error(_):
        raise RuntimeError("Unable to read all working-tree entries; the scan is incomplete.")
    for directory, dirs, files in os.walk(root, onerror=walk_error):
        kept_dirs = []
        for name in dirs:
            path = os.path.join(directory, name)
            if name in SKIPPED_DIRS:
                continue
            if os.path.islink(path):
                skipped += 1
                continue
            kept_dirs.append(name)
        dirs[:] = kept_dirs
        for name in files:
            path = os.path.join(directory, name)
            relative = os.path.relpath(path, root)
            if ENVIRONMENT_FILE.fullmatch(name) and name not in {".env.example", ".env.sample", ".env.template"}:
                findings.append([relative, "-", "Environment file", "high", "working-tree"])
            try:
                if os.path.islink(path):
                    skipped += 1
                    continue
                if os.path.getsize(path) > 10_000_000:
                    skipped += 1
                    continue
                with open(path, "rb") as handle:
                    text = decode(handle.read())
            except (OSError, PermissionError):
                skipped += 1
                continue
            findings.extend(scan_text(text, relative))
    return findings, skipped

def git_output(root, arguments):
    try:
        result = subprocess.run(["git", "-C", root, *arguments], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    except FileNotFoundError as error:
        raise RuntimeError("Git is not installed; the history scan could not run.") from error
    if result.returncode:
        raise RuntimeError("A Git command failed; the history scan could not be completed.")
    return result.stdout

def scan_history(root):
    findings = []
    skipped = 0
    commits = git_output(root, ["rev-list", "--all"]).decode("utf-8", errors="replace").splitlines()
    seen_blobs = set()
    for commit in commits:
        entries = git_output(root, ["ls-tree", "-r", "-z", commit]).split(b"\0")
        for entry in entries:
            if not entry:
                continue
            parts = entry.split(None, 3)
            if len(parts) != 4:
                continue
            blob = parts[2].decode("ascii", errors="replace")
            path = parts[3].decode("utf-8", errors="replace")
            filename = path.rsplit("/", 1)[-1]
            if ENVIRONMENT_FILE.fullmatch(filename) and filename not in {".env.example", ".env.sample", ".env.template"}:
                findings.append([path, "-", "Environment file", "high", "git-history"])
            if blob in seen_blobs:
                continue
            seen_blobs.add(blob)
            data = git_output(root, ["cat-file", "blob", blob])
            if len(data) > 10_000_000:
                skipped += 1
                continue
            findings.extend(scan_text(decode(data), path, history=True))
    return findings, skipped

def render(rows, skipped):
    lines = ["| File or commit | Line | Detector | Confidence | Source |", "|---|---:|---|---|---|"]
    for row in sorted(set(tuple(item) for item in rows)):
        lines.append("| " + " | ".join(value.replace("|", "\\|") for value in row) + " |")
    lines.extend(["", "Files skipped: " + str(skipped)])
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--history", dest="history", action="store_true")
    scope.add_argument("--no-history", dest="history", action="store_false")
    parser.set_defaults(history=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print("Error: --root must be an accessible directory.", file=sys.stderr)
        return 2
    try:
        rows, skipped = scan_worktree(root)
        if args.history:
            history_rows, history_skipped = scan_history(root)
            rows.extend(history_rows)
            skipped += history_skipped
    except RuntimeError as error:
        print("Error: " + str(error), file=sys.stderr)
        return 2
    output = render(rows, skipped)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(output)
    else:
        sys.stdout.write(output)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
