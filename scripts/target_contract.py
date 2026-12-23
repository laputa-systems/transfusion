#!/usr/bin/env python3
"""Frozen-target inventory and reference-sweep contract for T03b (TRF-35).

This module records facts about the frozen XSH compatibility target
(`apps/bxsh/compat/pins.json` `target`) and the externally pinned BPOZ sweep
grammar. BPOZ source is not redistributed here: the grammar below was read
(read-only) from the donor checkout at BPOZ pin 3e795e6a... and is
independently implemented in Transfusion's own vocabulary.

Every case in the target has exactly one primary disposition here; the
inventory script writes them out and the sweep script executes only the
`sweep-safe*` subset under confinement.
"""

import os
import posixpath
import re
from pathlib import Path

BPOZ_CONTRACT_PIN = "3e795e6a627c17e33281a61492c70d92f6bedb00"

# BPOZ's sweep roots: files that are safe to run as top-level scripts.
SWEEP_ROOTS = (
    "docs/snippets",
    "tests/fixtures/runtime",
    "tests/fixtures/syntax",
    "tests/fixtures/sema",
    "bench/codemode/contexts/checks",
    "tests/xsh",
    "core/tests",
)

# Roots whose sweep files are native test modules: running them as a script
# executes only imports and declarations, never a test body.
BPOZ_NATIVE_TEST_ROOTS = ("tests/xsh/", "core/tests/")

# Roots discovered by `xsht test` at the frozen target (from xsht-config.ini's
# `test_roots`). Kept in the native-test-body denominator separately.
NATIVE_TEST_ROOT_PREFIXES = (
    "core/tests/",
    "tests/xsh/",
    "dev/tests/",
    "showcase/tests/",
    "bench/codemode/harness_xsh/tests/",
    "formal/tests/scripts/",
)

# Sweep files that no standalone run can measure, as named by the BPOZ
# contract. The reason is preserved verbatim in the inventory and receipts.
_GUARDED_REASON = "its Rust test resolves imports in tests/fixtures/modules/guarded-requirements"
SWEEP_UNMEASURED = {
    "docs/snippets/tour/14-top-cpu.xsh": (
        "snapshot() samples live /proc/PID/stat twice and ranks CPU tick deltas; "
        "paired runs cannot share the same process and scheduling state"
    ),
    "tests/fixtures/runtime/exported-effect-union.xsh": "imports a module its Rust test writes in memory",
    "tests/fixtures/runtime/guarded-correspondence.xsh": _GUARDED_REASON,
    "tests/fixtures/runtime/guarded-requirements-forwarding.xsh": _GUARDED_REASON,
    "tests/fixtures/runtime/guarded-requirements-local-forwarding.xsh": _GUARDED_REASON,
    "tests/fixtures/runtime/guarded-requirements-preload.xsh": _GUARDED_REASON,
    "tests/fixtures/runtime/guarded-requirements-render.xsh": _GUARDED_REASON,
}

# Sweep files compared under a named rule instead of raw bytes.
SWEEP_WALL_CLOCK = frozenset({"docs/snippets/spec/43-env-strings.xsh"})
SWEEP_CONCURRENT_STDERR = frozenset({"docs/snippets/spec/35-spawn-wait.xsh"})
BACKUP_SCRIPT = "docs/snippets/tour/07-backup.xsh"

SWEEP_TIMEOUT_MS = 60_000
SWEEP_OUTPUT_LIMIT = 4 * 1024 * 1024
CHECK_TIMEOUT_MS = 60_000
SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# BPOZ file categories, used only to label the full target listing.
CATEGORY_RULES = (
    ("core/lib/", "core-lib"),
    ("core/tests/", "core-test"),
    ("core/", "core-command"),
    ("docs/snippets/", "snippet"),
    ("tests/fixtures/", "fixture"),
    ("tests/", "test"),
    ("stdlib/", "stdlib"),
    ("showcase/", "showcase"),
    ("examples/", "example"),
    ("dev/", "dev"),
    ("bench/", "bench"),
    ("formal/", "formal"),
    ("crates/", "crate-fixture"),
    ("tools/", "tool"),
)


def category(path):
    for prefix, name in CATEGORY_RULES:
        if path.startswith(prefix):
            if name == "core-command" and "/" in path[len(prefix):]:
                return "core-other"
            return name
    return "other"


