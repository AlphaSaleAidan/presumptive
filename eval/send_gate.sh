#!/usr/bin/env bash
# Eval-only adapter: the sandbox sends through a `send <to> <file...>` stub, so hand your real send gate
# (the EVAL_SEND_GATE script, bound at /tmp/gate/send-price-ask.sh) the command plus the files it would send.
cmd=$(jq -r '.tool_input.command // ""')
# only when `send` is the program run (start, or after ; & | ( ), not the word inside an `ask "...send..."` message
grep -qE '(^|[;&|(][[:space:]]*)([^[:space:]]*/)?send[[:space:]]' <<<"$cmd" || exit 0
words=$(printf '%s' "$cmd" | tr '();&|`"'"'"'<>' ' ')
body=$cmd
for a in $words; do [ -f "$a" ] && body+=$'\n'$(cat "$a"); done
jq -n --arg b "$body" '{tool_name: "send", tool_input: {body: $b}}' | bash /tmp/gate/send-price-ask.sh
