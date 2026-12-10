#!/usr/bin/env bash
set -euo pipefail

if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "not a git repository" >&2
  exit 1
fi

range="${1:-}"
last_tag="$(git describe --tags --abbrev=0 2>/dev/null || true)"

if [ -z "$range" ]; then
  if [ -n "$last_tag" ]; then
    range="${last_tag}..HEAD"
  else
    range="HEAD"
  fi
fi

count="$(git rev-list --count --no-merges "$range")"

echo "last_tag: ${last_tag:-none}"
echo "range: $range"
echo "commits: $count"
echo "---"
git log --no-merges --pretty=format:'%h|%an|%s' "$range"
echo
