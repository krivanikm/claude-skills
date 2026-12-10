#!/usr/bin/env bash
# Prehľad všetkých git repozitárov: necommitnuté zmeny, nepushnuté commity, posledná aktivita. Len číta.
# Použitie: stav.sh [priečinky...]  (predvolené: ~/Projects ~/GitHub, alebo $STAV_PROJEKTOV_DIRS)
set -u
dirs=("$@"); [[ ${#dirs[@]} -eq 0 ]] && read -r -a dirs <<< "${STAV_PROJEKTOV_DIRS:-$HOME/Projects $HOME/GitHub}"
printf '%-55s %-14s %5s %5s %5s  %-10s %s\n' REPO VETVA ZMEN NEPUSH ZA POSLEDNY_COMMIT POZNAMKA
find "${dirs[@]}" -maxdepth 4 -name .git -not -path '*/node_modules/*' -not -path '*/.history/*' 2>/dev/null | sort | while read -r g; do
  r=$(dirname "$g"); cd "$r" || continue
  b=$(git symbolic-ref --short HEAD 2>/dev/null || echo "(detached)")
  ch=$(git status --porcelain 2>/dev/null | wc -l)
  up=$(git rev-parse --abbrev-ref '@{u}' 2>/dev/null)
  if [[ -n "$up" ]]; then ahead=$(git rev-list --count '@{u}..HEAD' 2>/dev/null); behind=$(git rev-list --count 'HEAD..@{u}' 2>/dev/null); pozn=""
  else ahead="-"; behind="-"; pozn=$(git remote | grep -q . && echo "bez upstream" || echo "bez remote"); fi
  last=$(git log -1 --format=%cs 2>/dev/null || echo "-")
  printf '%-55s %-14s %5s %5s %5s  %-10s %s\n' "${r/#$HOME/~}" "${b:0:14}" "$ch" "$ahead" "$behind" "$last" "$pozn"
done
echo; echo "ZA = commity na remote, ktoré lokálne nemáš (podľa posledného fetchu)."
