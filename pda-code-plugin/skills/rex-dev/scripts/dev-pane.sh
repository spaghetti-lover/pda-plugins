#!/usr/bin/env bash
# Runs a long-lived command in a minimized floating pane labelled dev:<role>, in the
# Rex window of the pane this is called from, so the user can toggle it over that tab.
#
#   dev-pane.sh <role>                 print the pane's block ID, or exit 1 if none
#   dev-pane.sh <role> -- <command>    start it in $PWD unless the pane already exists
#
# Prints "existing <block>" or "started <block>".
set -euo pipefail

role="${1:?usage: dev-pane.sh <role> [-- command...]}"
shift
label="dev:$role"

me="$(rex whoami --json)"
session="$(jq -r .session_id <<<"$me")"
window="$(jq -r .window_id <<<"$me")"
if [[ "$session" == null || "$window" == null ]]; then
	echo "error: not running inside a Rex pane" >&2
	exit 1
fi

view="$(rex api call session.view "$(jq -nc --arg s "$session" '{session_id: $s}')")"
window_layers() { jq --arg w "$window" '.windows[] | select(.window_id == $w) | .layers' <<<"$view"; }
block="$(window_layers | jq -r --arg l "$label" '[.[].blocks[]? | select(.label == $l) | .block_id][0] // empty')"

if [[ $# -eq 0 ]]; then
	[[ -n "$block" ]] && echo "$block" && exit 0
	exit 1
fi
[[ "$1" == -- ]] && shift
if [[ -n "$block" ]]; then
	echo "existing $block"
	exit 0
fi

# A shell that the command is typed into, so the user's PATH and aliases apply and the
# shell stays after ctrl+c for a restart. Each new pane sits a little higher than the last.
count="$(window_layers | jq '[.[] | select(any(.blocks[]?; .label | startswith("dev:")))] | length')"
y="$(jq -n --argjson n "$count" '[0.12 - 0.03 * $n, 0.02] | max')"
created="$(rex api call session.new_layer "$(jq -nc \
	--arg s "$session" --arg w "$window" --arg l "$label" --arg d "$PWD" --argjson y "$y" '{
	session_id: $s, window_id: $w, focus: false, bounds: [0.15, $y, 0.83, 0.85],
	layout: {block: {flavor: "com.superlogical.terminal.shell", label: $l, options: {cwd: $d}}}}')")"
layer="$(jq -r .layer_id <<<"$created")"
block="$(jq -r '.block_ids[0]' <<<"$created")"
rex api call session.set_layer_state "$(jq -nc --arg s "$session" --arg l "$layer" \
	'{session_id: $s, layer_id: $l, state: "minimized"}')" >/dev/null

# Typed before the shell has started, the command is echoed above the login banner.
# The shell reports its folder (OSC 7) as it draws its first prompt, so wait for that,
# up to 10s for a shell that never reports it.
for _ in $(seq 50); do
	rex block call -b "$block" pwd 2>/dev/null | jq -e '.pwd != null' >/dev/null && break
	sleep 0.2
done
rex send -b "$block" "$*"
rex send-key -b "$block" enter
echo "started $block"
