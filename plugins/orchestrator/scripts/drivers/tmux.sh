# shellcheck shell=bash
driver_active() { [ -n "${TMUX:-}" ] && [ -n "${TMUX_PANE:-}" ]; }

driver_open() {
    local session
    session=$(tmux display-message -p -t "$TMUX_PANE" '#{session_id}')
    tmux new-window -d -P -F '#{pane_id}' -t "$session:" -n "$1" -c "$2" claude attach "$3"
}

driver_focus() { tmux select-window -t "$1"; tmux select-pane -t "$1"; }

driver_close() { tmux kill-pane -t "$1"; }
