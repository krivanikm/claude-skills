---
name: worker-router
description: Route coding tasks between external CLI agents (OpenCode, Antigravity agy, and GitHub Copilot CLI) and Claude subagents using ai-run, ai-kredity, and ai-orch. Check worker availability, split work into independent tasks, choose workers and models, run tasks in parallel, and verify results. Use before non-trivial implementation and when the user asks about credits, worker status, what workers are doing, assigning work to a specific worker, splitting work between workers, who should handle a task, or the worker router.
---

# Requirements

This skill's core workflow depends on the `ai-run` and `ai-orch` helper tools, which are not included in this repository. `ai-kredity` is an optional companion for status and quota reporting. This skill is published as a reference pattern.

# Worker router

Goal: minimize Claude usage by assigning work to external workers where appropriate, then have the primary model verify quality. Be concise.

## Status and quotas

- `ai-kredity` reports Copilot credits, Antigravity's weekly quota, OpenCode availability, recent runs, and monthly totals. `--refresh` bypasses the cache; a numeric argument limits the number of runs shown; `--short` prints one line.
- Claude usage cannot be checked with these tools; tell the user to run `/usage`.
- Logs: `~/.cache/ai-workers/logs/`; run overview: `~/.cache/ai-workers/runs.tsv`.

If the user only asks for status, run `ai-kredity` and show its output without doing anything else.

## Task workflow

1. **Split** the task into independent parts with clear file ownership (one file per worker). If parts share an interface (CSS class names, APIs, types), include that interface in each task description.
2. **Assign** a worker and level to each part using the table below. Prefer external workers over Claude workers.
3. **Prepare Git**: external workers require a clean Git repository. If there is no Git repository, run `git init`, add a `.gitignore`, and make an initial local, reversible commit; mention this in one sentence.
4. **Start tasks in parallel** in one step using the Agent tool, with a separate prompt for each. Tell the user in one line who received each task.
5. **Verify** with `git diff --stat` and the relevant build or tests; for web work, capture a headless Chromium screenshot. Check `runs.tsv` or the `<<< ` output line to confirm an external worker actually ran. If it is missing, Haiku did the work alone; tell the user.
6. Do not retry a poor result blindly. Fix it with sonnet-worker or do it yourself. Commit without Claude attribution.
7. Finish with a short table: worker, model, task, result, and elapsed time or credits.

## Choosing task complexity

Consider the number of files, logic involved, clarity of the request, and whether session context is needed.
- **low**: describable in three sentences, little decision-making, and easy to check (a page section following a pattern, configuration, `.gitignore`, translation, rename, formatting, or simple boilerplate).
- **medium**: clear task, one to three files, ordinary logic (a page, CSS theme, CLI script, or module with tests).
- **high**: multiple files, algorithms, state or concurrency, API integration, or a larger refactor, with a clear task.
- **Opus alone**: unclear task, architecture decision, unknown bug cause, review, or security work.
- If unsure, choose the next higher level. If a result is inadequate, retry at a higher level or use sonnet-worker.
- Do not delegate mentoring or learning tasks where the user writes the code, or tasks requiring only one or two tool calls.

## ai-orch orchestrator (default for two or more tasks)

When work can be split into two or more parts, or one part has a clear verification step, use `ai-orch` instead of Agent tool wrappers. It saves Claude tokens and handles file boundaries, verification, and retries.

1. The repository must be clean and under Git control; otherwise initialize it or commit the current changes. If tasks share an interface, first record it in a repository file such as `CONTRACT.md` or `SPEC.md` and commit it.
2. Write a plan to `<repo>/.ai-orch/plan.toml` (the directory is ignored; set `repo = ".."`):
   ```toml
   repo = ".."
   rules = "language, libraries, style; no code comments"
   context = ["CONTRACT.md"]
   final_verify = "python -m pytest -q"
   [[task]]
   id = "combat"
   worker = "agy"
   level = "high"
   files = ["game/combat.py"]
   after = []
   prompt = """exact task"""
   verify = "command that must pass"
   tests = ["tests/test_combat.py"]
   review = "sonnet"
   ```
   - For non-trivial logic, write key contract/example tests first, commit them, list them under `tests`, and set `review = "sonnet"` (use `opus` for security or architecture). The worker must not edit those tests; changes are reverted.
   - Never symlink `node_modules` in `verify`; use `npm ci --prefer-offline`.
