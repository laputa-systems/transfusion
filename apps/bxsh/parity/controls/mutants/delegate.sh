#!/bin/sh
# Control helper: delegate transparently to the real pinned reference binary.
exec "@REFERENCE@" "$@"
