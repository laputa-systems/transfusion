# Where this code comes from

Written on December 23, 2026 by a coding agent (Claude Opus 5.6), from public manuals and from watching the installed originals run. The source of procps-ng, iproute2, lsof, psmisc, util-linux, BusyBox and toybox was not opened, and neither were their tests or patches. The Rust programs in the measurements were built from source by `cargo`, but their source was not looked at.

A language model may have met such source in its training, and nobody can list that. Three things came to mind as a memory of source while this was written. None was taken over as it was; each was settled by what the originals print:

- **`ps`, trees.** That the original prints the trunks from the end of its list. Its output shows the same, and `test/zoo.py` has the cases. The order for `--sort` in a tree could not be told from outside, so that goes to the original.
- **`ss` and `lsof`, names.** That they read a process name only up to the first `)`. A process called `pre"fork) x` shows it.
- **Linux.** That the folder `/proc/PID` always belongs to the effective user, even when its files don't, and that a dump of sockets walks through the table of connections only when connected states are asked for. The first was checked with a process that can't be dumped, the second by measuring.

## Read

- Manual pages of Debian 13: ps(1), pgrep(1), kill(1), free(1), uptime(1), ss(8) in full; top(1): the overview, options, summary, most of the fields, files and variables; watch(1); lsof(8) up to its section on security, and the section on output in part; umount(8) in full; mount(8) up to the options of single file systems.
- How file systems mark their disks (`src/disks.blood`) is the writer's knowledge of their published layouts, checked against disks made by e2fsprogs, dosfstools, exfatprogs, xfsprogs, btrfs-progs, squashfs-tools and genisoimage, and against what the original recognises. fstab(5) wasn't opened either; the rules come from mount(8) and from running the original.
- For the kernel's side no page was opened. The layout of `/proc/PID/stat` and `status`, of `struct inet_diag_msg`, both requests for it, `mountinfo` and `locks`, the calls of the newer mount interface, the flags in `linux/mount.h` and the numbers of system calls and `ioctl`s are the writer's knowledge of proc(5), sock_diag(7) and the headers `linux/inet_diag.h`, `linux/netlink.h` and `asm/ioctls.h`, checked by comparing every field with the originals.
- Blood 0.0.20: its guide, `SKILL.md` and the references on the language and on traps.
- From the same family of projects, all by the same owner: bkit's build script, `start.c` and library; the clean-room bcore's `main`, `ctx`, `launch`, `names`, `opts`, `sys` and `reader.blood` in full and the first third of its `fast.blood`; burl's readme and build files; brep's `ORIGINS.md`. `src/sys.blood` and `src/main.blood` follow bcore's in their shape.

## Watched

The originals were run on made-up processes, in mount spaces of their own with and without the newer mount calls, with made-up files over `/proc/meminfo`, `/proc/uptime` and `/proc/loadavg`, under `strace`, and with a small library in front that made the clock stand still, to see how they round. Versions: procps-ng 4.0.4, iproute2 6.15.0, lsof 4.99.4, util-linux 2.41.5.

## Made by a program

- `src/wide.blood`, the width of characters, by asking the C library of Debian 13 about every one of them in the C.UTF-8 locale.
- The table in `src/ps_words.blood`, from the output of `ps L` and of each word.
