---
name: dependency-audit
description: Detects the package ecosystems in a project (npm, pnpm, yarn, pip, uv, poetry, cargo, go), runs the native outdated and vulnerability tools when installed, summarises findings in a risk-ranked table and proposes minimal safe upgrades. Never upgrades major versions without approval. Use when the user says "audit my dependencies", "check for vulnerabilities", "are my packages outdated", "run npm audit", "update dependencies safely" or "check CVEs".
---

# Dependency audit

Find outdated and vulnerable dependencies, rank them by risk, and propose the smallest safe changes.

## Safety rules
- The scan is read-only. Do not modify manifests, lockfiles or installed packages until the user approves a specific upgrade list.
- Never upgrade a major version, run `npm audit fix --force`, or run `cargo update` blindly without approval.
- Do not install global tools without asking; report missing tools and how to install them.
- Do not paste or upload private lockfile contents to external services.
- Never push or commit unless asked; suggest one commit per upgrade group.

## Procedure

### 1. Detect ecosystems
```bash
ls package.json package-lock.json pnpm-lock.yaml yarn.lock \
   pyproject.toml requirements*.txt poetry.lock uv.lock Pipfile \
   Cargo.toml Cargo.lock go.mod go.sum 2>/dev/null
find . -maxdepth 3 \( -name package.json -o -name pyproject.toml -o -name Cargo.toml -o -name go.mod \) \
  -not -path '*/node_modules/*' -not -path '*/.venv/*' -not -path '*/target/*'
```
Treat each directory with a manifest as a separate project.

### 2. Check which tools exist
```bash
for t in npm pnpm yarn pip pip-audit uv poetry cargo cargo-audit cargo-outdated go govulncheck; do
  command -v "$t" >/dev/null && echo "have $t" || echo "missing $t"
done
```

### 3. Run the read-only checks
Run only what applies and is installed. Capture exit codes; a non-zero code often just means findings exist.

| Ecosystem | Outdated | Vulnerabilities |
|---|---|---|
| npm | `npm outdated --json` | `npm audit --json` |
| pnpm | `pnpm outdated --format json` | `pnpm audit --json` |
| yarn | `yarn outdated` | `yarn npm audit --json` or `yarn audit --json` |
| pip | `pip list --outdated --format=json` | `pip-audit -r requirements.txt` or `pip-audit` |
| uv | `uv pip list --outdated` | `pip-audit` |
| poetry | `poetry show --outdated` | `pip-audit` on exported requirements |
| cargo | `cargo outdated` | `cargo audit` |
| go | `go list -u -m all` | `govulncheck ./...` |

If an audit tool is missing, say so and give the install hint, for example `pipx install pip-audit` or `cargo install cargo-audit`.

### 4. Rank by risk
- Critical: known exploited or critical CVSS 9.0+ in a runtime dependency
- High: CVSS 7.0-8.9, or reachable vulnerable function
- Medium: CVSS 4.0-6.9, or high CVE in a dev-only dependency
- Low: outdated with no known advisory, or patch-level drift
Mark whether the package is direct or transitive, runtime or dev, and whether a fixed version exists.

### 5. Propose minimal safe upgrades
- Prefer the smallest version that fixes the advisory, within the same major.
- Patch and minor fixes: list the exact command, for example `npm install pkg@1.2.5` or `cargo update -p pkg --precise 1.2.5`.
- Major upgrades: list separately as "needs approval", with the changelog link and breaking-change risk.
- Transitive issues: suggest updating the parent, or an overrides/resolutions entry only as a last resort.
- After approved changes, run the project's tests and re-run the audit.

## Output format
1. Detected ecosystems and tools used or missing.
2. Risk-ranked table:

| Risk | Package | Current | Fixed/Latest | Type | Advisory | Action |
|---|---|---|---|---|---|---|

3. Proposed upgrade commands in groups (safe now, needs approval).
4. Remaining risks and checks that could not run.
