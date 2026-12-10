---
name: daily-plan
description: Manage a daily plan and tasks in plain Markdown files (~/Notes/daily/YYYY-MM-DD.md and ~/Notes/tasks.md, configurable with NOTES_DIR). Build a morning plan with unfinished tasks and deadlines, track tasks during the day, and write a short evening summary or weekly review. Use when the user asks what they have today, for a daily plan or morning overview, to add or be reminded about a task, mentions a deadline, says something is done, asks what is coming up, requests a daily or weekly summary, or simply shares a task or deadline.
---

# Daily plan

A simple plain-Markdown system that is readable without an assistant, including in an editor or synced on a phone. Be concise. Calculate dates with `date`; do not guess.

## Files

- `${NOTES_DIR:-~/Notes}/tasks.md`: all open tasks. Each task is a line:
  `- [ ] Task text 📅 2026-11-20 #school #project`
  (`📅` marks an optional deadline; completed tasks use `- [x] … ✅ 2026-11-14`). If the file does not exist, create it with `## Deadlines`, `## No deadline`, and `## Done`.
- `${NOTES_DIR:-~/Notes}/daily/YYYY-MM-DD.md`: the plan and record for that day.

Edit tasks in place (check them off or add a line). Never blindly overwrite the whole file, since the user may also edit it manually.

## Morning: “What do I have today?”

Create or open today's daily file:

```markdown
# Friday, November 13, 2026

## Today
- [ ] … (tasks due today or tomorrow, and overdue tasks, with the most important first)

## Coming up
- 2026-11-18 Math test #school

## Notes
```

Mark overdue tasks with ⚠️. If available, include unpushed work (from the `repo-status` skill, count only) and important system tasks. Keep it to one screen. Reply with a brief summary, not the entire file.

## During the day

- For “add…” or “I need this by Friday…”, convert relative deadlines to dates (for example, `date -d 'next friday' +%F`), choose a tag (`#school`, `#project`, or `#personal`), and add the task under the right heading in `tasks.md`. Confirm in one line.
- For “I finished…”, find the closest matching task and check it off with the completion date. If there are multiple likely matches, ask which one.
- Record ideas and notes under `## Notes` in today's file.
- For a reminder at a specific time, use `systemd-run --user --on-calendar='2026-11-13 18:00' notify-send 'Reminder' '<text>'`. Confirm the time and explain that it can be cancelled with `systemctl --user list-timers`.

## Evening and weekly review

For “summarize the day”, note what was completed, what moves to tomorrow (without blame), and the single most important thing for tomorrow. Add the summary to the daily file. For a weekly review, summarize tasks completed in the last seven days by tag and list deadlines for the coming week.
