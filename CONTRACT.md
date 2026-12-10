# CONTRACT – claude-skills

Encyclopedia of Claude Agent Skills: our own skills (in `skills/`) plus a curated catalog of
external skills (in `catalog/external.yaml`), published as a static GitHub Pages site.

Public repo: `https://github.com/krivanikm/claude-skills`, site: `https://krivanikm.github.io/claude-skills/`.

## Global rules
- Everything committed to the repo is in **English** (skills, scripts, READMEs). The **website UI is bilingual EN/SK**
  (toggle), and every catalog entry carries `summary.en` + `summary.sk`.
- **Privacy:** no personal data anywhere – no real names besides the GitHub handle `krivanikm`, no emails, IPs,
  hostnames, home-directory usernames, school names, private project names. Use `~` and generic paths.
- No comments in code (scripts, JS, CSS, Python). Self-explanatory names instead.
- No build-time npm dependencies. Python 3.11+ with only `pyyaml`. Frontend: vanilla JS, one CSS file,
  `marked` + `DOMPurify` from cdnjs.cloudflare.com allowed.

## Layout
```
skills/<id>/SKILL.md          frontmatter: name (== <id>), description
skills/<id>/meta.yaml         catalog metadata (schema below)
skills/<id>/scripts/*         optional helper scripts
catalog/external.yaml         external skills + collections (core)
catalog/external/<group>.yaml more external skills, same schema, merged by build.py
catalog/categories.yaml       category list
scripts/build.py              -> site/data/skills.json + copies skills/ into site/skills/
scripts/lint.py               validates skills/ and catalog (exit 1 on error)
install.sh                    installer (see below)
site/index.html               single page app
site/assets/app.js
site/assets/style.css
site/data/skills.json         generated, gitignored
site/skills/                  generated, gitignored
.github/workflows/pages.yml   lint + build + deploy site/ to Pages
```

## meta.yaml (our skills)
```yaml
category: linux            # one of the category ids below
tags: [arch, pacman]
requires: [arch-linux]     # free-form, may be []
origin: original           # original | new
summary:
  en: One or two sentences.
  sk: Jedna alebo dve vety.
```

## Categories
Defined in `catalog/categories.yaml` (id, en, sk). The site must read them from skills.json, never hardcode them.

## catalog/external.yaml
```yaml
skills:
  - id: anthropics-pdf          # unique, kebab-case
    name: pdf
    author: Anthropic
    license: ...
    repo: https://github.com/anthropics/skills
    path: skills/pdf
    branch: main
    category: documents
    tags: []
    lang: en
    stars: 1234               # optional, repo stars when verified
    summary: {en: ..., sk: ...}
collections:
  - id: ...
    name: ...
    url: https://github.com/...
    summary: {en: ..., sk: ...}
```

## site/data/skills.json (output of build.py)
```json
{
  "generated": "2026-12-10T12:00:00Z",
  "repo": "https://github.com/krivanikm/claude-skills",
  "categories": [{"id": "linux", "en": "Linux & sysadmin", "sk": "Linux a správa systému"}],
  "skills": [
    {
      "id": "arch-update",
      "name": "arch-update",
      "source": "ours",
      "origin": "original",
      "category": "linux",
      "tags": ["arch"],
      "requires": ["arch-linux"],
      "summary": {"en": "...", "sk": "..."},
      "description": "frontmatter description verbatim",
      "author": "krivanikm",
      "license": "MIT",
      "url": "https://github.com/krivanikm/claude-skills/tree/main/skills/arch-update",
      "skill_md": "skills/arch-update/SKILL.md",
      "files": ["SKILL.md", "scripts/pre-update.sh"],
      "install": "curl -fsSL https://raw.githubusercontent.com/krivanikm/claude-skills/main/install.sh | bash -s arch-update"
    }
  ],
  "collections": [{"id": "...", "name": "...", "url": "...", "summary": {"en": "...", "sk": "..."}}]
}
```
- For `source: "external"`: `origin` is `"external"`, `url` = `<repo>/tree/<branch>/<path>`,
  `skill_md` = `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>/SKILL.md`,
  `description` = `summary.en`, `files` = `[]`, `requires` = `[]`, `stars` = number or null,
  `install` = `curl -fsSL https://raw.githubusercontent.com/krivanikm/claude-skills/main/install.sh | bash -s gh:<owner>/<repo>/<path>@<branch>`.
- `skill_md` for ours is relative to the site root (build.py copies `skills/` to `site/skills/`).
- Skills sorted: ours first (original, then new), then external; alphabetically within.

## install.sh
`install.sh <id>` installs `skills/<id>` from this repo; `install.sh gh:<owner>/<repo>/<path>[@branch]` installs any
GitHub skill folder. Target `${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/<basename>`. Downloads the branch tarball from
`https://codeload.github.com/<owner>/<repo>/tar.gz/<branch>`, extracts only the folder, refuses to overwrite an existing
folder unless `--force`, checks that `SKILL.md` exists, prints where it was installed. `--list` prints our skill ids.
Pure bash + curl + tar.

## Website behaviour (site/)
- Header: title "Claude Skills Encyclopedia", search box, EN/SK toggle (default English, `?lang=sk` forces Slovak,
  remembered in localStorage wrapped in try/catch).
- Filters: category chips, source (All / Ours / External), live text search over name, summary, tags, description.
- Grid of cards: name, source badge (Ours / New / External + author), category, summary in current language, tags.
- Detail view via hash route `#/skill/<id>`: summary, metadata, install command with copy button, link to GitHub,
  rendered SKILL.md (fetched from `skill_md`, frontmatter stripped, rendered with marked + DOMPurify).
- "Collections" section listing `collections` as link cards.
- Counts in hero ("N skills · M external").
- Light/dark via `prefers-color-scheme`, color tokens on `:root`. Responsive, works at 360 px width.
- All UI strings in one `I18N = {en: {...}, sk: {...}}` object in app.js.

## Languages
- `catalog/languages.yaml` lists site languages (code + native name). en and sk summaries live in the catalog/meta files;
  every other language lives in `catalog/i18n/<code>.yaml` = `{categories: {<id>: name}, summaries: {<skill-or-collection id>: text}}`.
  build.py merges them into `summary[<code>]` and `category[<code>]`, and outputs `languages`.
- `python3 scripts/i18n_source.py [code]` prints the English source (only items missing for that code).
- UI strings: `site/assets/i18n/<code>.json`, a flat object with exactly the keys of the English file. Missing keys,
  summaries and category names fall back to English.
