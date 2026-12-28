#!/bin/bash
# Run a bash script from stdin inside WSL, with the workspace as the working folder.
# wsl.exe expands $names in "bash -lc" arguments, so the script goes through a file.
dir="/h/OpenMW PS3/claude/v536/tmp"
file=$(mktemp -p "$dir" wsl.XXXXXX.sh)
{ echo 'cd "/mnt/h/OpenMW PS3"'; cat; } > "$file"
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash "/mnt/h/OpenMW PS3/claude/v536/tmp/$(basename "$file")" 2>&1 | tr -d '\000' | grep -a -v '^wsl: \|^w s l'
code=${PIPESTATUS[0]}
rm -f "$file"
exit $code
