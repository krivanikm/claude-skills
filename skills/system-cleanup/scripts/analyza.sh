#!/usr/bin/env bash
# Read-only analýza: čo zaberá miesto a čo sa dá upratať. Nič nemení ani nemaže.
# Použitie: analyza.sh [--hlboko]   (--hlboko pridá hľadanie duplikátov a vývojárskeho odpadu)

set -u
HLBOKO=0; [[ "${1:-}" == "--hlboko" ]] && HLBOKO=1
H="$HOME"
sekcia() { printf '\n### %s\n' "$1"; }
velkost() { [[ -e "$1" ]] && du -sh "$1" 2>/dev/null | cut -f1 || echo "-"; }
ma() { command -v "$1" >/dev/null 2>&1; }

echo "# Analýza počítača ($(date '+%F %H:%M'), $(uname -n), $(uname -r))"

sekcia "Disky"
df -h -x tmpfs -x devtmpfs -x squashfs -x overlay -x efivarfs 2>/dev/null

sekcia "Najväčšie priečinky v \$HOME (vrátane skrytých)"
du -xh --max-depth=1 "$H" 2>/dev/null | sort -rh | head -15

sekcia "Cache a kôš"
printf '%-45s %s\n' "~/.cache" "$(velkost "$H/.cache")"
du -xh --max-depth=1 "$H/.cache" 2>/dev/null | sort -rh | sed -n '2,9p' | sed 's/^/    /'
printf '%-45s %s\n' "Kôš (~/.local/share/Trash)" "$(velkost "$H/.local/share/Trash")"
printf '%-45s %s\n' "Náhľady (~/.cache/thumbnails)" "$(velkost "$H/.cache/thumbnails")"
for d in "$H/.npm/_cacache" "$H/.cargo/registry" "$H/.gradle/caches" "$H/.m2/repository" "$H/go/pkg/mod" "$H/.local/share/pnpm/store"; do
  [[ -d "$d" ]] && printf '%-45s %s\n' "${d/#$H/~}" "$(velkost "$d")"
done

sekcia "Downloads"
if [[ -d "$H/Downloads" ]]; then
  echo "Spolu: $(velkost "$H/Downloads"), súborov: $(find "$H/Downloads" -type f 2>/dev/null | wc -l), starších ako 90 dní: $(find "$H/Downloads" -type f -mtime +90 2>/dev/null | wc -l)"
fi

sekcia "Veľké súbory v \$HOME (> 500 MB)"
find "$H" -xdev -type f -size +500M -not -path '*/.local/share/Steam/*' -printf '%s\t%TY-%Tm-%Td\t%p\n' 2>/dev/null \
  | sort -rn | head -20 | awk -F'\t' '{printf "%7.1f GB  %s  %s\n", $1/1073741824, $2, $3}'

sekcia "Balíčky"
if ma pacman; then
  echo "Správca: pacman"
  echo "Cache balíčkov /var/cache/pacman/pkg: $(velkost /var/cache/pacman/pkg), súborov: $(ls /var/cache/pacman/pkg 2>/dev/null | wc -l)"
  ma paccache && echo "paccache -dk2 (čo by sa zmazalo pri ponechaní 2 verzií): $(paccache -dk2 2>/dev/null | tail -1)" \
              || echo "paccache nie je nainštalovaný (balík pacman-contrib)"
  sir=$(pacman -Qdtq 2>/dev/null)
  echo "Osirelé balíčky (pacman -Qdtq): $(printf '%s' "$sir" | grep -c .)"
  [[ -n "$sir" ]] && echo "$sir" | head -30 | sed 's/^/    /'
  for c in "$H/.cache/yay" "$H/.cache/paru"; do [[ -d "$c" ]] && echo "AUR cache ${c/#$H/~}: $(velkost "$c")"; done
  pn=$(find /etc -name '*.pacnew' -o -name '*.pacsave' 2>/dev/null)
  echo "Nevyriešené .pacnew/.pacsave: $(printf '%s' "$pn" | grep -c .)"
  [[ -n "$pn" ]] && echo "$pn" | sed 's/^/    /'
elif ma apt-get; then
  echo "Správca: apt"
  echo "Cache /var/cache/apt/archives: $(velkost /var/cache/apt/archives)"
  echo "apt autoremove by odstránil: $(apt-get -s autoremove 2>/dev/null | grep -c '^Remv')"
elif ma dnf; then
  echo "Správca: dnf"
  echo "Cache /var/cache/dnf: $(velkost /var/cache/dnf)"
fi
if ma flatpak; then
  echo "Flatpak: user $(velkost "$H/.local/share/flatpak"), system $(velkost /var/lib/flatpak)"
fi
ma snap && echo "Snap: $(velkost /var/lib/snapd)"

sekcia "Systém"
ma journalctl && journalctl --disk-usage 2>/dev/null
printf 'Coredumpy: %s\n' "$(velkost /var/lib/systemd/coredump)"
if ma systemctl; then
  f=$( { systemctl --failed --no-legend; systemctl --user --failed --no-legend | sed 's/^/(user) /'; } 2>/dev/null)
  echo "Zlyhané služby: ${f:-žiadne}"
fi
ma docker && { echo "Docker:"; docker system df 2>/dev/null; }

if (( HLBOKO )); then
  sekcia "Vývojársky odpad v projektoch (node_modules, venv, Rust target)"
  # Len priečinky vedľa súboru projektu, mimo skrytých priečinkov (tam sú interné dáta nástrojov).
  find "$H" -xdev -maxdepth 6 -path "$H/.*" -prune -o -type d \( -name node_modules -o -name .venv -o -name venv -o -name target \) -print -prune 2>/dev/null \
    | while read -r d; do
        p=$(dirname "$d"); n=$(basename "$d")
        case "$n" in
          node_modules) [[ -f "$p/package.json" ]] || continue ;;
          target)       [[ -f "$p/Cargo.toml" ]] || continue ;;
          *)            [[ -f "$d/pyvenv.cfg" ]] || continue ;;
        esac
        printf '%s\t%s\t%s\n' "$(du -s "$d" 2>/dev/null | cut -f1)" "$(stat -c %y "$p" | cut -d' ' -f1)" "$d"
      done | sort -rn | head -20 | awk -F'\t' '{printf "%7.1f MB  projekt zmenený %s  %s\n", $1/1024, $2, $3}'

  sekcia "Duplikáty (> 1 MB)"
  if ma jdupes; then jdupes -r -S -X size-:1M "$H" 2>/dev/null | head -60
  elif ma fdupes; then fdupes -r -S -G 1048576 "$H" 2>/dev/null | head -60
  else echo "jdupes ani fdupes nie je nainštalovaný – preskakujem"; fi
fi
