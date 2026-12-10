#!/usr/bin/env bash
set -u
DEEP=0; [[ "${1:-}" == "--deep" ]] && DEEP=1
H="$HOME"
section() { printf '\n### %s\n' "$1"; }
size_of() { [[ -e "$1" ]] && du -sh "$1" 2>/dev/null | cut -f1 || echo "-"; }
have() { command -v "$1" >/dev/null 2>&1; }

echo "# Computer analysis ($(date '+%F %H:%M'), $(uname -n), $(uname -r))"

section "Disks"
df -h -x tmpfs -x devtmpfs -x squashfs -x overlay -x efivarfs 2>/dev/null

section "Largest folders in \$HOME (including hidden)"
du -xh --max-depth=1 "$H" 2>/dev/null | sort -rh | head -15

section "Caches and trash"
printf '%-45s %s\n' "~/.cache" "$(size_of "$H/.cache")"
du -xh --max-depth=1 "$H/.cache" 2>/dev/null | sort -rh | sed -n '2,9p' | sed 's/^/    /'
printf '%-45s %s\n' "Trash (~/.local/share/Trash)" "$(size_of "$H/.local/share/Trash")"
printf '%-45s %s\n' "Thumbnails (~/.cache/thumbnails)" "$(size_of "$H/.cache/thumbnails")"
for d in "$H/.npm/_cacache" "$H/.cargo/registry" "$H/.gradle/caches" "$H/.m2/repository" "$H/go/pkg/mod" "$H/.local/share/pnpm/store"; do
  [[ -d "$d" ]] && printf '%-45s %s\n' "${d/#$H/~}" "$(size_of "$d")"
done

section "Downloads"
if [[ -d "$H/Downloads" ]]; then
  echo "Total: $(size_of "$H/Downloads"), files: $(find "$H/Downloads" -type f 2>/dev/null | wc -l), older than 90 days: $(find "$H/Downloads" -type f -mtime +90 2>/dev/null | wc -l)"
fi

section "Large files in \$HOME (> 500 MB)"
find "$H" -xdev -type f -size +500M -not -path '*/.local/share/Steam/*' -printf '%s\t%TY-%Tm-%Td\t%p\n' 2>/dev/null \
  | sort -rn | head -20 | awk -F'\t' '{printf "%7.1f GB  %s  %s\n", $1/1073741824, $2, $3}'

section "Packages"
if have pacman; then
  echo "Package manager: pacman"
  echo "Package cache /var/cache/pacman/pkg: $(size_of /var/cache/pacman/pkg), files: $(ls /var/cache/pacman/pkg 2>/dev/null | wc -l)"
  have paccache && echo "paccache -dk2 (what would be deleted keeping 2 versions): $(paccache -dk2 2>/dev/null | tail -1)" \
                || echo "paccache is not installed (package pacman-contrib)"
  orphans=$(pacman -Qdtq 2>/dev/null)
  echo "Orphaned packages (pacman -Qdtq): $(printf '%s' "$orphans" | grep -c .)"
  [[ -n "$orphans" ]] && echo "$orphans" | head -30 | sed 's/^/    /'
  for c in "$H/.cache/yay" "$H/.cache/paru"; do [[ -d "$c" ]] && echo "AUR cache ${c/#$H/~}: $(size_of "$c")"; done
  pacnew_files=$(find /etc -name '*.pacnew' -o -name '*.pacsave' 2>/dev/null)
  echo "Unresolved .pacnew/.pacsave: $(printf '%s' "$pacnew_files" | grep -c .)"
  [[ -n "$pacnew_files" ]] && echo "$pacnew_files" | sed 's/^/    /'
elif have apt-get; then
  echo "Package manager: apt"
  echo "Cache /var/cache/apt/archives: $(size_of /var/cache/apt/archives)"
  echo "apt autoremove would remove: $(apt-get -s autoremove 2>/dev/null | grep -c '^Remv')"
elif have dnf; then
  echo "Package manager: dnf"
  echo "Cache /var/cache/dnf: $(size_of /var/cache/dnf)"
fi
if have flatpak; then
  echo "Flatpak: user $(size_of "$H/.local/share/flatpak"), system $(size_of /var/lib/flatpak)"
fi
have snap && echo "Snap: $(size_of /var/lib/snapd)"

section "System"
have journalctl && journalctl --disk-usage 2>/dev/null
printf 'Coredumps: %s\n' "$(size_of /var/lib/systemd/coredump)"
if have systemctl; then
  failed=$( { systemctl --failed --no-legend; systemctl --user --failed --no-legend | sed 's/^/(user) /'; } 2>/dev/null)
  echo "Failed services: ${failed:-none}"
fi
have docker && { echo "Docker:"; docker system df 2>/dev/null; }

if (( DEEP )); then
  section "Development leftovers in projects (node_modules, venv, Rust target)"
  find "$H" -xdev -maxdepth 6 -path "$H/.*" -prune -o -type d \( -name node_modules -o -name .venv -o -name venv -o -name target \) -print -prune 2>/dev/null \
    | while read -r d; do
        p=$(dirname "$d"); n=$(basename "$d")
        case "$n" in
          node_modules) [[ -f "$p/package.json" ]] || continue ;;
          target)       [[ -f "$p/Cargo.toml" ]] || continue ;;
          *)            [[ -f "$d/pyvenv.cfg" ]] || continue ;;
        esac
        printf '%s\t%s\t%s\n' "$(du -s "$d" 2>/dev/null | cut -f1)" "$(stat -c %y "$p" | cut -d' ' -f1)" "$d"
      done | sort -rn | head -20 | awk -F'\t' '{printf "%7.1f MB  project changed %s  %s\n", $1/1024, $2, $3}'

  section "Duplicates (> 1 MB)"
  if have jdupes; then jdupes -r -S -X size-:1M "$H" 2>/dev/null | head -60
  elif have fdupes; then fdupes -r -S -G 1048576 "$H" 2>/dev/null | head -60
  else echo "neither jdupes nor fdupes is installed - skipping"; fi
fi
