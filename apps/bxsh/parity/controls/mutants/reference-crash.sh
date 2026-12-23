#!/bin/sh
# Invalid reference: terminates by SIGSEGV instead of an exit status.
kill -SEGV "$$"
sleep 1
exit 0
