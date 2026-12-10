#!/usr/bin/env python3
import argparse
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b")
SAFE_EMAIL_DOMAIN = re.compile(r"(?i)(?:^|\.)(?:example\.(?:com|org|net)|[a-z]+\.invalid|[a-z]+\.test|localhost|users\.noreply\.github\.com)$")
PHONE = re.compile(r"(?<![\w.:/-])(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?|\d{2,4}[ .-])\d{2,4}[ .-]\d{2,4}(?:[ .-]\d{2,4})?(?![\w.:/-])")
PLUS_PHONE = re.compile(r"(?<![\w])\+\d{8,14}(?!\d)")
IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.]*\w)")
IPV6 = re.compile(r"(?<![\w:])(?:[0-9A-Fa-f]{1,4}:){3,7}[0-9A-Fa-f]{1,4}(?![\w:])|(?<![\w:])(?:[0-9A-Fa-f]{1,4}:){1,6}:[0-9A-Fa-f]{1,4}(?![\w:])")
HOME = re.compile(r"(?:/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._ -]+?(?=/)|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+)")
HOST = re.compile(r"(?<![\w.-])(?:[A-Za-z0-9-]+\.)+(?:local|lan|home|internal|corp|localdomain|intranet)\b", re.I)
PDF_META = re.compile(rb"/(Author|Creator|Producer)\s*\(([^)]{1,200})\)")
SKIPPED_DIRS = {".git", ".hg", ".svn", "node_modules", "__pycache__"}
IMAGES = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".heic", ".webp")
OFFICE = (".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp")
LEGACY = (".doc", ".xls", ".ppt")
DOC_RANGES = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]
MAX_SIZE = 20_000_000


def mask(value):
    return value[:2] + "... (" + str(len(value)) + " chars)"


def ip_finding(text):
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return None
    if ip.is_loopback or ip.is_unspecified or ip.is_multicast or any(ip in net for net in DOC_RANGES if ip.version == 4):
        return None
    kind = "private" if ip.is_private or ip.is_link_local else "public"
    return "IPv" + str(ip.version) + " address (" + kind + ")"


def scan_text(text, path, names):
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        where = (path, str(number))
        for match in EMAIL.finditer(line):
            if not SAFE_EMAIL_DOMAIN.search(match.group(1)):
                rows.append(where + ("Email address", mask(match.group(0)), "[EMAIL]"))
        for pattern in (PHONE, PLUS_PHONE):
            for match in pattern.finditer(line):
                digits = re.sub(r"\D", "", match.group(0))
                if 9 <= len(digits) <= 15 and not re.fullmatch(r"\d{4}[ .-]\d{2}[ .-]\d{2}", match.group(0)):
                    rows.append(where + ("Phone number", mask(match.group(0)), "[PHONE]"))
        for pattern in (IPV4, IPV6):
            for match in pattern.finditer(line):
                kind = ip_finding(match.group(0))
                if kind:
                    rows.append(where + (kind, mask(match.group(0)), "192.0.2.1" if ":" not in match.group(0) else "2001:db8::1"))
        for match in HOME.finditer(line):
            rows.append(where + ("Absolute home path", mask(match.group(0)), "~"))
        for match in HOST.finditer(line):
            rows.append(where + ("Internal hostname", mask(match.group(0)), "host.example.invalid"))
        for name in names:
            if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", line, re.I):
                rows.append(where + ("Supplied personal name", mask(name), "[PERSON]"))
    return rows


def exiftool_rows(path, relative, image):
    exe = shutil.which("exiftool")
    if not exe:
        return [], True
    fields = ["-GPSLatitude", "-GPSLongitude", "-Artist", "-Copyright", "-OwnerName", "-SerialNumber", "-Author", "-Creator", "-LastModifiedBy"]
    try:
        result = subprocess.run([exe, "-j", "-n", *fields, path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
        data = json.loads(result.stdout.decode("utf-8", errors="replace"))
    except (subprocess.CalledProcessError, json.JSONDecodeError, OSError):
        return [], True
    rows = []
    for key, value in (data[0] if data else {}).items():
        if key == "SourceFile" or value in ("", None):
            continue
        label = "GPS location in " if key.startswith("GPS") else "Identity metadata (" + key + ") in "
        rows.append((relative, "-", label + ("image" if image else "document"), mask(str(value)), "strip with exiftool -all="))
    return rows, False


def office_rows(path, relative):
    rows = []
    wanted = {"creator", "lastmodifiedby", "initial-creator", "author", "manager", "company"}
    try:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.endswith(("core.xml", "app.xml", "meta.xml")):
                    for element in ET.fromstring(archive.read(name)).iter():
                        tag = element.tag.rsplit("}", 1)[-1].lower()
                        if tag in wanted and (element.text or "").strip():
                            rows.append((relative, "-", "Document author metadata (" + tag + ")", mask(element.text.strip()), "remove author properties"))
    except (zipfile.BadZipFile, OSError, ET.ParseError):
        return rows, True
    return rows, False


def scan(root, names):
    rows = []
    skipped = []
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS and not os.path.islink(os.path.join(directory, d)))
        for name in sorted(files):
            path = os.path.join(directory, name)
            relative = os.path.relpath(path, root)
            lower = name.lower()
            if os.path.islink(path):
                continue
            try:
                if os.path.getsize(path) > MAX_SIZE:
                    skipped.append(relative + " (too large)")
                    continue
                if lower.endswith(IMAGES) or lower.endswith(LEGACY):
                    found, incomplete = exiftool_rows(path, relative, lower.endswith(IMAGES))
                    rows.extend(found)
                    if incomplete:
                        skipped.append(relative + " (metadata needs exiftool)")
                    continue
                if lower.endswith(OFFICE):
                    found, incomplete = office_rows(path, relative)
                    rows.extend(found)
                    if incomplete:
                        skipped.append(relative + " (unreadable archive)")
                    continue
                with open(path, "rb") as handle:
                    data = handle.read()
            except OSError:
                skipped.append(relative + " (unreadable)")
                continue
            if lower.endswith(".pdf"):
                for key, value in PDF_META.findall(data):
                    rows.append((relative, "-", "PDF metadata (" + key.decode() + ")", mask(value.decode("latin-1")), "remove author metadata"))
                continue
            if b"\0" in data[:8192]:
                continue
            rows.extend(scan_text(data.decode("utf-8", errors="replace"), relative, names))
    return sorted(set(rows)), skipped


def render(rows, skipped):
    lines = ["| File | Line | Finding | Value (masked) | Suggested replacement |", "|---|---:|---|---|---|"]
    for row in rows:
        lines.append("| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |")
    lines.extend(["", "Findings: " + str(len(rows))])
    if skipped:
        lines.append("Not fully scanned: " + ", ".join(skipped))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Find personal data and identifying metadata before publishing.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--names", default="")
    parser.add_argument("--output")
    parser.add_argument("--json")
    args = parser.parse_args()
    if not os.path.isdir(args.root):
        print("Error: --root is not a directory", file=sys.stderr)
        return 2
    names = [n.strip() for n in args.names.split(",") if n.strip()]
    rows, skipped = scan(os.path.abspath(args.root), names)
    text = render(rows, skipped)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(text)
        print("Findings: " + str(len(rows)) + " (report written to " + args.output + ")")
    else:
        sys.stdout.write(text)
    if args.json:
        keys = ("file", "line", "finding", "value_masked", "suggested_replacement")
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump({"findings": [dict(zip(keys, row)) for row in rows], "not_fully_scanned": skipped}, handle, indent=2)
    return 1 if rows else 0


if __name__ == "__main__":
    raise SystemExit(main())
