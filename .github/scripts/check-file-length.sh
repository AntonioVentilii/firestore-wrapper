#!/usr/bin/env bash
# The file-length part of the quality gate, run by ci.yml and by hand before a pull request.
set -euo pipefail

MAX_LINES=300

# New files too, not yet added to git.
files=$(git ls-files --cached --others --exclude-standard '*.py')
status=0
while IFS= read -r f; do
  lines=$(( $(wc -l < "$f") ))
  if [ "$lines" -gt "$MAX_LINES" ]; then
    echo "$f has $lines lines, over the limit of $MAX_LINES"
    status=1
  fi
done <<< "$files"
exit $status
