---
name: readme-refresh
description: Audits a repository README against the actual code, checking install steps, commands, environment variables and scripts from package.json, pyproject.toml or Makefile, tests quickstart commands where safe, and rewrites stale sections while keeping the author's voice. Use when the user says "update the README", "is my README up to date", "fix the docs", "check the install instructions" or "refresh the readme".
---

# README refresh

Make the README match what the code really does, changing as little of the author's prose as possible.

## Safety rules
- Never run commands that deploy, publish, delete data, push, or need credentials. Run quickstart commands only when they are read-only or local and reversible, and only in a temporary copy or clean directory when they install things.
- Do not run `sudo`, `curl | sh` or anything that modifies the system outside the repo.
- Preserve tone, language, headings order and badges. Edit stale parts only; do not restyle the whole file.
- Show a diff and wait for approval before writing when changes exceed a few lines.

## Procedure

### 1. Read the README and inventory it
```bash
ls
wc -l README*
grep -nE '^#{1,3} ' README.md
grep -nE '^\s*(\$ )?(npm|pnpm|yarn|pip|uv|poetry|cargo|go|make|docker|bash|python3?) ' README.md
```
Note the language, tone (formal, casual, emoji use), heading structure and every command, path, env var and version it mentions.

### 2. Collect ground truth from the code
Look only at files that exist:
```bash
cat package.json | grep -A20 '"scripts"'
grep -nE '^\[(project|tool\.poetry)' -A15 pyproject.toml
grep -nE '^[a-zA-Z0-9_-]+:' Makefile
ls Cargo.toml go.mod Dockerfile docker-compose.yml .env.example 2>/dev/null
grep -rhoE '(process\.env\.|os\.environ(\.get)?\(?\[?["'"'"']?|getenv\(["'"'"'])[A-Z][A-Z0-9_]+' --include='*.{js,ts,py,go,rs}' . | sort -u
```
Also check required runtime versions (`engines`, `requires-python`, `rust-version`, `go` directive), CLI entry points, and `.env.example`.

### 3. Compare and list drift
Build a table of findings:
- commands that no longer exist or were renamed
- missing prerequisites or wrong versions
- undocumented env vars, flags or scripts
- dead links, moved files, removed features still described
- sections that describe features absent from the code

Verify links to local files with `test -e`.

### 4. Test the quickstart safely
For each install and run command in the README:
- classify as safe (version checks, `--help`, tests, build, lint, local install into a venv or `node_modules`) or unsafe (anything else)
- run safe ones in order, capture exit codes and the first lines of errors
- skip unsafe ones and mark them "not tested"
Report which commands passed, failed or were skipped.

### 5. Rewrite stale sections
- Fix only what the evidence shows is wrong or missing.
- Add a short table of environment variables when the code reads undocumented ones.
- Keep existing wording where still correct. Match the author's voice, person and punctuation.
- Do not invent features, badges or claims; leave a clear TODO question to the user instead.

### 6. Show the result
```bash
git diff -- README.md
```
Ask for approval before any commit. Do not commit unless asked.

## Output format
1. Drift table: section, problem, evidence (file:line), fix.
2. Quickstart test results: command, status.
3. Summary of edits made and open questions for the author.
