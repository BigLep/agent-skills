#!/usr/bin/env bash
# Links every skill in this repo into ~/.agents/skills (Codex and other agents) and
# ~/.claude/skills (Claude Code), so edits here take effect immediately. On the authoring machine
# these skills are symlinked, not installed with `npx skills add` (which copies them), so trying a
# change never needs a reinstall, or a commit and push first: the next agent run uses the edit.
# Safe to rerun: existing correct links are left alone, and a name already taken by something else
# is reported, not overwritten. Exits 1 if any skill could not be linked.
set -uo pipefail

repo=$(cd "$(dirname "$0")/.." && pwd)
agents="$HOME/.agents/skills"
claude="$HOME/.claude/skills"
mkdir -p "$agents" "$claude"
status=0

link() {
  local target=$1 path=$2
  if [[ -L $path ]]; then
    [[ $(readlink "$path") == "$target" ]] && return 0
    echo "conflict: $path -> $(readlink "$path") (expected $target)"
    status=1
  elif [[ -e $path ]]; then
    echo "conflict: $path exists and is not a link"
    status=1
  else
    ln -s "$target" "$path" && echo "linked $path -> $target"
  fi
}

for dir in "$repo"/skills/*/; do
  [[ -f $dir/SKILL.md ]] || continue
  name=$(basename "$dir")
  link "${dir%/}" "$agents/$name"
  link "../../.agents/skills/$name" "$claude/$name"
done
exit $status
