---
name: skill-auditor
description: Audit an Agent Skill folder for quality, correctness, and maintainability. Use when reviewing a SKILL.md, validating frontmatter and folder naming, checking progressive disclosure, assessing trigger phrases, finding unsafe instructions, or preparing a skill for publication.
---

# Skill Auditor

## Safety

- Review the skill in read-only mode before suggesting edits.
- Do not expose or modify personal data found in the target.
- Do not execute target scripts unless their behavior is understood and authorized.
- Separate mechanical findings from subjective quality judgments.
- Require explicit approval before applying suggested replacements.

## Procedure

1. Identify the target skill folder and confirm `SKILL.md` and `meta.yaml`.
2. Run the mechanical auditor:
   ```bash
   python3 scripts/audit_skill.py --skill path/to/skill-folder
   ```
   Run this command from the installed `skill-auditor` skill directory.
3. Run the audit with JSON when a structured result is needed:
   ```bash
   python3 scripts/audit_skill.py --skill path/to/skill-folder --json /tmp/skill-audit.json
   ```
4. Check frontmatter syntax:
   - Starts with `---`.
   - Contains `name` and `description`.
   - Ends the frontmatter block with `---`.
   - `name` equals the folder name.
5. Check the description:
   - States what the skill does.
   - States when to use it.
   - Includes concrete trigger phrases.
   - Stays within the project description limits.
6. Check the body structure:
   - Uses imperative, ordered procedure language.
   - Keeps the body concise, ideally 60-150 lines.
   - Places detailed references in separate files.
   - Avoids duplicating frontmatter information.
7. Check commands:
   - Commands are concrete and copyable.
   - Paths are relative to the skill or repository root.
   - Destructive commands are guarded by approval.
   - External tools state an installed or fallback path.
8. Check safety:
   - Privacy and secret-handling rules are explicit.
   - Destructive operations require authorization.
   - Output contains redaction or confirmation requirements.
9. Check scripts:
   - All Python and shell scripts are executable.
   - Script references use skill-relative paths.
   - Scripts use allowed runtimes and libraries.
   - Scripts contain no comments unless the project contract allows them.
10. Check metadata:
    - `category` is one of the contract categories.
    - `tags` and `requires` are arrays.
    - `origin` is `original` or `new`.
    - English and Slovak summaries are present.
11. Check for personal data:
    - No absolute home paths.
    - No names, emails, IP addresses, hostnames, or private project identifiers.
    - No private examples or institutional references.
12. Score each category and produce a total.
13. Pair every finding with a concrete diff suggestion.
14. Mark blocking issues separately from improvements.
15. Re-run the auditor after changes.

## Scoring

Use these categories:

- Frontmatter: 20 points.
- Trigger quality: 15 points.
- Procedure quality: 20 points.
- Safety: 15 points.
- Commands and scripts: 15 points.
- Progressive disclosure: 10 points.
- Metadata and privacy: 5 points.

Deduct only for observable defects and explain each deduction.

## Output Format

| Check | Score | Status | Evidence | Concrete diff suggestion |

Add:

- Total score and maximum score.
- Blocking issues.
- Ordered improvement suggestions.
- Lines or filenames that must change.
- Re-audit result after edits.
