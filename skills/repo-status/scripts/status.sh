#!/usr/bin/env bash
set -u
dirs=("$@")
if [[ ${#dirs[@]} -eq 0 ]]; then
  read -r -a dirs <<< "${REPO_STATUS_DIRS:-$HOME/Projects $HOME/GitHub}"
fi
printf '%-55s %-14s %5s %5s %6s  %-12s %s\n' REPOSITORY BRANCH CHANGES AHEAD BEHIND LAST_COMMIT NOTE
find "${dirs[@]}" -maxdepth 4 -name .git -not -path '*/node_modules/*' -not -path '*/.history/*' 2>/dev/null | sort | while read -r git_dir; do
  repo=$(dirname "$git_dir")
  cd "$repo" || continue
  branch=$(git symbolic-ref --short HEAD 2>/dev/null || echo "(detached)")
  changes=$(git status --porcelain 2>/dev/null | wc -l)
  upstream=$(git rev-parse --abbrev-ref '@{u}' 2>/dev/null)
  if [[ -n "$upstream" ]]; then
    ahead=$(git rev-list --count '@{u}..HEAD' 2>/dev/null)
    behind=$(git rev-list --count 'HEAD..@{u}' 2>/dev/null)
    note=""
  else
    ahead="-"
    behind="-"
    note=$(git remote | grep -q . && echo "no upstream" || echo "no remote")
  fi
  last_commit=$(git log -1 --format=%cs 2>/dev/null || echo "-")
  printf '%-55s %-14s %5s %5s %6s  %-12s %s\n' "${repo/#$HOME/~}" "${branch:0:14}" "$changes" "$ahead" "$behind" "$last_commit" "$note"
done
echo
echo "BEHIND = commits on the remote that are not local (based on the last fetch)."
