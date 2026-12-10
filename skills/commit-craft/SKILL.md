---
name: commit-craft
description: Turns a messy working tree into clean, atomic commits. Inspects git status and diff, groups changes by intent, proposes a commit plan, matches the repository's existing message style (including Conventional Commits) and never commits secrets or build output. Use when the user says "commit this", "commit my changes", "split this into commits", "write a commit message", "clean up my commits" or "what should I commit".
---

# Commit craft

Produce small, reviewable commits where each commit does one thing and the message explains why.

## Safety rules
- Never run `git push`, `git commit --amend`, `git rebase`, `git reset --hard` or `git clean` unless the user explicitly asks.
- Never commit without showing the commit plan first and getting approval.
- Never stage with `git add -A` or `git add .` blindly; stage named files or hunks.
- Do not add co-author or attribution trailers unless the user asks.

## Procedure

### 1. Inspect the tree
```bash
git status --short --branch
git diff --stat
git diff --cached --stat
git ls-files --others --exclude-standard
```
If nothing changed, say so and stop. If files are already staged, ask whether to keep them as the first commit.

### 2. Detect the message style
```bash
git log -n 30 --pretty=format:'%s'
```
- If most subjects match `type(scope): subject` with types such as feat, fix, docs, refactor, test, chore, use Conventional Commits.
- Otherwise copy the observed style: casing, tense, length, prefixes, ticket references.
- Keep subjects at 72 characters or fewer, imperative mood, no trailing period.

### 3. Screen for things that must not be committed
Check changed and untracked paths for:
- secrets: `.env*`, `*.pem`, `*.key`, `id_rsa*`, `credentials*`, files containing `API_KEY`, `SECRET`, `TOKEN`, `PASSWORD`
- build output and dependencies: `node_modules/`, `dist/`, `build/`, `target/`, `__pycache__/`, `*.pyc`, `.venv/`
- large binaries and editor or OS files: `*.log`, `.DS_Store`, `*.swp`

```bash
git diff | grep -nEi '(api[_-]?key|secret|token|passwd|password)\s*[=:]' | head
```
Report hits to the user, leave those files unstaged, and suggest a `.gitignore` entry instead.

### 4. Group changes by intent
Read the diff per file (`git diff -- <path>`). Group hunks into commits by purpose:
- one feature or fix per commit
- refactors and renames separate from behaviour changes
- formatting-only changes separate
- tests with the change they cover, docs with the code they describe
- dependency or lockfile updates separate

### 5. Present the commit plan
Show a numbered list and wait for approval:
```
1. fix(parser): handle empty input
   files: src/parser.py, tests/test_parser.py
2. docs: update install section
   files: README.md
```
Mark any file or hunk that will be left out and why.

### 6. Stage and commit with precision
For each approved commit:
```bash
git reset -q
git add path/one path/two
git add -p path/mixed
git diff --cached --stat
git commit -m "type(scope): subject" -m "Body explaining why, wrapped at 72 columns."
```
`git add -p` answers: `y` stage, `n` skip, `s` split hunk, `e` edit hunk. When running non-interactively, use `git apply --cached <patch>` with a patch containing only the chosen hunks.
Verify with `git show --stat HEAD` after each commit.

### 7. Finish
```bash
git status --short
git log --oneline -n 10
```
Remind the user that nothing was pushed and offer the push command for them to run.

## Output format
1. Detected style (one line).
2. Warnings about skipped files.
3. Commit plan table: number, message, files.
4. After approval: resulting `git log --oneline` lines and remaining uncommitted files.
