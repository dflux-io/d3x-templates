#!/bin/sh
# Writes catalog.json, the index of every flow and suite of this repository, or
# says that it is stale. It is the output of `rk catalog -output json`, so that
# the catalog can be searched without rk.
#
#   scripts/update-catalog.sh           write catalog.json
#   scripts/update-catalog.sh -check    write nothing; exit 1 when it is stale
#
# Run it after a flow or a suite is added, changed or removed. RK names the rk to
# use, rk on the PATH by default: one that has the `catalog` command.
# Exit status: 0 done or current, 1 stale, 2 usage or rk failed.
set -eu

rk=${RK:-rk}
cd "$(dirname "$0")/.."

case "${1:-}" in
"" | -check) ;;
*)
	echo "usage: scripts/update-catalog.sh [-check]" >&2
	exit 2
	;;
esac

new=$(mktemp "${TMPDIR:-/tmp}/catalog.XXXXXX")
trap 'rm -f "$new"' EXIT

if ! "$rk" catalog -templates . -output json >"$new"; then
	echo "update-catalog: \`$rk catalog\` failed; is it an rk that has the command?" >&2
	exit 2
fi

if [ "${1:-}" = -check ]; then
	if ! cmp -s "$new" catalog.json; then
		echo "catalog.json is stale: run scripts/update-catalog.sh" >&2
		diff catalog.json "$new" | head -20 >&2 || true
		exit 1
	fi
	echo "catalog.json is current"
	exit 0
fi

# Not mv: the file keeps its mode.
cat "$new" >catalog.json
echo "wrote catalog.json"
