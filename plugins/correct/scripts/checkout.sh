#!/bin/bash
# Clones the Consult repository into ~/.consult/consult, or updates it, and
# prints the folder. The correct skill reads the current rules there, and
# check-draft.sh reads which names are public. Nothing changes or commits to it.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

need git
if [ ! -e "$checkout" ]; then
    mkdir -p "$consult_home"
    git clone -q "https://github.com/$destination.git" "$checkout" >&2 || fail "Can't clone $destination."
else
    require_clean_checkout
    git -C "$checkout" pull -q --ff-only >&2 || fail "Can't update $checkout."
fi
require_checkout
echo "$checkout"
