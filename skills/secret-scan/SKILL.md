---
name: secret-scan
description: Scan working trees and Git history for API keys, tokens, private keys, environment files, and credential-bearing URLs before pushing or making a repository public. Use when asked to run a secret scan, check for exposed credentials, perform a pre-push security check, or inspect history for leaked secrets.
---

# Secret Scan

## Safety

- Treat findings as sensitive.
- Never print full secret values in terminal output or reports.
- Write scanner reports with `umask 077` and delete them when triage is done.
- TruffleHog JSON contains raw secrets; never display it, extract only detector name and location with `jq`.
- Rotate credentials before rewriting history; exposed credentials remain exposed until revoked.
- Do not rewrite history or force-push unless the requester explicitly approves it.
- Run destructive Git commands only after approval and a verified backup or remote backup.

## Procedure

1. Confirm the target repository and scan both its working tree and complete Git history by default; use a working-tree-only scan only when the requester explicitly excludes history.
2. Verify that the target repository has an accessible working tree and Git metadata; run Git-based scanner commands from its root.
3. Check for installed scanners.
   ```bash
   command -v gitleaks || true
   command -v trufflehog || true
   ```
4. Run Gitleaks when available:
   ```bash
   umask 077
   history_report=$(mktemp /tmp/gitleaks-history.XXXXXX)
   working_report=$(mktemp /tmp/gitleaks-working-tree.XXXXXX)
   gitleaks git . --report-format json --report-path "$history_report" --redact
   gitleaks dir . --report-format json --report-path "$working_report" --redact
   ```
5. If Gitleaks is unavailable but TruffleHog is installed, scan both scopes:
   ```bash
   umask 077
   working_report=$(mktemp /tmp/trufflehog-working-tree.XXXXXX)
   history_report=$(mktemp /tmp/trufflehog-history.XXXXXX)
   trufflehog filesystem . --json --no-verification > "$working_report"
   trufflehog git "file://$(pwd)" --json --no-verification > "$history_report"
   jq -r '[.DetectorName, (.SourceMetadata.Data | tostring | .[0:120])] | @tsv' "$working_report" "$history_report"
   ```
6. If neither scanner is installed, run the built-in fallback; history scanning is enabled by default:
   ```bash
   umask 077
   python3 scripts/scan.py --root /path/to/repository --output /tmp/secret-findings.md
   ```
   Run this command from the installed `secret-scan` skill directory and replace the generic target path. Output shows only a 4-character prefix and the length of each value; the exit code is 1 when anything is found.
7. For an explicitly approved working-tree-only check, add `--no-history`; record that history remains unscanned.
8. Redact values from the output and retain only file, line, detector, and confidence; report skipped files and treat any skipped data as an incomplete scan.
9. Triage each finding:
   - Confirm whether the value is live, test-only, revoked, or an example.
   - Check surrounding code and commit context.
   - Remove false positives from the report with a reason.
   - Reproduce or verify uncertain findings before escalating.
10. Explain severity and required action to the requester.
11. For confirmed exposures, use this order:
   - Revoke or rotate the credential immediately.
   - Remove or replace the secret in the current branch.
   - Verify the replacement.
   - Obtain explicit approval before rewriting history.
12. If approved for history cleanup, identify the credential commit range and create a backup:
   ```bash
   git clone --mirror /path/to/repository /tmp/repository-mirror.git
   ```
13. In the backup mirror, check that the rewrite tool is available:
   ```bash
   cd /tmp/repository-mirror.git
   command -v git-filter-repo || true
   ```
14. Stop if the rewrite tool is unavailable; otherwise remove a sensitive file from all history only when that is the approved action:
   ```bash
   cd /tmp/repository-mirror.git
   command -v git-filter-repo >/dev/null 2>&1 || { printf '%s\n' 'git-filter-repo is unavailable; stop the rewrite.'; exit 1; }
   git filter-repo --invert-paths --path "path/to/sensitive-file"
   ```
15. Replace secret text across history only with explicit approval, prior rotation, and an approved replacement map:
   ```bash
   cd /tmp/repository-mirror.git
   command -v git-filter-repo >/dev/null 2>&1 || { printf '%s\n' 'git-filter-repo is unavailable; stop the rewrite.'; exit 1; }
   git filter-repo --replace-text "path/to/approved-replacements.txt"
   ```
   Use `--invert-paths` only to remove a file, never to replace its contents.
16. Re-run the strongest available scanner after cleanup.
17. Do not claim a repository is clean unless current and historical checks both complete.

## Review Rules

- Do not accept `.env.example` placeholders or obvious test values without checking.
- Escalate private keys, live cloud credentials, bearer tokens, database passwords, and credential-bearing URLs.
- Low confidence is not the same as harmless; document why it is unresolved.
- Search untracked files because they may contain secrets outside Git.
- Use commit identifiers only when needed to trace a finding.

## Output Format

Report findings in a table:

| File or commit | Line | Detector | Finding | Confidence | Recommended action |

Add these sections:

- Summary with confirmed, likely, false positive, and unresolved counts.
- Findings with redacted values and no full credentials.
- Rotation status and owners needed.
- History rewrite status: not requested, approved, or completed.
- Verification commands and final result.
