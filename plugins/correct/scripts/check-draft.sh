#!/bin/bash
# check-draft.sh DRAFT_FOLDER: looks for missing sections and private names in
# what would be published. It prints each one with its line, or the fingerprint
# that approve.sh needs. find-private.pl has the rules.
set -uo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

[ $# -eq 1 ] || fail "Usage: check-draft.sh DRAFT_FOLDER"
take_snapshot "$1"
check_snapshot
print=$(fingerprint)
echo "Passed, against $(cat "$snapshot/source")"
[ ! -s "$snapshot/allowed-terms" ] || { echo "Allowed in this draft only:"; cat "$snapshot/allowed-terms"; echo; }
echo "Fingerprint: $print"
