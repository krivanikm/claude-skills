---
name: arch-update
description: Safe Arch Linux updates. Before updating, checks the news on archlinux.org (manual interventions), the list of pending updates including kernel, NVIDIA, mesa and systemd, AUR packages via yay, and free disk space. Then prepares the commands, resolves .pacnew files afterwards and says whether a reboot is needed. Use whenever the user says "update my system", "update", "pacman -Syu", "yay", "are there any updates", "is it safe to update", "something broke after the update" or "do I need to reboot".
---

# Arch update

An Arch update rarely breaks. When it does, the reason is usually a news item on archlinux.org that nobody read. This skill reads it for the user. Be concise.

## 1. Pre-update check

Run `scripts/pre-update.sh` (read-only). Then:
- **News** newer than the last update (the date is in the output): open them with WebFetch and check whether they concern installed packages (`pacman -Q <package>`). If so, explain exactly what manual intervention is needed and when (before or after the update).
- **Important packages:** for the kernel and NVIDIA, remind the user that a reboot will be needed. For `nvidia` / `nvidia-dkms`, check that the driver version matches `nvidia-utils`.
- **AUR:** warn about packages that are rarely updated or have a new PKGBUILD from a different maintainer. A news item about malicious AUR packages is a reason to review the diff (yay shows it).
- If less than 5 GB of disk space is free, recommend the `system-cleanup` skill first.

Summarize the result in 3 to 6 lines: number of packages, whether manual intervention is needed, whether a reboot will be needed, and a recommendation (update now or wait).

## 2. Update

You cannot type the sudo password and the update is interactive, so give the user a command to run in this window:

```
! yay -Syu
```

(or `! sudo pacman -Syu` if they do not want to update AUR). Never suggest `-Sy <package>` without `u`, because it causes a partial upgrade and broken libraries.

## 3. After the update

- `tail -60 /var/log/pacman.log`: look for `warning`, `error` and new `.pacnew` files.
- `.pacnew`: for each one show `diff <file> <file>.pacnew` and suggest a merge. For `mirrorlist.pacnew` suggest `! sudo reflector --country <your-country> --protocol https --sort rate --latest 10 --save /etc/pacman.d/mirrorlist`. For interactive merging use `! sudo DIFFPROG='nvim -d' pacdiff`.
- **Reboot:** compare `uname -r` with the version of the `linux` package (package `7.2.14.arch1-1` corresponds to kernel `7.2.14-arch1-1`). If they differ, or systemd, glibc or NVIDIA were updated, recommend a reboot.
- `systemctl --failed`: services that failed after the update.

## When something broke

Find out from `pacman.log` what changed and suggest a downgrade from the kept cache first: `! sudo pacman -U /var/cache/pacman/pkg/<package>-<old-version>*.pkg.tar.zst`. If graphics do not work, explain how to reach a TTY (Ctrl+Alt+F3). For further root-cause hunting, the `linux-diagnose` skill helps.
