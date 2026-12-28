#!/bin/bash
# play.sh SESSION CMD...   send commands one after another to a running headless session; prints the last screenshot path
S=$1; shift; H="$HOME/.claude/skills/pcsx2-ai/scripts/claude_session.py"
for c in "$@"; do o=$(py -3.11 -B "$H" send "$S" "$c"); done
echo "$o" | grep -o '"screenshot": "[^"]*"' | tail -1 || echo "$o" | tail -5
