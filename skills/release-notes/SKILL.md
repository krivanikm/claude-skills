---
name: release-notes
description: Generates a changelog entry and the next semantic version from the commits since the last git tag, grouped into breaking changes, features and fixes, and updates CHANGELOG.md in Keep a Changelog format. Proposes the git tag command but never pushes. Use when the user says "prepare a release", "write release notes", "update the changelog", "what's the next version", "bump the version" or "what changed since the last release".
---

# Release notes

Build a changelog entry from git history, choose the next semver bump, and prepare the tag command for the user to run.

## Safety rules
- Never run `git push`, `git push --tags` or `git tag` yourself; only print the commands.
- Edit only `CHANGELOG.md` (and a version file if the user asks). Show the diff before finishing.
- Do not rewrite or reorder existing changelog entries.
- If the working tree is dirty, warn the user before proceeding.

## Procedure

### 1. Collect commits
Run the helper script (read-only):
```bash
bash scripts/commits_since_tag.sh
```
It prints the last tag, the commit count and one line per commit as `hash|author|subject`. Pass a revision range as the first argument to override the default, for example `bash scripts/commits_since_tag.sh v1.2.0..HEAD`.
If no tag exists, the whole history is used and the base version is `0.0.0`.

### 2. Classify
Map each subject to a group:
- Breaking: `!` after the type, a `BREAKING CHANGE` footer, or words such as "remove", "drop support", "rename API"
- Added: `feat`
- Fixed: `fix`
- Changed: `refactor`, `perf`, behaviour tweaks
- Deprecated, Removed, Security: matching keywords
- Skip noise: `chore`, `ci`, `style`, merge commits, version bumps. Mention skipped counts in the summary only.
For non Conventional Commit histories, read `git show --stat <hash>` for unclear commits and classify by effect.

### 3. Choose the next version
Using semver and the last tag `X.Y.Z`:
- any breaking change: major bump (for `0.y.z`, bump minor and say so)
- else any Added: minor bump
- else any Fixed or Changed: patch bump
- nothing user-visible: tell the user a release is not warranted
Show the reasoning and let the user override.

### 4. Write the entry
Keep a Changelog format. Use today's date:
```markdown
## [1.3.0] - 2026-01-31

### Added
- Short, user-facing description (abbreviated hash)

### Changed
### Fixed
### Removed
### Security
```
Rules: one line per change, written for users, no empty sections, breaking changes first with a `**Breaking:**` prefix. Contributor list is optional; add a `Contributors:` line only if asked, built from `git shortlog -sn <range>`.

### 5. Update CHANGELOG.md
- If the file is missing, create it with the standard header and an `## [Unreleased]` section.
- Insert the new entry directly below `[Unreleased]` and clear items that moved.
- Update compare links at the bottom when present:
```markdown
[1.3.0]: https://example.com/repo/compare/v1.2.0...v1.3.0
[Unreleased]: https://example.com/repo/compare/v1.3.0...HEAD
```
Derive the base URL from `git remote get-url origin`.

### 6. Propose the tag
Print, do not execute:
```bash
git add CHANGELOG.md
git commit -m "chore(release): v1.3.0"
git tag -a v1.3.0 -m "v1.3.0"
git push origin main v1.3.0
```
State clearly that the user must run these.

## Output format
1. Last tag, commit count, chosen bump and why.
2. The generated changelog entry.
3. `git diff CHANGELOG.md` summary.
4. The proposed tag commands, marked as not executed.
