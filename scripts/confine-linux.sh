#!/bin/sh
# Run one command confined on Linux, as scripts/target_runner.py's sandbox-exec profile does
# on macOS: no write outside the given roots, no network but loopback.
#
# usage: scripts/confine-linux.sh UID WRITE_ROOT[:WRITE_ROOT...] COMMAND [ARG...]
#
# Needs root to make the namespaces, and drops to UID before COMMAND. The filesystem is
# read-only, every mount of it, apart from the roots, a private /tmp, /var/tmp and /dev/shm, and the
# pseudoterminal devices. The command stays in the caller's session, so the caller's session
# cleanup still reaches everything it starts.
set -eu

if [ "${CONFINE_STAGE:-}" != inner ]; then
    exec env CONFINE_STAGE=inner unshare --mount --net -- "$0" "$@"
fi
unset CONFINE_STAGE

uid=$1 roots=$2
shift 2
mount --make-rprivate /
# The kernel's device, process and cgroup trees keep their own permissions.
while read -r _ _ _ _ target options _; do
    case "$target" in /proc | /proc/* | /sys | /sys/* | /dev | /dev/*) continue ;; esac
    case ",$options," in *,ro,*) continue ;; esac
    mount -o bind,remount,ro "$(printf %b "$target")"
done < /proc/self/mountinfo
IFS=:
for dir in $roots; do
    mount --bind "$dir" "$dir"
    mount -o bind,remount,rw "$dir"
done
unset IFS
for dir in /tmp /var/tmp /dev/shm; do
    [ ! -d "$dir" ] || mount -t tmpfs -o mode=1777,nosuid,nodev confine "$dir"
done
mount -o remount,rw /dev/pts 2>/dev/null || :
ip link set lo up 2>/dev/null || :
exec setpriv --reuid "$uid" --regid "$uid" --init-groups --no-new-privs -- "$@"