3. Run `ai-orch check <plan>` to validate the plan, inspect its waves and warnings, and use `--show-prompts` to review prompts.
4. **By default, make workers visible to the user:** run `ai-orch prepare <plan> --json` to get a `run_id` and task waves. For each task in a wave, start an Agent with the matching `subagent_type` (`opencode` → opencode-worker, `agy` → antigravity-worker, `copilot` → copilot-worker, `auto` → auto-worker), a description such as “<worker>: <task>”, and this prompt:
   `Orchestrator mode. Repository: <repo>, task id: <id>. Run: ai-orch task .ai-orch/plan.toml --run <run_id> --id <id>`
   Start the next wave when its dependencies finish (exit 3 means dependencies are not ready). Then run `ai-orch finish <plan> --run <run_id>` to produce the summary and run `final_verify`.
   For long unattended runs that do not need visible workers, run `ai-orch run <plan>` in the background.
5. After completion, run `ai-orch status <repo>`, inspect merged changes with `git log` or `git diff`, and capture a screenshot for web or game work. Failed tasks have worktrees in `.ai-orch/wt/...`; inspect the diff, adjust the plan or prompt, and retry with `ai-orch task` using the same `run_id`, or hand off to sonnet-worker. Finish with `ai-orch clean <repo>`.

`ai-orch` gives each task its own Git worktree, discards changes outside the task's `files`, runs `verify`, and retries failures with feedback. It may raise the level on later attempts or choose a fallback worker when quotas are low; it skips a worker whose quota is low. Successful changes are merged with `--no-ff` into the current branch; dependent tasks are skipped after a failure, and `final_verify` runs at the end. Logs are in `.ai-orch/runs/<id>/state.json` and `report.json`. Commits are local to the repository; nothing is pushed.

For one small task without a verification step, run `ai-run <worker> --level L "..."` directly in Bash.

## Worker selection

| Task | Worker | Level |
|---|---|---|
| File or text search, log summaries, translations, simple shell tasks | haiku-worker | — |
| Boilerplate, mechanical changes, renames, formatting, simple files | opencode-worker (free) | low |
| Regular implementation from a clear task (page, module, script) | antigravity-worker or opencode-worker | medium |
| Hard implementation or larger refactor | antigravity-worker | high |
| Worker choice is flexible, or quotas are running low | auto-worker | based on complexity |
| A second parallel mechanical task | copilot-worker | low/medium |
| Work needs session context, tests, or debugging with a known cause | sonnet-worker | — |
| Architecture, task breakdown, difficult debugging, review, unclear tasks | Opus alone | — |
| One or two tool calls | Primary model, no delegation | — |

## Automatic model selection (`ai-run`)

- `ai-run <worker> --level low|medium|high|xhigh "task"` selects a model automatically.
- `ai-run auto --level L "task"` selects a worker based on level and quota, then falls back to another worker when needed:
  - low: opencode → copilot → agy
  - medium: agy → opencode → copilot
  - high/xhigh: agy → copilot → opencode
  - Skip workers with low quotas. Exit code 3 means no worker has quota; use sonnet-worker.
- Only pass `--model` if the user specifies a model.

## Task brief for an external worker

External workers start without context. Include:
- the absolute repository path and exactly which files may and may not be changed,
- requirements and constraints (language, libraries, style, including no code comments),
- interfaces shared with other workers,
- a build or test command and a concise description of the expected result.

## Running tasks

- Use `ai-orch` for two or more tasks (as above). For one task, use the Agent tool with `auto-worker`, `opencode-worker`, `antigravity-worker`, `copilot-worker`, `sonnet-worker`, or `haiku-worker`; the conversation shows which worker runs.
- To run directly without a subagent when you have the context and can wait for the result, use Bash with `ai-run ...` in the target directory. For long runs, use background execution. Output ends with a line like `<<< worker model | time | exit | credits | log`.
- Respect the user's choice of worker (for example, “give this to Copilot”).
