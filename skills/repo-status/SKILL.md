---
name: repo-status
description: Get a morning overview of Git repositories (defaults to ~/Projects and ~/GitHub, with optional additional folders). See uncommitted changes, unpushed commits, remote lag, repositories without a remote, and old branches; commit and push selected work with sensible messages. Use when the user asks for a repository status, what is uncommitted, to push everything, whether anything was left unpushed, to commit changes, what they worked on recently, or for an overview of their repositories.
---

# Repository status

Goal: keep work from being stranded on one computer and make unfinished work easy to find. Be concise.

## 1. Overview

Run `scripts/status.sh`. If the user mentions other folders, pass them as arguments. To get current counts in the BEHIND column, first run `git fetch --all -q` in repositories with a remote, in parallel if useful (for example, with `xargs -P8`). Fetch only updates remote information.

Summarize the results instead of showing the full table. Show only repositories that need attention, in this order:
1. **Unpushed commits** that exist only on this computer.
2. **Uncommitted changes** (one line per repository: changed files, using `git status -s | head`).
3. **Behind remote**: changes to pull before work begins.
4. **No remote**: if it is the user's own project, suggest `gh repo create --private --source . --push`.

Summarize clean repositories with one count (for example, “8 more are up to date”).

## 2. Commit and push (only when asked)

For each repository the user selects:
- Run `git diff --stat` and `git diff` (for large diffs, inspect only the changed sections) to understand what changed.
- Never commit secrets: `.env`, `*.key`, `*-keys.sh`, tokens, or passwords in code. If any are found, stop and suggest `.gitignore`. Do not commit `node_modules`, `venv`, or build output.
- Match the commit-message language used in the repository's recent commits (`git log --oneline -5`). Keep the message short and describe *what* changed, not “update”.
- Before pushing, check whether the branch is behind. If so, run `git pull --rebase`; stop and show any conflicts.
- Never use `push --force`, `reset --hard`, or `clean -fd` without an explicit request.

## 3. “What did I work on recently?”

Across repositories, run `git log --since='7 days ago' --author="$(git config user.email)" --format='%cs %s'` and group results by repository. This can support a weekly report.
