---
name: folder-tidy
description: Safely organize a messy folder in clear steps. Inventory files and verify their actual types, write STRUCTURE.md, propose a sensible subfolder layout, and move possible deletions to TO-DELETE without deleting anything. Move files only after approval and record the results in MAPPING.md. Use when the user wants to organize, sort, rearrange, or rename files in a folder, asks what can be deleted or for a folder layout, or wants to tidy a Downloads folder—even without mentioning a skill.
---

# Folder tidy

The goal is to organize the folder without losing data. Work in reviewable steps and never delete anything. Be concise.

## 1. Inventory

```bash
find . -not -path '*/.git/*' | sort
file * | cut -c1-110
ls -la
```

- Verify each file's **actual type** with `file`; do not rely on its extension. For example, report a `.pdf` that is actually gzip data and suggest the correct extension (`.pdf.gz`).
- For HTML, inspect `<title>`; for PDFs, use `pdfinfo`; for text files, use `head`. Only then suggest a meaningful new filename.
- If filenames resemble system files (for example, files associated with `/etc`, icons, or package test files), describe this as an estimate (“based on the filenames”), not as a fact.

Group the inventory by type and write it to `STRUCTURE.md`.

## 2. Proposal (do not move anything yet)

Show a tree of the proposed layout:
- Use lowercase thematic subfolders with hyphens (`images/app-icons`, `documents/html`, `configuration-files`).
- When renaming, show the original name as `← old-name`.
- Include a `TO-DELETE/` folder and a short reason for each file proposed for it (duplicate, included with the system by default, unclear origin).

Only put items in `TO-DELETE/` if they are easy to restore or have no value. Keep configuration that the user may have edited as a backup. Mention alternatives, such as unpacking a PDF while keeping the original. Ask whether to proceed.

## 3. Execution (only after approval)

- Use `mv -n` so nothing is overwritten, and `set -e`. Never use `rm`; the user can delete items from `TO-DELETE/` themselves.
- Verify the result with `find . -type f | sort` and check that the file count matches.
- Update `STRUCTURE.md` to reflect the new tree.

## 4. Mapping table

Create `MAPPING.md` with the date in its heading and a sentence stating that nothing was deleted:

```markdown
| Original file | New location | What happened |
|---|---|---|
| `index.html` | `documents/html/document.html` | moved and renamed |
| `system-file` | `TO-DELETE/system-file` | marked for deletion |
| `test-file.pdf` | `TO-DELETE/test-file.pdf.gz` | marked for deletion and renamed (gzip, not a plain PDF) |
```

Sort rows alphabetically by original filename and include every file, including those left in place. In the reply, give a short count summary (moved / renamed / in `TO-DELETE/`).
