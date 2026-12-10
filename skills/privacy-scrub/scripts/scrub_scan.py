#!/usr/bin/env python3
import argparse
import ipaddress
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import PureWindowsPath

EMAIL = re.compile(r"(?<![\w.-])[A-Za-z0-9.!$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?![\w.-])")
PHONE = re.compile(r"(?<!\d)(?:\+\d{1,3}[ .-]?)?(?:\(?\d{2,4}\)?[ .-]?)\d{3}[ .-]?\d{3,4}(?!\d)")
IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
IPV6 = re.compile(r"(?<![:\w])(?:[0-9A-Fa-f]{1,4}:){2,7}[0-9A-Fa-f]{0,4}(?![:\w])")
HOME = re.compile(r"(?:/(?:home|Users)/[^/\s]+|[A-Za-z]:\\Users\\[^\\\s]+)")
HOSTNAME = re.compile(r"\b(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+(?:[A-Za-z]{2,63}|local)\b", re.I)
PDF_AUTHOR = re.compile(r"/Author\s*\(([^)]{1,200})\)")
SKIPPED_DIRS = {".git", ".hg", ".svn"}

def valid_ip(value):
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False

def decode(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1", errors="replace")

def exiftool_rows(path, image):
    executable = shutil.which("exiftool")
    if not executable:
        return [], True
    requested = ["-GPSLatitude", "-GPSLongitude", "-GPSPosition", "-Artist", "-Copyright"] if image else ["-Author", "-Creator", "-Producer", "-Subject"]
    try:
        result = subprocess.run([executable, "-j", *requested, path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
        data = json.loads(result.stdout.decode("utf-8", errors="replace"))
    except (subprocess.CalledProcessError, json.JSONDecodeError, OSError):
        return [], True
    rows = []
    if data:
        sensitive = {"GPSLatitude", "GPSLongitude", "GPSPosition", "Artist", "Copyright"} if image else {"Author", "Creator", "Producer", "Subject"}
        for key, value in data[0].items():
            if key in sensitive:
                label = "GPS metadata" if key.startswith("GPS") else "Image author/copyright metadata" if image else "PDF author or document metadata"
                rows.append([path, "-", label, "[REDACTED]"])
    return rows, False

def office_metadata_rows(path):
    rows = []
    if not path.lower().endswith((".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp")):
        return rows, False
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            candidates = [name for name in names if name.endswith(("core.xml", "extended.xml", "meta.xml"))]
            for name in candidates:
                root = ET.fromstring(archive.read(name))
                local_names = {"creator", "lastmodifiedby", "initial-creator", "title", "author", "manager", "company"}
                if any(element.tag.rsplit("}", 1)[-1].lower() in local_names and (element.text or "").strip() for element in root.iter()):
                    rows.append([path, "-", "Office document author or identity metadata", "[REDACTED]"])
    except (zipfile.BadZipFile, OSError, KeyError, ET.ParseError):
        return rows, True
    return rows, False

def scan_text(text, path, names):
    rows = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for match in EMAIL.findall(line):
            rows.append([path, str(line_number), "Email address", "example.invalid"])
        for match in PHONE.findall(line):
            rows.append([path, str(line_number), "Phone number", "[REDACTED]"])
        for match in IPV4.findall(line):
            if valid_ip(match):
                rows.append([path, str(line_number), "IPv4 address", "[REDACTED]"])
        for match in IPV6.findall(line):
            if valid_ip(match):
                rows.append([path, str(line_number), "IPv6 address", "[REDACTED]"])
        for match in HOME.findall(line):
            rows.append([path, str(line_number), "Absolute home path", "~"])
        for match in HOSTNAME.findall(line):
            rows.append([path, str(line_number), "Hostname or domain", "[HOSTNAME_REDACTED]"])
        for name in names:
            if name and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", line, re.I):
                rows.append([path, str(line_number), "Supplied personal name", "[PERSON]"])
    return rows

def scan(root, names):
    rows = []
    skipped = 0
    def walk_error(_):
        nonlocal skipped
        skipped += 1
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
            try:
                if os.path.islink(path):
                    skipped += 1
                    continue
                if os.path.getsize(path) > 20_000_000:
                    skipped += 1
                    continue
                if name.lower().endswith((".jpg", ".jpeg", ".png", ".tiff", ".tif", ".heic", ".webp")):
                    metadata_rows, incomplete = exiftool_rows(path, True)
                    rows.extend([[relative, line, finding, replacement] for _, line, finding, replacement in metadata_rows])
                    skipped += int(incomplete)
                    continue
                legacy_office = name.lower().endswith((".doc", ".xls", ".ppt"))
                if legacy_office:
                    metadata_rows, incomplete = exiftool_rows(path, False)
                    rows.extend([[relative, line, finding, replacement] for _, line, finding, replacement in metadata_rows])
                    skipped += int(incomplete)
                else:
                    office_rows, office_incomplete = office_metadata_rows(path)
                    rows.extend([[relative, line, finding, replacement] for _, line, finding, replacement in office_rows])
                    skipped += int(office_incomplete)
                with open(path, "rb") as handle:
                    text = decode(handle.read())
                rows.extend(scan_text(text, relative, names))
                if name.lower().endswith(".pdf"):
                    metadata_rows, incomplete = exiftool_rows(path, False)
                    rows.extend([[relative, line, finding, replacement] for _, line, finding, replacement in metadata_rows])
                    skipped += int(incomplete)
                    for match in PDF_AUTHOR.findall(text):
                        rows.append([relative, "-", "PDF author metadata", "[REDACTED]"])
            except (OSError, PermissionError):
                skipped += 1
    return sorted(set(tuple(row) for row in rows)), skipped

def markdown(rows, skipped):
    lines = ["| File | Line | Finding | Suggested replacement |", "|---|---:|---|---|"]
    for row in rows:
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |")
    lines.extend(["", "Items not fully scanned: " + str(skipped)])
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--names", default="")
    parser.add_argument("--output")
    parser.add_argument("--json")
    args = parser.parse_args()
    if not os.path.isdir(args.root):
        parser.error("--root must be an accessible directory")
    names = [value.strip() for value in args.names.split(",") if value.strip()]
    rows, skipped = scan(args.root, names)
    rendered = markdown(rows, skipped)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered)
    else:
        print(rendered, end="")
    if args.json:
        payload = {
            "findings": [{"file": row[0], "line": row[1], "finding": row[2], "suggested_replacement": row[3]} for row in rows],
            "items_not_fully_scanned": skipped,
        }
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