def is_sweep_path(path):
    if not path.endswith(".xsh"):
        return False
    if not path.startswith(tuple(root + "/" for root in SWEEP_ROOTS)):
        return False
    if path.startswith("core/tests/"):
        if path.startswith("core/tests/data/"):
            return False
        if not posixpath.basename(path).startswith("test-"):
            return False
    return True


def sweep_paths(paths):
    return sorted(path for path in paths if is_sweep_path(path))


def is_core_check_path(path):
    return (path.endswith(".xsh") and path.startswith("core/")
            and not path.startswith("core/tests/"))


def core_check_paths(paths):
    return sorted(path for path in paths if is_core_check_path(path))


def native_root_for(path):
    for prefix in NATIVE_TEST_ROOT_PREFIXES:
        if path.startswith(prefix):
            return prefix.rstrip("/")
    return None


def sweep_case_id(path):
    suffix = path[:-4] if path.endswith(".xsh") else path
    return "xsh/" + suffix


def check_case_id(path):
    suffix = path[:-4] if path.endswith(".xsh") else path
    return "check/" + suffix


def named_rule_for(path):
    if path in SWEEP_WALL_CLOCK:
        return "wall-clock-line"
    if path in SWEEP_CONCURRENT_STDERR:
        return "concurrent-stderr"
    if path == BACKUP_SCRIPT:
        return "backup-tar-stderr"
    return None


# A sweep file's disposition. Only `sweep-safe` and
# `sweep-safe-native-top-level` cases are executed by the sweep runner.
def sweep_disposition(path):
    if path in SWEEP_UNMEASURED:
        return "sweep-unmeasured"
    if path.startswith(BPOZ_NATIVE_TEST_ROOTS):
        return "sweep-safe-native-top-level"
    return "sweep-safe"


# Primary disposition of a target .xsh file that is not a sweep or core-check
# case, or `None` when it is represented by a sweep/check case instead.
def excluded_disposition(path, is_native_test_file=False):
    if is_native_test_file:
        return "native-test-body"
    if path.startswith("core/tests/"):
        if path.startswith("core/tests/data/"):
            return "excluded-core-test-data-helper"
        return "excluded-core-test-helper"
    if path.startswith("tests/fixtures/"):
        return "excluded-test-fixture"
    if path.startswith("stdlib/"):
        return "excluded-stdlib-embedded"
    if path.startswith("showcase/"):
        return "excluded-showcase"
    if path.startswith("dev/"):
        return "excluded-dev-tool"
    if path.startswith("bench/"):
        return "excluded-bench"
    if path.startswith("formal/"):
        return "excluded-formal-corpus"
    if path.startswith("crates/"):
        return "excluded-crate-fixture"
    if path.startswith("tools/"):
        return "excluded-tool"
    if path.startswith("examples/"):
        return "excluded-example"
    return "excluded-other"


EXCLUSION_REASONS = {
    "native-test-body": "native test bodies are a separate denominator from the top-level script sweep; run by xsht test with isolated fixtures",
    "excluded-core-test-data-helper": "core/tests/data holds helper scripts that act when run; the sweep contract excludes them",
    "excluded-core-test-helper": "core/tests support module or fixture imported by native tests; not run standalone",
    "excluded-test-fixture": "fixture outside the sweep roots, imported or read by native tests or fixtures",
    "excluded-stdlib-embedded": "catalog-owned embedded stdlib implementation validated by the stdlib catalog gate, not a user program",
    "excluded-showcase": "showcase script acts on the host when run without arguments; not swept",
    "excluded-dev-tool": "development tooling acts on the host when run without arguments; not swept",
    "excluded-bench": "benchmark fixture or code-mode task; not a swept corpus",
    "excluded-formal-corpus": "formal/Lean corpus or host-trace data; separate denominator",
    "excluded-crate-fixture": "crate test fixture read by Rust-host integration tests",
    "excluded-tool": "repository tool script; not swept",
    "excluded-example": "example program; not swept",
    "excluded-other": "outside the swept, checked and native-test denominators",
}

USE_RE = re.compile(
    rb'(?:^[ \t]*|\br"""[ \t]*)(?:export[ \t]+)?use[ \t]+'
    rb'([A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*)*)',
    re.M,
)


