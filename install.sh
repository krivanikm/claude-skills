#!/usr/bin/env bash
set -euo pipefail

REPO_OWNER="krivanikm"
REPO_NAME="claude-skills"
REPO_BRANCH="main"
TARGET_ROOT="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
OUR_SKILLS="arch-update linux-diagnose system-cleanup repo-status daily-plan study-buddy folder-tidy worker-router commit-craft release-notes readme-refresh dependency-audit secret-scan privacy-scrub skill-auditor arduino-dev esp32-dev fpga-dev"

usage() {
  cat <<USAGE
Usage:
  install.sh [--force] <skill-id>
  install.sh [--force] gh:<owner>/<repo>[/<path>][@branch]
  install.sh --list
  install.sh --help

Installs a skill folder into \${CLAUDE_SKILLS_DIR:-\$HOME/.claude/skills}.

Options:
  --force   overwrite an existing skill folder
  --list    print the ids of the skills in ${REPO_OWNER}/${REPO_NAME}
  --help    show this help
USAGE
}

fail() {
  echo "error: $*" >&2
  exit 1
}

force=0
spec=""

while [ $# -gt 0 ]; do
  case "$1" in
    --help|-h)
      usage
      exit 0
      ;;
    --list)
      for id in $OUR_SKILLS; do
        echo "$id"
      done
      exit 0
      ;;
    --force|-f)
      force=1
      ;;
    -*)
      fail "unknown option: $1"
      ;;
    *)
      [ -z "$spec" ] || fail "only one skill can be installed at a time"
      spec="$1"
      ;;
  esac
  shift
done

[ -n "$spec" ] || { usage >&2; exit 1; }

command -v curl >/dev/null 2>&1 || fail "curl is required"
command -v tar >/dev/null 2>&1 || fail "tar is required"

if [[ "$spec" == gh:* ]]; then
  ref="${spec#gh:}"
  branch="main"
  if [[ "$ref" == *@* ]]; then
    branch="${ref##*@}"
    ref="${ref%@*}"
  fi
  owner="${ref%%/*}"
  rest="${ref#*/}"
  [ "$rest" != "$ref" ] || fail "invalid spec, expected gh:<owner>/<repo>/<path>[@branch]"
  repo="${rest%%/*}"
  path="${rest#*/}"
  [ "$path" != "$rest" ] || path="."
  path="${path%/}"
  [ -n "$owner" ] && [ -n "$repo" ] && [ -n "$path" ] && [ -n "$branch" ] || fail "invalid spec, expected gh:<owner>/<repo>/<path>[@branch]"
else
  [[ "$spec" =~ ^[a-z0-9][a-z0-9-]*$ ]] || fail "invalid skill id: $spec"
  owner="$REPO_OWNER"
  repo="$REPO_NAME"
  branch="$REPO_BRANCH"
  path="skills/$spec"
fi

name="$(basename "$path")"
[ "$path" != "." ] || name="$repo"
destination="$TARGET_ROOT/$name"

if [ -e "$destination" ] && [ "$force" -ne 1 ]; then
  fail "$destination already exists, use --force to overwrite"
fi

workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT

url="https://codeload.github.com/$owner/$repo/tar.gz/$branch"
echo "Downloading $owner/$repo@$branch"
curl -fsSL "$url" -o "$workdir/archive.tar.gz" || fail "download failed: $url"

top="$(tar -tzf "$workdir/archive.tar.gz" | awk -F/ 'NR==1{print $1}')"
[ -n "$top" ] || fail "empty archive"

if [ "$path" = "." ]; then
  tar -xzf "$workdir/archive.tar.gz" -C "$workdir" || fail "could not extract archive"
else
  tar -xzf "$workdir/archive.tar.gz" -C "$workdir" --wildcards "$top/$path/*" 2>/dev/null || fail "folder not found in repository: $path"
fi

source_dir="$workdir/$top/$path"
[ -d "$source_dir" ] || fail "folder not found in repository: $path"
[ -f "$source_dir/SKILL.md" ] || fail "no SKILL.md in $path"

mkdir -p "$TARGET_ROOT"
if [ -e "$destination" ]; then
  rm -rf "$destination"
fi
cp -R "$source_dir" "$destination"

echo "Installed $name to $destination"
