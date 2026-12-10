---
name: privacy-scrub
description: Find personal data in files, repositories, and documents before publishing or sharing. Use for privacy reviews, pre-publication checks, document sanitization, repository redaction, EXIF review, or when asked to detect emails, phone numbers, IP addresses, usernames in paths, names, GPS, or document metadata.
---

# Privacy Scrub

## Safety

- Make replacements only after explicit approval.
- Preserve original copies outside the work area until review is complete.
- Never copy personal data into reports or prompts without a clear need.
- Redact values in terminal and final output.
- Distinguish metadata findings from embedded content findings.
- Do not infer identity beyond confirmed context.

## Procedure

1. Confirm the target paths and whether real names were supplied by the requester.
2. Do not request or collect personal data unless it is needed for matching and the requester has authorized it.
3. Check whether EXIF tooling is installed:
   ```bash
   command -v exiftool || true
   ```
4. Run the built-in scanner:
   ```bash
   python3 scripts/scrub_scan.py --root /path/to/repository --output /tmp/privacy-findings.md
   ```
   Values are masked in all output; the exit code is 1 when anything is found. Run this command from the installed `privacy-scrub` skill directory and replace the generic target path.
5. Add confirmed names supplied by the requester:
   ```bash
   python3 scripts/scrub_scan.py --root /path/to/repository --names "NAME_TO_CHECK" --output /tmp/privacy-findings.md
   ```
6. Provide an alternate machine-readable output when needed:
   ```bash
   python3 scripts/scrub_scan.py --root /path/to/repository --json /tmp/privacy-findings.json
   ```
7. For PDF, Office, and image metadata:
   - Inspect PDF author, creator, producer, and subject fields.
   - Inspect core and extended properties in DOCX, XLSX, PPTX, ODT, ODS, and ODP ZIP packages.
   - Inspect legacy DOC, XLS, and PPT metadata only through ExifTool; without it, report these files as not fully scanned.
   - Use ExifTool when present to read JPEG, PNG, TIFF, HEIC, WebP, and PDF metadata.
   - Treat GPS coordinates, camera identifiers, and software identifiers as sensitive where applicable.
   - Treat a nonzero "Items not fully scanned" count as an incomplete review.
8. Triage each row:
   - Confirm whether the value belongs to a real person.
   - Separate public product or organization identifiers from personal identifiers.
   - Mark false positives with a reason.
   - Mark uncertain findings for owner review.
9. Select replacement classes:
   - Use `[REDACTED]` for sensitive values.
   - Use `[EMAIL]` for email addresses and `[PHONE]` for phone numbers.
   - Use `192.0.2.1` or `2001:db8::1` for documentation IP addresses.
   - Use `host.example.invalid` for internal hostnames.
   - Use `~` for absolute home paths.
   - Use `[PERSON]` for confirmed personal names.
10. Present the table before changing files.
11. Obtain explicit approval to replace findings.
12. After approval, apply replacements with repository-safe tooling or controlled script changes.
13. Re-run the scanner and verify metadata removal.
14. For images, prefer approved metadata stripping:
   ```bash
   exiftool -overwrite_original -all= "path/to/approved-image"
   ```
15. For Office documents, inspect package metadata after export or conversion.
16. Report only aggregate counts and representative redacted findings.

## Replacement Rules

- Replace complete values, not substrings that could corrupt shared identifiers.
- Avoid preserving original values in backups or generated output.
- Remove author metadata rather than replacing it with a real identity.
- Preserve document structure and approved formatting.
- Verify links, references, and tests after text replacement.

## Output Format

| File | Line | Finding | Suggested replacement |

Add:

- Source scope and files skipped.
- Confirmed, likely, false positive, and unresolved counts.
- Metadata findings by format.
- Approval status.
- Files changed and post-change verification result.