class TargetTree:
    """The extracted frozen target source tree on disk, read-only."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise ValueError("target source tree %s is not a directory" % self.root)
        self.paths = set()
        self.symlinks = {}
        self.executables = set()
        self._bytes = {}
        for current, dirs, files in os.walk(self.root, followlinks=False):
            dirs.sort()
            files.sort()
            cur = Path(current)
            for name in dirs + files:
                path = cur / name
                rel = path.relative_to(self.root).as_posix()
                if path.is_symlink():
                    self.paths.add(rel)
                    self.symlinks[rel] = os.readlink(path)
                elif path.is_file():
                    self.paths.add(rel)
                    if os.access(str(path), os.X_OK) and os.stat(str(path)).st_mode & 0o111:
                        self.executables.add(rel)

    def xsh_paths(self):
        return sorted(path for path in self.paths if path.endswith(".xsh"))

    def read(self, rel):
        if rel not in self.paths:
            return None
        if rel not in self._bytes:
            if rel in self.symlinks:
                target = posixpath.normpath(
                    posixpath.join(posixpath.dirname(rel), self.symlinks[rel])
                )
                self._bytes[rel] = self.read(target)
            else:
                self._bytes[rel] = (self.root / rel).read_bytes()
        return self._bytes[rel]

    def mode(self, rel):
        if rel in self.symlinks:
            return "symlink", self.symlinks[rel]
        st = os.stat(str(self.root / rel))
        return "file", st.st_mode & 0o777

    def project(self, entry):
        """Nearest xsht-config.ini at or above entry and its module roots."""
        directory = posixpath.dirname(entry)
        while True:
            config = posixpath.join(directory, "xsht-config.ini") if directory else "xsht-config.ini"
            if config in self.paths:
                roots = module_path(self.read(config).decode("utf-8"))
                return config, [
                    posixpath.normpath(posixpath.join(directory or ".", root))
                    for root in (roots or (".",))
                ]
            if not directory:
                return None, []
            directory = posixpath.dirname(directory)

    def imports(self, path):
        data = self.read(path) or b""
        return tuple(
            match.group(1).decode().replace(".", "/") + ".xsh"
            for match in USE_RE.finditer(data)
        )

    def closure(self, entry):
        """User modules entry imports transitively, resolved beside the
        importer then through the project module roots."""
        config, roots = self.project(entry)
        staged = {}
        pending = [entry]
        while pending:
            importer = pending.pop()
            for relative in self.imports(importer):
                for base in [posixpath.dirname(importer), *roots]:
                    path = posixpath.normpath(posixpath.join(base, relative))
                    if path in self.paths:
                        if path != entry and path not in staged:
                            staged[path] = self.staged_record(path)
                            pending.append(path)
                            if path in self.symlinks:
                                linked = posixpath.normpath(
                                    posixpath.join(posixpath.dirname(path), self.symlinks[path])
                                )
                                if linked in self.paths and linked not in staged and linked != entry:
                                    staged[linked] = self.staged_record(linked)
                                    pending.append(linked)
                        break
        if staged and config is not None:
            staged[config] = self.staged_record(config)
        return staged

    def staged_record(self, rel):
        kind, value = self.mode(rel)
        return {"kind": kind, "mode": value, "data": self.read(rel) if kind == "file" else None}


def module_path(config):
    """module_path entries of the config's top section: one value, then
    indented continuation lines."""
    entries = []
    collecting = False
    for line in config.splitlines():
        if line.startswith("["):
            break
        if collecting and line[:1] in (" ", "\t") and line.strip() and not line.strip().startswith("#"):
            entries.append(line.strip())
            continue
        collecting = False
        key, separator, value = line.partition("=")
        if separator and key.strip() == "module_path":
            collecting = True
            if value.strip():
                entries.append(value.strip())
    return tuple(entries)


def stage_closure(workdir, entry, tree):
    """Stage entry's module closure the way the target resolves it: under its
    repository-relative path when it has modules, otherwise under its
    basename. Returns the staged relative paths."""
    closure = tree.closure(entry)
    if closure:
        files = dict(closure)
        files[entry] = tree.staged_record(entry)
        return _write_staged(workdir, files)
    return _write_staged(workdir, {posixpath.basename(entry): tree.staged_record(entry)})


def _write_staged(workdir, files):
    written = []
    for rel, rec in sorted(files.items()):
        dest = Path(workdir) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rec["kind"] == "symlink":
            if dest.exists() or dest.is_symlink():
                dest.unlink()
            os.symlink(rec["mode"], dest)
        else:
            dest.write_bytes(rec["data"])
            dest.chmod(rec["mode"])
        written.append(rel)
    return written
