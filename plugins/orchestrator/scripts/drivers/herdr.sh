# shellcheck shell=bash
driver_active() { [ -n "${HERDR_PANE_ID:-}" ]; }

driver_open() {
    local pane
    pane=$(herdr tab create --workspace "$HERDR_WORKSPACE_ID" --label "$1" --cwd "$2" --no-focus |
        jq -er '.result.root_pane.pane_id')
    herdr pane run "$pane" "claude attach $3" >/dev/null || { driver_close "$pane"; return 1; }
    echo "$pane"
}

driver_focus() {
    local tab
    tab=$(herdr pane get "$1" | jq -er '.result.pane.tab_id')
    herdr tab focus "$tab" >/dev/null
}

driver_close() { herdr pane close "$1" >/dev/null; }
