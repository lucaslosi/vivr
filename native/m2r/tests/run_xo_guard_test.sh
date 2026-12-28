#!/bin/bash
# Host test of the execute-only guard (native/m2r/xo_guard.h).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
B=$(mktemp -d); trap 'rm -rf "$B"' EXIT
"${CC:-cc}" -std=c11 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -o "$B/t" "$HERE/xo_guard_test.c"
"$B/t"
