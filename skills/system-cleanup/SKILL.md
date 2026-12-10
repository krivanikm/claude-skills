---
name: system-cleanup
description: Full computer cleanup (Linux, especially Arch). Finds what takes up disk space and proposes, by risk, what to clean - package caches (pacman/paccache, yay/paru, apt, dnf), orphaned packages, the system journal, coredumps, ~/.cache, the trash, npm/pip/uv/cargo caches, node_modules and venvs in old projects, Docker, large and old files, Downloads, unresolved .pacnew files and failed services. Deletes nothing without consent, only moves user files to ~/TO-DELETE and shows how much space was freed at the end. Use whenever the user says "clean up my computer", "I am running out of space", "disk is full", "what is taking up space", "clean the system", "system maintenance", "delete caches", "orphaned packages", "speed up / lighten my computer", even if they do not name a specific folder.
---

# System cleanup

Goal: free as much space as possible with the least risk and put the system in order. The user must always know what will happen and must not lose anything they cannot get back. Be concise and show results in tables.

## 1. Analysis (read-only)

Run `scripts/analyze.sh` (relative to this skill). The `--deep` flag adds development leftovers in projects and duplicates, but takes longer. Use it when the user wants a thorough cleanup or the normal analysis finds little. The script changes nothing.

If something looks suspiciously large, investigate it further (`du -xh --max-depth=1 <path> | sort -rh | head`). Find out what it is and do not guess from the name.

## 2. Proposal split by risk

Show one table: **What · Size · Proposal · Risk · Needs sudo**. Risk has three levels:

**🟢 Safe:** can be downloaded or created again and nothing is lost.
- pacman cache: `paccache -rk2` (keeps 2 versions so you can roll back) and `paccache -ruk0` (uninstalled packages). Never use `pacman -Scc`, because it also removes the ability to downgrade.
- AUR cache: `yay -Sc` / `paru -Sc` or clearing `~/.cache/yay` and `~/.cache/paru`.
- journal: `journalctl --vacuum-time=4weeks` (or `--vacuum-size=200M`), coredumps in `/var/lib/systemd/coredump`.
- tool caches: `npm cache clean --force`, `pip cache purge`, `uv cache clean`, `go clean -modcache`, `~/.cache/thumbnails`.
- Docker: `docker image prune` (unused images only; `-a` only after confirmation, because they will be downloaded again).

**🟡 Check:** usually fine, but show the list and let the user choose.
- orphaned packages (`pacman -Qdtq`): list them and for well-known tools (go, rustup, cmake, qemu...) warn that the user may have installed them on purpose but they were recorded as a dependency. Removal: `sudo pacman -Rns <selected>`. If a package should stay, `sudo pacman -D --asexplicit <package>`.
- `node_modules`, `venv` and Rust `target` in projects that have not changed for a long time (more than 30 days). They can be restored with `npm install` / `pip install` / `cargo build`. Leave active projects alone.
- browser caches (`~/.cache/mozilla`, `~/.cache/chromium`) and Spotify: safe, but the browser must be closed and pages will load more slowly.
- trash: emptying is irreversible, so show what is in it.

**🔴 Careful:** personal or unique data that you never delete directly.
- large files, old files in Downloads, duplicates and backups (`*.img`, `*.iso`, `*.zst`...): move them to `~/TO-DELETE/` (see step 3) and leave the decision to the user.
- application data in `~/.config` and `~/.local/share` (VM images, indexes such as baloo, profiles): explain what it is and suggest a solution through the application itself, for example its settings, `balooctl` or uninstalling. Do not delete the files by hand.

**Never touch:** `~/.ssh`, `~/.gnupg`, `~/.password-store`, keyrings, browser profiles (except caches), git repositories with uncommitted changes, `/boot`, `/etc` (except reporting `.pacnew`) or other users' files.

Give an estimate of how much space each group frees and how much in total. Then ask which groups or items to carry out (for example "all 🟢 + orphans except go and rustup").

## 3. Execution (approved items only)

- **Before starting** note the free space (`df -h / /home`).
- **Commands without sudo:** run them yourself, one by one, checking each result.
- **Commands with sudo:** you cannot type the password, so do not call them blindly. Give the user one prepared block to run in this window with the `!` prefix (for example `! sudo paccache -rk2 && sudo paccache -ruk0`), or run it yourself if sudo needs no password (`sudo -n true`).
- **User files** (🔴): move with `mv -n` to `~/TO-DELETE/<original-relative-path>` so it is clear where they came from. The user deletes them themselves. Never use `rm -rf` on files. The only exceptions are regenerable caches and development folders (`node_modules`, `venv`, `target`) from the approved list.
- If something fails, stop and say so. Do not continue with further steps blindly.

## 4. Maintenance (report, do not fix yourself)

- `.pacnew` / `.pacsave`: explain that they need to be compared and merged (`pacdiff` from pacman-contrib). For `mirrorlist.pacnew` suggest `reflector`.
- Failed services: show `systemctl status <service>` and suggest the next step.
- If the disk is more than 90 % full, point it out right at the start.

## 5. Final report

Write `~/system-cleanup-<YYYY-MM-DD>.md`:
- free space before and after,
- a table **Action · Freed · Reversible?** (for example "paccache -rk2 · 2.6 GB · yes, packages can be downloaded again"),
- what is in `~/TO-DELETE/` and where it came from,
- what is left for the user to decide (🔴 items, `.pacnew`).

In the reply give only a short summary: how much space was freed, what is waiting in `~/TO-DELETE/` and what still needs to be done by hand.
