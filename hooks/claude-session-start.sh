#!/bin/bash
# Claude Code SessionStart hook (agent-handover-kit): loads AGENTS.override.md from the project root and working directory, or asks Claude to read it when it is too long to load whole.

limit=9000
input=$(cat)
cwd=$(printf '%s' "$input" | python3 -c 'import json, sys
try:
    print(json.load(sys.stdin).get("cwd", ""))
except Exception:
    pass' 2>/dev/null)

files=()
seen=""
for dir in "$CLAUDE_PROJECT_DIR" "$cwd"; do
    [ -n "$dir" ] || continue
    file="$dir/AGENTS.override.md"
    [ -f "$file" ] || continue
    real=$(cd "$(dirname "$file")" && pwd -P)/AGENTS.override.md
    case "$seen" in *"|$real|"*) continue ;; esac
    seen="$seen|$real|"
    files+=("$real")
done

[ ${#files[@]} -gt 0 ] || exit 0

total=0
for file in "${files[@]}"; do
    total=$((total + $(wc -m < "$file")))
done

if [ "$total" -le "$limit" ]; then
    for file in "${files[@]}"; do
        printf 'Contents of %s (AGENTS.override.md, loaded in full; follow it where it differs from AGENTS.md):\n\n' "$file"
        cat "$file"
        printf '\n\n'
    done
else
    for file in "${files[@]}"; do
        printf 'IMPORTANT: %s exists but is %s characters, too long to load at session start.\n' "$file" "$(wc -m < "$file" | tr -d ' ')"
    done
    printf 'Before any other work, read each file above in full with the Read tool (no offset or limit) and follow it where it differs from AGENTS.md.\n'
fi

exit 0
