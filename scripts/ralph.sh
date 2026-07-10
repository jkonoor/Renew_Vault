#!/usr/bin/env bash
#
# ralph.sh — drive RenewVault forward one thinnest slice per iteration.
#
# Each iteration runs two Claude Code passes:
#   1. implementer (prompt.md)  — fixes open QA reviews, else ships the next slice
#   2. QA          (qa_prompt.md) — reviews the last commit into REVIEWS.md
#
# The implementer gets the current branch + recent commits as context and stays
# on that branch — it never creates one. Stops when the implementer emits
# "COMPLETE" (all phases in PROGRESS.md done).
#
# Usage: scripts/ralph.sh <max_iterations>

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROMPT_FILE="$SCRIPT_DIR/prompt.md"
QA_PROMPT_FILE="$SCRIPT_DIR/qa_prompt.md"

max_iterations="${1:-}"

if [[ -z "$max_iterations" || ! "$max_iterations" =~ ^[0-9]+$ ]]; then
  echo "Usage: $0 <max_iterations>" >&2
  exit 1
fi

for file in "$PROMPT_FILE" "$QA_PROMPT_FILE"; do
  [[ -f "$file" ]] || { echo "Prompt file not found: $file" >&2; exit 1; }
done

qa_prompt="$(cat "$QA_PROMPT_FILE")"

for ((i = 1; i <= max_iterations; i++)); do
  echo "=== ralph iteration $i/$max_iterations: implementer ==="

  branch="$(git branch --show-current)"
  recent_commits="$(git log --oneline -n 15 2>/dev/null || echo none)"
  prompt="Current branch (do NOT create another): $branch
Recent commits:
$recent_commits

$(cat "$PROMPT_FILE")"

  output="$(claude -p "$prompt" --dangerously-skip-permissions 2>&1 | tee /dev/stderr)"

  if echo "$output" | grep -q '<promise>COMPLETE</promise>'; then
    echo "=== 'COMPLETE' emitted — stopping after iteration $i ==="
    exit 0
  fi

  echo "=== ralph iteration $i/$max_iterations: QA ==="
  claude -p "$qa_prompt" --dangerously-skip-permissions 2>&1
done

echo "=== reached max iterations ($max_iterations) without completion ==="
