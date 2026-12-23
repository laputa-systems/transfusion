#!/bin/sh
# Capture the C compiler helper invocation argv, then run the real Apple clang.
log=${BLOOD_CC_LOG:?BLOOD_CC_LOG not set}
{
    printf 'cc-call: cwd=%s argv=' "$PWD"
    for a in "$@"; do printf ' [%s]' "$a"; done
    printf '\n'
} >> "$log"
exec /usr/bin/clang "$@"
