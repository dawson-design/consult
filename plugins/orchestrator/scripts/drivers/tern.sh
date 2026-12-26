# shellcheck shell=bash
driver_active() { [ -n "${TERN_PANE:-}" ]; }

driver_open() {
    local session block
    session=$(tern ls --json | jq -er --arg pane "$TERN_PANE" \
        'first(.sessions[] | select(any(.tabs[].blocks[]; (.id | tostring) == $pane)) | .id)')
    block=$(tern new tab "$session" --cwd "$2" --json -- claude attach "$3" | jq -er '.block')
    tern rename "$block" "$1" >/dev/null || true
    echo "$block"
}

driver_focus() { tern focus "$1" >/dev/null; }

driver_close() { tern close "$1" >/dev/null; }
