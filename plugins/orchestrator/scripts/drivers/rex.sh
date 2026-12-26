# shellcheck shell=bash
driver_active() { [ -n "${REX_BLOCK:-}" ]; }

driver_open() {
    rex window new "$1" -s "$REX_BLOCK" -c "$2" --focus=false --json -- claude attach "$3" |
        jq -er '.block_ids[0]'
}

driver_focus() { rex focus -s "$REX_BLOCK" "$1" >/dev/null; }

driver_close() { rex block close "$1" >/dev/null; }
