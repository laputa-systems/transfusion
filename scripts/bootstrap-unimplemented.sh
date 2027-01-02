#!/bin/sh
# Refuse an unimplemented Transfusion task visibly instead of reporting a pass.
set -eu
LC_ALL=C
export LC_ALL

task=${1:-unknown}
printf 'transfusion: task %s is not implemented in the macOS arm64 bootstrap pass\n' "$task" >&2
printf 'transfusion: see docs/roadmap.md and work/tickets for the gate that owns it\n' >&2
exit 78
