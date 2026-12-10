# Contributing

## Add one of our skills

1. Create the folder `skills/<id>/` where `<id>` is kebab-case.
2. Add `skills/<id>/SKILL.md` with frontmatter containing `name` (equal to `<id>`) and `description`.
3. Add `skills/<id>/meta.yaml`:

```yaml
category: linux
tags: [arch, pacman]
requires: []
origin: new
summary:
  en: One or two sentences.
  sk: Jedna alebo dve vety.
```

4. Put helper scripts in `skills/<id>/scripts/`.
5. Run `python3 scripts/lint.py` and fix every error, then `python3 scripts/build.py` to preview.

## Add an external skill

Add an entry to `catalog/external.yaml` under `skills` with a unique kebab-case `id`, `name`, `author`, `license`, `repo`, `path`, `branch`, `category`, `tags`, `lang` and `summary` with both `en` and `sk`. Collections go under `collections`. Link to the original, never copy its files.

## Rules

- Everything committed is in English, except the `sk` summaries.
- No personal data: no real names besides the GitHub handle `krivanikm`, no emails, IP addresses, hostnames, home-directory usernames, school names or private project names. Use `~` and generic paths.
- No comments in code. Use self-explanatory names.
- Python 3.11+ with only `pyyaml`; frontend in vanilla JS with no build-time npm dependencies.

## Pull request checklist

- [ ] `python3 scripts/lint.py` passes
- [ ] `python3 scripts/build.py` runs and the site renders locally
- [ ] Both `en` and `sk` summaries are present
- [ ] No personal data in any file
- [ ] No code comments
- [ ] External entries credit the original author and license
