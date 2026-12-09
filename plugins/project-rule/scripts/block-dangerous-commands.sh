#!/usr/bin/env bash
set -euo pipefail

# Block dangerous shell commands
# Event: PreToolUse | Matcher: Bash | Action: BLOCK
#
# Rules live in check-dangerous-command.py (see its docstring). Local cleanup
# is allowed on purpose: rm -r of nested paths such as temp, build and worktree
# dirs, and DROP DATABASE/SCHEMA on 127.0.0.1, localhost or a Unix socket.

source "$(dirname "$0")/_lib.sh"

COMMAND=$(hook_field tool_input.command)

# Fail-open if no command found
if [ -z "$COMMAND" ]; then
  exit 0
fi

if [ "$HOOK_JSON_TOOL" = "python3" ]; then
  printf '%s' "$COMMAND" | python3 "$(dirname "$0")/check-dangerous-command.py" "$(hook_field cwd)"
  exit $?
fi

# jq-only machines: no python3 for the precise rules, fall back to the strict
# patterns. These also block local rm -r of absolute paths and local DROP DATABASE.
DANGEROUS_PATTERNS=(
  'rm\s+-r[fe]*\s+/'
  'rm\s+-[fe]*r[fe]*\s+/'
  'DROP\s+DATABASE'
  'DROP\s+SCHEMA'
  'git\s+push\s+.*--force\s+.*\b(main|master)\b'
  'git\s+push\s+.*-f\s+.*\b(main|master)\b'
  'chmod\s+-R\s+777\s+/'
  ':\(\)\s*\{\s*:\|:\s*&\s*\}\s*;'
  'mkfs\.'
  '>\s*/dev/sda'
  'dd\s+if=.*of=/dev/'
)

for pattern in "${DANGEROUS_PATTERNS[@]}"; do
  if echo "$COMMAND" | grep -qiE "$pattern"; then
    echo "BLOCKED: Dangerous command detected matching pattern: $pattern" >&2
    echo "Command: $COMMAND" >&2
    exit 2
  fi
done

exit 0
