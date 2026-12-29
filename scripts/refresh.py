#!/usr/bin/env python3
"""R10 rolling Blood refresh planner and verifier (TRF-41).

Offline tooling on top of the manual TRF-33 v0.0.22 promotion procedure:

  plan      record a plan receipt for an observed upstream candidate against the
            current locks/blood.json pin: exact source commit/tree (verified by
            Git tree hash), seed tag/archive metadata and deferred platforms,
            full Git diff inventory (local Git directory or extracted source
            tree; a missing local source fails closed), path-based drift classes,
            working-tree input digests (locks, provenance, scripts, bootstrap,
            build.xsh), the exact bootstrap closure inputs and the rollback
            pointer (current pin plus dev-store identity to preserve).
  verify    verify a post-promotion (no-op) plan receipt against the current
            working tree: input digests match, the current tree's dev-build
            identity entry (recomputed from the tree's inputs) is sealed and
            digest-verified, the TRF-33 promotion gate receipts are present and
            internally consistent against the preserved 486-protected baseline
            (oracles pass, two frontier runs agree, protected set preserved),
            the current 610-protected baseline ratchet receipts agree with the
            committed baseline and its frontier.tsv.gz, the rollback entry is
            still present and the inventory is digest-verified. Any mismatch
            fails closed.
  selftest  offline positive and negative controls against a fixture and the
            repository's promoted v0.0.22 state.

Scope: macOS arm64 (aarch64-apple-darwin) only. No network access, no implicit
downloads, no third-party scripts. JSON receipts and summaries never contain
absolute host paths.
"""

import argparse
import gzip
import hashlib
import json
import os
import platform
import plistlib
import re
import shutil
import signal
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

SCHEMA_PLAN = "transfusion.refresh.plan/v1"
SCHEMA_OBSERVATION = "transfusion.refresh.observation/v1"
SCHEMA_VERIFY = "transfusion.refresh.verify/v1"
SCHEMA_SELFTEST = "transfusion.refresh.selftest/v1"
SCOPE = "macos-arm64"
TARGET = "aarch64-apple-darwin"

ORACLE_SCHEMA = "transfusion.oracle.verify/v1"
RUN_SCHEMA = "transfusion.compat.frontier-run/v1"
BASELINE_SCHEMA = "transfusion.compat.frontier-baseline/v1"

DEFAULT_PLAN = "receipts/TRF-41/plan-v0.0.22.json"
DEFAULT_IDENTITY_RECORD = "receipts/TRF-33/promotion/dev-identity.tsv"
DEFAULT_PROMOTION_BASELINE = "receipts/frontier/baseline-protected-486.json"
DEFAULT_BASELINE_USED = "receipts/TRF-33/frontier-final2/baseline-used.json"
CURRENT_BASELINE_PATH = "apps/bxsh/compat/frontier/baseline.json"
DEFAULT_CURRENT_BASELINE = CURRENT_BASELINE_PATH
DEFAULT_PRESERVED_BASELINE = "receipts/frontier/baseline-protected-486.json"
DEFAULT_RATCHET_RUNS = [
    "receipts/frontier/run-37/run.json",
    "receipts/frontier/run-38/run.json",
]
STRICT_README_MARKER = "## Strict re-anchor"
REMANDED_IDS_LEDGER = "receipts/fail-closed/remanded-ids.tsv"
DEFAULT_ORACLES = [
    ("s1-promotion", "receipts/TRF-33/promotion/verify-s1.json"),
    ("x12a-promotion", "receipts/TRF-33/promotion/verify-x12a.json"),
    ("s1-final2", "receipts/TRF-33/oracle-final2/s1/verify.json"),
    ("x10-final2", "receipts/TRF-33/oracle-final2/x10/verify.json"),
    ("cpu-final2", "receipts/TRF-33/oracle-final2/cpu/verify.json"),
]
DEFAULT_FRONTIER_RUNS = [
    "receipts/TRF-33/frontier-final2/run-1/run.json",
    "receipts/TRF-33/frontier-final2/run-2/run.json",
]
DEFAULT_SUBSET_RECEIPT = "receipts/TRF-33/promotion/frontier-protected-subset.json"
DEFAULT_SUBSET_BASELINE = "receipts/TRF-33/promotion/frontier-protected-subset-baseline.json"
DEFAULT_LOGS = [
    ("bootstrap-check", "receipts/TRF-33/promotion/bootstrap-check.log"),
    ("dev-store-check", "receipts/TRF-33/promotion/dev-store-check.log"),
    ("dev-apps-build", "receipts/TRF-33/promotion/dev-apps-build.log"),
    ("binary-digests", "receipts/TRF-33/promotion/binary-digests.txt"),
    ("check-json", "receipts/TRF-33/promotion/check.json"),
    ("test-bxsh", "receipts/TRF-33/promotion/test-bxsh.json"),
]
LOG_RECORD_KEYS = [
    ("bootstrap-check", "bootstrap_check"),
    ("dev-store-check", "dev_store_check"),
    ("dev-apps-build", "dev_apps_build"),
    ("binary-digests", "binary_digests"),
    ("check-json", "check_json"),
    ("test-bxsh", "test_bxsh"),
]

EMBED_LIMIT = 200
IDENTITY_INPUT_ORDER = [
    "upstream/blood-tree",
    "provenance/blood-source.sha256",
    "provenance/blood-source.manifest.tsv",
    "provenance/blood-source.executable.txt",
    "locks/blood.json",
    "locks/toolchain.json",
    "bootstrap/buildlib-tasks",
    "bootstrap/buildlib-tasks.lock",
    "build.xsh",
    "scripts/bootstrap-chain.sh",
    "scripts/acquire-seed.sh",
    "scripts/macho-content.py",
    "scripts/bootstrap-macho.sh",
]
EXPECTED_KEYS = [
    "stage3_bytes",
    "stage3_sha256",
    "stage4_bytes",
    "stage4_sha256",
    "std_store_manifest_sha256",
    "std_store_sysroot_k2_bytes",
    "std_store_sysroot_k2_sha256",
]
SCRIPT_EXPECTED_NAMES = {
    "stage3_bytes": "stage3_bytes",
    "stage3_sha256": "stage3_sha256",
    "stage4_bytes": "stage4_bytes",
    "stage4_sha256": "stage4_sha256",
    "std_manifest_sha256": "std_store_manifest_sha256",
    "std_sysroot_bytes": "std_store_sysroot_k2_bytes",
    "std_sysroot_sha256": "std_store_sysroot_k2_sha256",
}
DEFERRED_STATUS = "deferred and unacquired under the macOS arm64 scope decision"
DEFERRED_TARGETS = {
    "linux-arm64": ("aarch64-unknown-linux-musl", "linux-arm64"),
    "linux-x86_64": ("x86_64-unknown-linux-musl", "linux-x86_64"),
}
NOTICE_RE = re.compile(
    r"(^|/)(LICENSE[^/]*|NOTICE[^/]*|COPYING[^/]*|THIRD-PARTY-NOTICES[^/]*|UNICODE-LICENSE[^/]*)$"
)
MANIFEST_NAMES = ("package.blood", "workspace.blood", "package.lock")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


class RefreshError(Exception):
    pass


class Interrupted(Exception):
    def __init__(self, signum):
        super().__init__("interrupted by signal %d" % signum)
        self.signum = signum


def _handle_signal(signum, frame):
    raise Interrupted(signum)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def blob_oid(data):
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def stream_digests(path):
    size = os.path.getsize(path)
    sha = hashlib.sha256()
    git = hashlib.sha1()
    git.update(b"blob %d\0" % size)
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha.update(chunk)
            git.update(chunk)
    return size, sha.hexdigest(), git.hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def pretty_json(value):
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def atomic_write_bytes(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(".%s.tmp.%d" % (path.name, os.getpid()))
    try:
        with open(temporary, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def write_json(path, value):
    atomic_write_bytes(path, pretty_json(value).encode("utf-8"))


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RefreshError("missing file: %s" % display_path(path))
    except (OSError, ValueError) as error:
        raise RefreshError("cannot read JSON %s: %s" % (display_path(path), error))


def display_path(path, root=None):
    path = Path(path)
    if root is not None:
        try:
            rel = path.resolve().relative_to(Path(root).resolve())
            return rel.as_posix()
        except ValueError:
            pass
    return "<EXTERNAL>/%s" % path.name


def sanitize_text(text, root=None):
    text = str(text)
    if root is not None:
        try:
            text = text.replace(str(Path(root).resolve()), "<ROOT>")
        except OSError:
            pass
    home = str(Path.home())
    if home and home in text:
        text = text.replace(home, "<HOME>")
    return text


def resolve_root(value):
    root = Path(value).resolve() if value else Path(__file__).resolve().parents[1]
    return root


def resolve_under(root, value):
    path = Path(value)
    return path if path.is_absolute() else (root / path)


def scan_tree(root):
    """Return (tree_sha1, files). files maps posix relative path to bytes/sha256/oid/mode.

    Git tree entries sort directories as name plus '/', matching Git's base_name_compare.
    """
    root = Path(root)
    if not root.is_dir() or root.is_symlink():
        raise RefreshError("source directory is missing or a symlink: %s" % root.name)
    files = {}

    def walk(rel):
        base = root / rel if rel else root
        entries = []
        for entry in sorted(os.scandir(base), key=lambda item: os.fsencode(item.name)):
            name = entry.name
            if rel == "" and name == ".git":
                continue
            relpath = name if rel == "" else rel + "/" + name
            if entry.is_symlink():
                target = os.readlink(entry.path)
                data = os.fsencode(target)
                oid = blob_oid(data)
                files[relpath] = {"bytes": len(data), "sha256": sha256_bytes(data),
                                  "oid": oid, "mode": "120000"}
                entries.append((name.encode("utf-8"), "120000", name, oid))
            elif entry.is_dir(follow_symlinks=False):
                if os.path.lexists(os.path.join(entry.path, ".git")):
                    raise RefreshError("nested Git metadata under %s; extract a Git archive source tree"
                                       % relpath)
                sub = walk(relpath)
                if sub is not None:
                    entries.append((name.encode("utf-8") + b"/", "40000", name, sub))
            elif entry.is_file(follow_symlinks=False):
                size, sha, oid = stream_digests(entry.path)
                mode = "100755" if (entry.stat(follow_symlinks=False).st_mode & 0o111) else "100644"
                files[relpath] = {"bytes": size, "sha256": sha, "oid": oid, "mode": mode}
                entries.append((name.encode("utf-8"), mode, name, oid))
            else:
                raise RefreshError("unsupported special file in source tree: %s" % relpath)
        if not entries:
            return None
        entries.sort(key=lambda item: item[0])
        body = b"".join(
            ("%s %s" % (mode, name)).encode("utf-8") + b"\0" + bytes.fromhex(oid)
            for _, mode, name, oid in entries
        )
        tree = hashlib.sha1()
        tree.update(b"tree %d\0" % len(body))
        tree.update(body)
        return tree.hexdigest()

    tree_oid = walk("")
    if tree_oid is None:
        raise RefreshError("source tree is empty")
    return tree_oid, files


def is_regular(path):
    return path.is_file() and not path.is_symlink()


def read_mode_nonwritable(path):
    mode = stat.S_IMODE(os.lstat(path).st_mode)
    return (mode & 0o222) == 0


def walk_input_root(root, name):
    base = Path(root) / name
    if not base.is_dir() or base.is_symlink():
        raise RefreshError("input root is missing or a symlink: %s" % name)
    records = []
    for current, dirs, files in os.walk(base):
        dirs.sort()
        files.sort()
        current_path = Path(current)
        for directory in dirs:
            child = current_path / directory
            if child.is_symlink():
                raise RefreshError("symlink in input tree: %s" % display_path(child, root))
        for filename in files:
            child = current_path / filename
            if child.is_symlink() or not child.is_file():
                raise RefreshError("non-regular file in input tree: %s" % display_path(child, root))
            rel = child.relative_to(root).as_posix()
            records.append({"path": rel, "bytes": child.stat().st_size, "sha256": sha256_file(child)})
    records.sort(key=lambda item: item["path"])
    return records


def collect_inputs(root):
    root = Path(root)
    build_xsh = root / "build.xsh"
    if not is_regular(build_xsh):
        raise RefreshError("build.xsh is missing or a symlink")
    roots = {
        "locks": walk_input_root(root, "locks"),
        "provenance": walk_input_root(root, "provenance"),
        "scripts": walk_input_root(root, "scripts"),
        "bootstrap": walk_input_root(root, "bootstrap"),
        "build.xsh": {"path": "build.xsh", "bytes": build_xsh.stat().st_size,
                      "sha256": sha256_file(build_xsh)},
    }
    all_files = []
    for name in ("locks", "provenance", "scripts", "bootstrap"):
        all_files.extend(roots[name])
    all_files.append(roots["build.xsh"])
    lines = sorted("%s\t%d\t%s\n" % (item["path"], item["bytes"], item["sha256"]) for item in all_files)
    return {
        "roots": roots,
        "file_count": len(all_files),
        "digest": sha256_bytes("".join(lines).encode("utf-8")),
    }


def parse_identity_record(text):
    record = {"schema": None, "host": None, "host_cc": None, "host_sdk": None, "inputs": {},
              "expected": {}, "probe": None}
    for line in text.splitlines():
        if not line:
            continue
        parts = line.split("\t")
        if parts[0] == "devbuild-identity-schema" and len(parts) == 2:
            record["schema"] = parts[1]
        elif parts[0] == "host" and len(parts) == 2:
            record["host"] = parts[1]
        elif parts[0] == "host_cc" and len(parts) == 2:
            record["host_cc"] = parts[1]
        elif parts[0] == "host_sdk" and len(parts) == 2:
            record["host_sdk"] = parts[1]
        elif parts[0] == "input" and len(parts) == 3:
            record["inputs"][parts[1]] = parts[2]
        elif parts[0] == "expected" and len(parts) == 3:
            record["expected"][parts[1]] = parts[2]
        elif parts[0] == "probe" and len(parts) == 3:
            record["probe"] = [parts[1], parts[2]]
        else:
            raise RefreshError("unexpected identity record line: %r" % line[:80])
    return record


def script_expected_digests(root):
    path = Path(root) / "scripts/bootstrap-chain.sh"
    if not is_regular(path):
        raise RefreshError("scripts/bootstrap-chain.sh is missing or a symlink")
    text = path.read_text(encoding="utf-8")
    found = {}
    for match in re.finditer(r"^(dev_expected_[A-Za-z0-9_]+)=(\S+)$", text, re.MULTILINE):
        found[match.group(1)] = match.group(2)
    expected = {}
    for script_key, canonical_key in SCRIPT_EXPECTED_NAMES.items():
        value = found.get("dev_expected_" + script_key)
        if value is None:
            raise RefreshError("scripts/bootstrap-chain.sh lacks dev_expected_%s" % script_key)
        if canonical_key.endswith("_bytes"):
            if not value.isdigit():
                raise RefreshError("scripts/bootstrap-chain.sh dev_expected_%s is not bytes" % script_key)
            expected[canonical_key] = int(value)
        else:
            if not HEX64_RE.match(value):
                raise RefreshError("scripts/bootstrap-chain.sh dev_expected_%s is not sha256" % script_key)
            expected[canonical_key] = value
    return expected


def expected_as_strings(expected):
    return {key: str(expected[key]) for key in EXPECTED_KEYS}


def identity_source_tree_digest(root):
    base = Path(root) / "upstream/blood"
    if not base.is_dir() or base.is_symlink():
        return "absent"
    hashed = []
    executable = []
    for current, dirs, files in os.walk(base):
        dirs.sort()
        files.sort()
        for name in files:
            path = Path(current) / name
            rel = path.relative_to(base).as_posix()
            if path.is_symlink() or not path.is_file():
                raise RefreshError("unsupported entry in upstream/blood: %s" % rel)
            hashed.append(("./" + rel, sha256_file(path)))
            if path.stat().st_mode & 0o111:
                executable.append("./" + rel)
    hashed.sort(key=lambda item: item[0])
    executable.sort()
    lines = ["%s  %s\n" % (digest, name) for name, digest in hashed]
    lines.append("--executable--\n")
    lines.extend(name + "\n" for name in executable)
    return sha256_bytes("".join(lines).encode("utf-8"))


def host_clang_line():
    try:
        proc = subprocess.run(["/usr/bin/clang", "--version"], stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL)
    except OSError:
        return ""
    if proc.returncode != 0:
        return ""
    lines = proc.stdout.decode("utf-8", "replace").splitlines()
    return lines[0] if lines else ""


def host_sdk_line():
    sdkroot = os.environ.get("SDKROOT", "")
    if sdkroot:
        if not os.path.isdir(sdkroot):
            raise RefreshError("host_sdk: SDKROOT is not a directory: %s" % sdkroot)
        sdk = sdkroot
    else:
        try:
            proc = subprocess.run(["/usr/bin/clang", "-###", "-c", "-x", "c", "/dev/null"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except OSError as error:
            raise RefreshError("host_sdk: cannot run /usr/bin/clang: %s" % error)
        match = re.search(r'"-isysroot" "([^"]+)"', proc.stderr.decode("utf-8", "replace"))
        if proc.returncode != 0 or match is None:
            raise RefreshError("host_sdk: cannot resolve the default SDK from /usr/bin/clang")
        sdk = match.group(1)
    if not os.path.isdir(sdk):
        raise RefreshError("host_sdk: SDK path is not a directory: %s" % sdk)
    sdk = os.path.realpath(sdk)
    plist_path = Path(sdk) / "SDKSettings.plist"
    if not plist_path.is_file():
        raise RefreshError("host_sdk: missing SDKSettings.plist under %s" % sdk)
    try:
        with open(plist_path, "rb") as handle:
            settings = plistlib.load(handle)
    except Exception as error:
        raise RefreshError("host_sdk: cannot read %s: %s" % (plist_path, error))
    version = settings.get("Version")
    build = settings.get("ProductBuildVersion")
    if not isinstance(version, str) or not version:
        raise RefreshError("host_sdk: SDKSettings.plist lacks Version")
    if build is None:
        build = version
    elif not isinstance(build, str) or not build:
        raise RefreshError("host_sdk: SDKSettings.plist has invalid ProductBuildVersion")
    lib_dir = Path(sdk) / "usr/lib"
    if not lib_dir.is_dir():
        raise RefreshError("host_sdk: missing usr/lib under %s" % sdk)
    entries = []
    for current, dirs, files in os.walk(lib_dir):
        dirs.sort()
        files.sort()
        for name in files:
            if not name.endswith(".tbd"):
                continue
            path = Path(current) / name
            if path.is_symlink() or not path.is_file():
                continue
            entries.append((path.relative_to(sdk).as_posix(), sha256_file(path)))
    if not entries:
        raise RefreshError("host_sdk: no *.tbd files under %s" % lib_dir)
    entries.sort(key=lambda item: item[0])
    manifest = "".join("%s  %s\n" % (digest, rel) for rel, digest in entries)
    tbd_digest = sha256_bytes(manifest.encode("utf-8"))
    value = "version=%s;build=%s;plist=%s;tbd=%d:%s;path=%s" % (
        version, build, sha256_file(plist_path), len(entries), tbd_digest, sdk)
    if "\t" in value or "\n" in value:
        raise RefreshError("host_sdk: unexpected control character in SDK identity")
    return value


def compute_dev_identity(root, expected):
    """Replicate scripts/bootstrap-chain.sh dev_identity_compute offline."""
    if sys.platform != "darwin" or platform.machine() != "arm64":
        raise RefreshError("dev-build identity is defined on macOS arm64 only")
    lines = [
        "devbuild-identity-schema\t1",
        "host\t%s/%s" % (os.uname().sysname, os.uname().machine),
        "host_cc\t%s" % host_clang_line(),
        "host_sdk\t%s" % host_sdk_line(),
    ]
    tree_digest = identity_source_tree_digest(root)
    lines.append("input\tupstream/blood-tree\t%s" % tree_digest)
    for rel in IDENTITY_INPUT_ORDER[1:]:
        path = Path(root) / rel
        if is_regular(path):
            value = sha256_file(path)
        else:
            value = "absent"
        lines.append("input\t%s\t%s" % (rel, value))
    for key in EXPECTED_KEYS:
        lines.append("expected\t%s\t%s" % (key, expected[key]))
    lines.append("probe\ttransfusion-dev-identity-probe\tabsent")
    text = "\n".join(lines) + "\n"
    return sha256_bytes(text.encode("utf-8")), text, tree_digest


def load_lock(root):
    lock = read_json(Path(root) / "locks/blood.json")
    required = ["schema", "target", "source", "tag", "archive_name", "archive_size", "archive_sha256",
                "seed_manifest", "seed_manifest_macos_arm64_sha256", "deferred", "bootstrap"]
    for key in required:
        if key not in lock:
            raise RefreshError("locks/blood.json lacks %s" % key)
    source = lock["source"]
    for key in ("repository", "commit", "tree"):
        if key not in source:
            raise RefreshError("locks/blood.json source lacks %s" % key)
    if lock.get("target") != TARGET:
        raise RefreshError("locks/blood.json target is not %s" % TARGET)
    if not HEX40_RE.match(source["commit"]) or not HEX40_RE.match(source["tree"]):
        raise RefreshError("locks/blood.json source commit/tree is not a 40-hex Git id")
    if not isinstance(lock["archive_size"], int):
        raise RefreshError("locks/blood.json archive_size is not an integer")
    if not HEX64_RE.match(lock["archive_sha256"]):
        raise RefreshError("locks/blood.json archive_sha256 is not sha256")
    if not HEX64_RE.match(lock["seed_manifest_macos_arm64_sha256"]):
        raise RefreshError("locks/blood.json seed_manifest_macos_arm64_sha256 is not sha256")
    return lock


def load_provenance_source(root):
    data = read_json(Path(root) / "provenance/blood-source.json")
    for key in ("schema", "target", "source", "inventory", "notice_files", "records"):
        if key not in data:
            raise RefreshError("provenance/blood-source.json lacks %s" % key)
    return data


def load_provenance_closure(root):
    data = read_json(Path(root) / "provenance/blood-bootstrap-closure.json")
    for key in ("schema", "source_commit", "source_tree", "closure", "matches_manifest", "records"):
        if key not in data:
            raise RefreshError("provenance/blood-bootstrap-closure.json lacks %s" % key)
    return data


def parse_seed_manifest_bytes(data):
    try:
        manifest = json.loads(data.decode("utf-8"))
    except ValueError as error:
        raise RefreshError("candidate seed manifest is not JSON: %s" % error)
    tag = manifest.get("tag")
    shas = manifest.get("sha256")
    if not isinstance(tag, str) or not isinstance(shas, dict):
        raise RefreshError("candidate seed manifest lacks tag/sha256")
    for key, value in shas.items():
        if not HEX64_RE.match(str(value)):
            raise RefreshError("candidate seed manifest sha256[%s] is not sha256" % key)
    return {"tag": tag, "sha256": shas}


def version_from_tag(tag):
    return tag[1:] if tag.startswith("v") else tag


def deferred_from_manifest(tag, shas):
    entries = []
    version = version_from_tag(tag)
    for key in sorted(shas):
        if key == "macos-arm64":
            continue
        if key not in DEFERRED_TARGETS:
            continue
        target, asset = DEFERRED_TARGETS[key]
        entries.append({
            "target": target,
            "tag": tag,
            "archive_name": "blood-%s-%s.tar.gz" % (version, asset),
            "archive_sha256": shas[key],
            "status": DEFERRED_STATUS,
        })
    entries.sort(key=lambda item: item["target"])
    return entries


def compare_deferred(locked, derived):
    def normalize(items):
        rows = [
            {
                "target": item.get("target"),
                "tag": item.get("tag"),
                "archive_name": item.get("archive_name"),
                "archive_sha256": item.get("archive_sha256"),
            }
            for item in items
        ]
        rows.sort(key=lambda item: str(item.get("target")))
        return rows

    return normalize(locked) == normalize(derived)


def parse_members_manifest(text):
    closure = []
    for line in text.splitlines():
        item = line.strip()
        if not item or item.startswith("#"):
            continue
        closure.append(item)
    if not closure:
        raise RefreshError("bootstrap members manifest is empty")
    return closure


def closure_files(files, closure):
    prefixes = tuple(item.rstrip("/") + "/" for item in closure)
    selected = {}
    for path, info in files.items():
        if path in closure or path.startswith(prefixes):
            selected[path] = info
    return selected


def closure_summary(files, closure):
    selected = closure_files(files, closure)
    lines = sorted("%s\t%s\n" % (path, selected[path]["oid"]) for path in selected)
    per_dir = {}
    for item in closure:
        prefix = item.rstrip("/") + "/"
        count = sum(1 for path in selected if path == item or path.startswith(prefix))
        per_dir[item] = count
    return {
        "packages": list(closure),
        "files": len(selected),
        "per_package_files": per_dir,
        "closure_digest": sha256_bytes("".join(lines).encode("utf-8")),
    }


def git_run(git_dir, args, binary=False):
    command = ["git", "-C", str(git_dir)] + list(args)
    try:
        proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as error:
        raise RefreshError("cannot run git: %s" % error)
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise RefreshError("git %s failed: %s" % (" ".join(args[:2]), message[-1] if message else "rc=%d" % proc.returncode))
    return proc.stdout if binary else proc.stdout.decode("utf-8")


def git_tree_of(git_dir, commit):
    out = git_run(git_dir, ["rev-parse", "--verify", "%s^{tree}" % commit]).strip()
    if not HEX40_RE.match(out):
        raise RefreshError("git rev-parse %s^{tree} did not return a tree id" % commit)
    return out


def git_require_commit(git_dir, commit):
    proc = subprocess.run(["git", "-C", str(git_dir), "cat-file", "-e", "%s^{commit}" % commit],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RefreshError("local Git directory does not contain commit %s" % commit)


def git_show(git_dir, commit, path):
    return git_run(git_dir, ["cat-file", "blob", "%s:%s" % (commit, path)], binary=True)


def git_ls_tree_files(git_dir, commit):
    raw = git_run(git_dir, ["ls-tree", "-r", "-z", commit], binary=True)
    files = {}
    for record in raw.split(b"\0"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        mode, kind, oid = meta.decode("utf-8").split(" ")
        rel = path.decode("utf-8")
        files[rel] = {"mode": mode, "oid": oid}
    return files


def parse_git_name_status(raw):
    tokens = raw.split(b"\0")
    entries = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not token:
            index += 1
            continue
        status = token.decode("utf-8")
        index += 1
        if status[:1] in ("R", "C"):
            old = tokens[index].decode("utf-8")
            new = tokens[index + 1].decode("utf-8")
            index += 2
            entries.append({"status": status, "old_path": old, "new_path": new})
        else:
            path = tokens[index].decode("utf-8")
            index += 1
            entries.append({"status": status, "old_path": path, "new_path": path})
    entries.sort(key=lambda item: (item["new_path"], item["old_path"], item["status"]))
    return entries


def diff_from_trees(current_files, candidate_files):
    removed = sorted(path for path in current_files if path not in candidate_files)
    added = sorted(path for path in candidate_files if path not in current_files)
    entries = []
    removed_left = set(removed)
    added_left = set(added)
    by_key = {}
    for path in removed:
        info = current_files[path]
        by_key.setdefault((info["sha256"], info["mode"]), {"old": [], "new": []})["old"].append(path)
    for path in added:
        info = candidate_files[path]
        by_key.setdefault((info["sha256"], info["mode"]), {"old": [], "new": []})["new"].append(path)
    for key in sorted(by_key):
        group = by_key[key]
        if len(group["old"]) == 1 and len(group["new"]) == 1:
            old = group["old"][0]
            new = group["new"][0]
            entries.append({"status": "R100", "old_path": old, "new_path": new})
            removed_left.discard(old)
            added_left.discard(new)
    common = sorted(set(current_files) & set(candidate_files))
    for path in common:
        if current_files[path]["sha256"] != candidate_files[path]["sha256"] or \
                current_files[path]["mode"] != candidate_files[path]["mode"]:
            entries.append({"status": "M", "old_path": path, "new_path": path})
    for path in sorted(removed_left):
        entries.append({"status": "D", "old_path": path, "new_path": path})
    for path in sorted(added_left):
        entries.append({"status": "A", "old_path": path, "new_path": path})
    entries.sort(key=lambda item: (item["new_path"], item["old_path"], item["status"]))
    return entries


def diff_counts(entries):
    counts = {"changed_paths": len(entries), "added": 0, "modified": 0, "removed": 0,
              "renamed": 0, "type_changed": 0, "copied": 0}
    mapping = {"A": "added", "M": "modified", "D": "removed", "R": "renamed",
               "T": "type_changed", "C": "copied"}
    for entry in entries:
        key = mapping.get(entry["status"][:1])
        if key:
            counts[key] += 1
    return counts


def top_level_counts(entries):
    result = {name: {} for name in ("added", "modified", "removed", "renamed", "type_changed", "copied")}
    mapping = {"A": "added", "M": "modified", "D": "removed", "R": "renamed",
               "T": "type_changed", "C": "copied"}
    counters = {name: Counter() for name in result}
    for entry in entries:
        bucket = mapping.get(entry["status"][:1])
        if not bucket:
            continue
        path = entry["old_path"] if entry["status"][:1] in ("D", "R") else entry["new_path"]
        top = path.split("/", 1)[0] if "/" in path else "."
        counters[bucket][top] += 1
    for name in result:
        result[name] = {key: counters[name][key] for key in sorted(counters[name])}
    return result


def tokens_of(path):
    base = path.rsplit("/", 1)[-1].lower()
    return set(token for token in re.split(r"[^a-z0-9]+", base) if token)


def is_package_path(path):
    return path.rsplit("/", 1)[-1] in MANIFEST_NAMES


def is_abi_path(path):
    base = path.rsplit("/", 1)[-1].lower()
    if path.startswith(("compiler/llvm/runtime/", "pkg/abi/", "std/ffi/", "compiler/link/")):
        return True
    if "abi" in base or "ffi" in base:
        return True
    return base in ("bind_spec.blood", "link_policy.blood", "frame_layout.blood",
                    "frame_layout_tests.blood", "layout.blood", "layout_pr1_tests.blood",
                    "layout_union_plain_tests.blood", "export.blood", "export_tests.blood",
                    "cabi.blood", "cabi_tests.blood", "c_ffi.blood")


def is_ownership_path(path):
    if path.startswith("compiler/own/"):
        return True
    base = path.rsplit("/", 1)[-1].lower()
    tokens = tokens_of(path)
    if tokens & {"own", "owner", "owners", "owned", "ownership"}:
        return True
    return "ownership" in base or "owner" in base


def is_effect_path(path):
    base = path.rsplit("/", 1)[-1].lower()
    return "effect" in base or "effects" in tokens_of(path)


def is_syntax_path(path):
    base = path.rsplit("/", 1)[-1].lower()
    if path.startswith(("compiler/syntax/", "compiler/ingest/", "editors/")):
        return True
    if "syntax" in base:
        return True
    return bool(tokens_of(path) & {"parse", "parser", "lexer", "grammar", "ast"})


def is_guide_path(path):
    if path.startswith(("docs/", "skills/", "site/", "examples/")):
        return True
    return path in ("README.md", "README.zh.md", "README.zht.md", "AGENTS.md",
                    "CODE_OF_CONDUCT.md")


def is_build_path(path):
    if path.startswith((".github/", "tools/", "releases/", "bench/")):
        return True
    return path == "Makefile"


def is_target_path(path):
    low = path.lower()
    base = low.rsplit("/", 1)[-1]
    if path.startswith(("compiler/dev_arm64/", "compiler/dev_x64/", "tools/verify/windows-abi/")):
        return True
    if "target" in base or "platform" in base:
        return True
    for word in ("windows", "linux", "darwin", "macos", "alpine", "almalinux"):
        if word in low:
            return True
    return base.startswith("win-")


def is_test_path(path):
    base = path.rsplit("/", 1)[-1].lower()
    if base.endswith("_tests.blood") or base.endswith("_test.blood"):
        return True
    parts = [part.lower() for part in path.split("/")[:-1]]
    return "tests" in parts or "test" in parts


DRIFT_PREDICATES = {
    "package": is_package_path,
    "abi": is_abi_path,
    "ownership": is_ownership_path,
    "effect": is_effect_path,
    "syntax": is_syntax_path,
    "guide": is_guide_path,
    "build": is_build_path,
    "target": is_target_path,
}


def affected_paths(entry):
    if entry["status"][:1] in ("R", "C"):
        return [entry["old_path"], entry["new_path"]]
    return [entry["new_path"]]


def artifact_line(entry):
    return "%s\t%s\t%s" % (entry["status"], entry["old_path"], entry["new_path"])


def write_inventory(path, entries):
    lines = ["status\told_path\tnew_path\n"] + [artifact_line(entry) + "\n" for entry in entries]
    data = "".join(lines).encode("utf-8")
    atomic_write_bytes(path, data)
    return {"sha256": sha256_bytes(data), "bytes": len(data), "entries": len(entries)}


def write_class_artifact(path, entries):
    lines = ["status\told_path\tnew_path\n"] + [artifact_line(entry) + "\n" for entry in entries]
    data = "".join(lines).encode("utf-8")
    atomic_write_bytes(path, data)
    return {"sha256": sha256_bytes(data), "bytes": len(data), "entries": len(entries)}


def classify_drift(entries, inventory_path, root):
    classes = {}
    for name, predicate in DRIFT_PREDICATES.items():
        matched = [entry for entry in entries if any(predicate(path) for path in affected_paths(entry))]
        record = {"count": len(matched)}
        if len(matched) <= EMBED_LIMIT:
            record["files"] = [artifact_line(entry) for entry in matched]
        else:
            artifact_path = Path(str(inventory_path) + ".drift-" + name + ".tsv")
            info = write_class_artifact(artifact_path, matched)
            info["path"] = display_path(artifact_path, root)
            record["files"] = None
            record["artifact"] = info
        classes[name] = record
    tests = [entry for entry in entries if any(is_test_path(path) for path in affected_paths(entry))]
    by_status = {name: [] for name in ("added", "removed", "renamed", "modified", "type_changed", "copied")}
    mapping = {"A": "added", "D": "removed", "R": "renamed", "M": "modified",
               "T": "type_changed", "C": "copied"}
    for entry in tests:
        bucket = mapping.get(entry["status"][:1])
        if bucket:
            by_status[bucket].append(entry["new_path"] if bucket not in ("removed", "renamed") else
                                     ("%s -> %s" % (entry["old_path"], entry["new_path"])
                                      if bucket == "renamed" else entry["old_path"]))
    for name in by_status:
        by_status[name].sort()
    test_record = {"count": len(tests), "by_status": {name: len(items) for name, items in by_status.items()}}
    if len(tests) <= EMBED_LIMIT:
        test_record["paths"] = by_status
    else:
        artifact_path = Path(str(inventory_path) + ".drift-test-inventory.tsv")
        info = write_class_artifact(artifact_path, tests)
        info["path"] = display_path(artifact_path, root)
        test_record["paths"] = None
        test_record["artifact"] = info
    classes["test-inventory"] = test_record
    return classes


def notice_record(root, entries, provenance, current_files, candidate_lookup):
    tracked = []
    changed = False
    baseline_notices = provenance.get("notice_files", [])
    baseline_paths = [item["path"] for item in baseline_notices]
    for item in baseline_notices:
        path = item["path"]
        current = current_files.get(path)
        candidate = candidate_lookup(path)
        if current is None:
            raise RefreshError("current snapshot lacks tracked notice file %s" % path)
        if candidate is None:
            status = "removed"
            cand_info = None
            changed = True
        elif candidate["sha256"] == current["sha256"]:
            status = "unchanged"
            cand_info = {"bytes": candidate["bytes"], "sha256": candidate["sha256"]}
        else:
            status = "modified"
            cand_info = {"bytes": candidate["bytes"], "sha256": candidate["sha256"]}
            changed = True
        tracked.append({
            "path": path,
            "current": {"bytes": current["bytes"], "sha256": current["sha256"]},
            "candidate": cand_info,
            "status": status,
        })
    other = []
    for entry in entries:
        for path in affected_paths(entry):
            if NOTICE_RE.search(path) and path not in baseline_paths:
                other.append(path)
    other = sorted(set(other))
    if other:
        changed = True
    return {"changed": changed, "tracked": tracked, "other_notice_paths": other}


def parse_git_status_entries(git_dir, old_commit, new_commit):
    raw = git_run(git_dir, ["-c", "core.quotepath=false", "diff", "--name-status", "-M", "-z",
                            old_commit, new_commit], binary=True)
    return parse_git_name_status(raw)


def candidate_lookup_from_git(git_dir, commit, path):
    proc = subprocess.run(["git", "-C", str(git_dir), "cat-file", "-e", "%s:%s" % (commit, path)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        return None
    data = git_show(git_dir, commit, path)
    return {"bytes": len(data), "sha256": sha256_bytes(data)}


def candidate_lookup_from_files(files, path):
    info = files.get(path)
    if info is None:
        return None
    return {"bytes": info["bytes"], "sha256": info["sha256"]}


def resolve_plan_args(args, root, lock):
    observation = None
    if args.observation:
        observation = read_json(resolve_under(root, args.observation))
        if observation.get("schema") not in (None, SCHEMA_OBSERVATION):
            raise RefreshError("observation schema is not %s" % SCHEMA_OBSERVATION)
    candidate_commit = args.candidate_commit or (observation or {}).get("candidate", {}).get("commit")
    candidate_tree = args.candidate_tree or (observation or {}).get("candidate", {}).get("tree")
    candidate_ref = args.candidate_ref or (observation or {}).get("candidate", {}).get("ref")
    seed_obs = (observation or {}).get("seed", {}) or {}
    tag = args.seed_tag or seed_obs.get("tag")
    archive_name = args.archive_name or seed_obs.get("archive_name")
    archive_size = args.archive_size if args.archive_size is not None else seed_obs.get("archive_size")
    archive_sha256 = args.archive_sha256 or seed_obs.get("archive_sha256")
    if candidate_commit is None:
        candidate_commit = lock["source"]["commit"]
        if candidate_ref is None:
            candidate_ref = lock["tag"]
    if not HEX40_RE.match(candidate_commit):
        raise RefreshError("candidate commit must be a 40-hex Git id")
    if candidate_tree is not None and not HEX40_RE.match(candidate_tree):
        raise RefreshError("candidate tree must be a 40-hex Git id")
    return {
        "commit": candidate_commit,
        "tree": candidate_tree,
        "ref": candidate_ref,
        "tag": tag,
        "archive_name": archive_name,
        "archive_size": archive_size,
        "archive_sha256": archive_sha256,
        "observation": observation,
    }


def build_plan(args):
    root = resolve_root(args.root)
    lock = load_lock(root)
    provenance_source = load_provenance_source(root)
    provenance_closure = load_provenance_closure(root)
    expected = script_expected_digests(root)
    inputs = collect_inputs(root)
    current_tree_oid, current_files = scan_tree(root / "upstream/blood")
    if current_tree_oid != lock["source"]["tree"]:
        raise RefreshError("upstream/blood Git tree %s does not match locks/blood.json tree %s"
                           % (current_tree_oid, lock["source"]["tree"]))
    if provenance_source["source"].get("commit") != lock["source"]["commit"] or \
            provenance_source["source"].get("tree") != lock["source"]["tree"]:
        raise RefreshError("provenance/blood-source.json source identity does not match locks/blood.json")
    if provenance_source["inventory"].get("files") != len(current_files):
        raise RefreshError("upstream/blood file count %d does not match provenance inventory %s"
                           % (len(current_files), provenance_source["inventory"].get("files")))
    if provenance_source["inventory"].get("matched_pinned_tree") is not True:
        raise RefreshError("provenance/blood-source.json matched_pinned_tree is not true")
    for name, record in sorted(provenance_source.get("records", {}).items()):
        if name == "notices":
            continue
        path = record.get("path")
        digest = record.get("sha256")
        if not path or not digest:
            continue
        target = root / path
        if not is_regular(target) or sha256_file(target) != digest:
            raise RefreshError("provenance record %s (%s) does not match the working tree" % (name, path))
    for name, record in sorted(provenance_closure.get("records", {}).items()):
        path = record.get("path")
        digest = record.get("sha256")
        if not path or not digest:
            continue
        target = root / path
        if not is_regular(target) or sha256_file(target) != digest:
            raise RefreshError("bootstrap closure record %s (%s) does not match the working tree"
                               % (name, path))

    manifest_path = root / "upstream/blood/tools/bootstrap-members.txt"
    if not is_regular(manifest_path):
        raise RefreshError("upstream/blood/tools/bootstrap-members.txt is missing or a symlink")
    current_manifest_text = manifest_path.read_text(encoding="utf-8")
    current_closure_list = parse_members_manifest(current_manifest_text)
    if provenance_closure.get("closure") != current_closure_list:
        raise RefreshError("bootstrap members manifest does not match provenance closure")
    if provenance_closure.get("matches_manifest") is not True:
        raise RefreshError("provenance bootstrap closure matches_manifest is not true")
    if provenance_closure.get("source_commit") != lock["source"]["commit"] or \
            provenance_closure.get("source_tree") != lock["source"]["tree"]:
        raise RefreshError("provenance bootstrap closure source identity does not match locks/blood.json")
    current_closure = closure_summary(current_files, current_closure_list)
    current_closure["manifest_sha256"] = sha256_bytes(current_manifest_text.encode("utf-8"))
    current_closure["manifest_packages"] = current_closure_list
    tools_current = {}
    for tool in ("tools/stage-bootstrap-ws.sh", "tools/k2-stage2.sh"):
        info = current_files.get(tool)
        if info is None:
            raise RefreshError("upstream/blood lacks bootstrap tool %s" % tool)
        tools_current[tool] = info["sha256"]
    current_closure["tools"] = tools_current

    resolved = resolve_plan_args(args, root, lock)
    commit = resolved["commit"]
    same_pin = commit == lock["source"]["commit"]
    git_dir = resolve_under(root, args.candidate_git) if args.candidate_git else None
    source_dir = resolve_under(root, args.candidate_source) if args.candidate_source else None
    if git_dir is not None and source_dir is not None:
        raise RefreshError("pass only one of --candidate-git or --candidate-source")
    if git_dir is not None:
        git_dir = git_dir.resolve()
        if not git_dir.is_dir():
            raise RefreshError("--candidate-git directory is missing: %s" % display_path(git_dir, root))
    if source_dir is not None:
        source_dir = source_dir.resolve()
        if not source_dir.is_dir():
            raise RefreshError("--candidate-source directory is missing: %s" % display_path(source_dir, root))
    if not same_pin and git_dir is None and source_dir is None:
        raise RefreshError(
            "fail closed: candidate %s differs from the current lock pin and no local --candidate-git "
            "directory or extracted --candidate-source tree was provided; the capped GitHub API file "
            "list is not a full Git diff inventory" % commit)

    if same_pin:
        if resolved["tree"] is not None and resolved["tree"] != lock["source"]["tree"]:
            raise RefreshError("same-pin candidate tree %s does not match lock tree %s"
                               % (resolved["tree"], lock["source"]["tree"]))
        candidate_tree = lock["source"]["tree"]
        if git_dir is not None:
            git_require_commit(git_dir, lock["source"]["commit"])
            if git_tree_of(git_dir, lock["source"]["commit"]) != lock["source"]["tree"]:
                raise RefreshError("local Git directory tree for the lock pin does not match locks/blood.json")
        if source_dir is not None:
            tree_check, _ = scan_tree(source_dir)
            if tree_check != lock["source"]["tree"]:
                raise RefreshError("same-pin --candidate-source tree %s does not match lock tree %s"
                                   % (tree_check, lock["source"]["tree"]))
        seed_manifest_data = (root / "upstream/blood" / lock["seed_manifest"]).read_bytes() \
            if is_regular(root / "upstream/blood" / lock["seed_manifest"]) else None
        if seed_manifest_data is None:
            raise RefreshError("upstream/blood lacks %s" % lock["seed_manifest"])
        candidate_seed_manifest = parse_seed_manifest_bytes(seed_manifest_data)
        if candidate_seed_manifest["tag"] != lock["tag"]:
            raise RefreshError("upstream seed manifest tag %s does not match lock tag %s"
                               % (candidate_seed_manifest["tag"], lock["tag"]))
        manifest_macos = candidate_seed_manifest["sha256"].get("macos-arm64")
        if manifest_macos != lock["archive_sha256"] or manifest_macos != lock["seed_manifest_macos_arm64_sha256"]:
            raise RefreshError("upstream seed manifest macOS arm64 sha256 does not match locks/blood.json")
        tag = lock["tag"]
        archive_name = lock["archive_name"]
        archive_size = lock["archive_size"]
        archive_sha256 = lock["archive_sha256"]
        for key, expected_value, provided in (
            ("seed tag", lock["tag"], resolved["tag"]),
            ("archive name", lock["archive_name"], resolved["archive_name"]),
            ("archive size", lock["archive_size"], resolved["archive_size"]),
            ("archive sha256", lock["archive_sha256"], resolved["archive_sha256"]),
        ):
            if provided is not None and provided != expected_value:
                raise RefreshError("same-pin candidate %s %s does not match locks/blood.json value %s"
                                   % (key, provided, expected_value))
        deferred = sorted(lock["deferred"], key=lambda item: item.get("target", ""))
        derived_deferred = deferred_from_manifest(tag, candidate_seed_manifest["sha256"])
        if not compare_deferred(lock["deferred"], derived_deferred):
            raise RefreshError("upstream seed manifest deferred platforms do not match locks/blood.json")
        candidate_manifest_sha = sha256_bytes(seed_manifest_data)
        candidate_closure_list = current_closure_list
        candidate_closure = dict(current_closure)
        candidate_files = current_files
        candidate_files_count = len(current_files)
        candidate_tree_verified = True
        source_mode = "same-pin"
        entries = []
        notices = notice_record(root, entries, provenance_source, current_files,
                                lambda path: candidate_lookup_from_files(current_files, path))
    else:
        archive_name = resolved["archive_name"]
        if resolved["tag"] is not None:
            tag = resolved["tag"]
        else:
            tag = None
        if git_dir is not None:
            git_require_commit(git_dir, lock["source"]["commit"])
            if git_tree_of(git_dir, lock["source"]["commit"]) != lock["source"]["tree"]:
                raise RefreshError("local Git directory tree for the current pin does not match locks/blood.json")
            git_require_commit(git_dir, commit)
            git_tree = git_tree_of(git_dir, commit)
            if resolved["tree"] is not None and resolved["tree"] != git_tree:
                raise RefreshError("candidate tree %s does not match local Git tree %s"
                                   % (resolved["tree"], git_tree))
            candidate_tree = git_tree
            candidate_files = git_ls_tree_files(git_dir, commit)
            candidate_files_count = len(candidate_files)
            candidate_tree_verified = True
            source_mode = "git-dir"
            entries = parse_git_status_entries(git_dir, lock["source"]["commit"], commit)
            seed_manifest_data = git_show(git_dir, commit, ".github/release/seed.json")
            candidate_seed_manifest = parse_seed_manifest_bytes(seed_manifest_data)
            if tag is not None and candidate_seed_manifest["tag"] != tag:
                raise RefreshError("seed tag %s does not match candidate seed manifest tag %s"
                                   % (tag, candidate_seed_manifest["tag"]))
            tag = candidate_seed_manifest["tag"]
            manifest_macos = candidate_seed_manifest["sha256"].get("macos-arm64")
            if manifest_macos is None:
                raise RefreshError("candidate seed manifest lacks macos-arm64 sha256")
            if resolved["archive_sha256"] is not None and resolved["archive_sha256"] != manifest_macos:
                raise RefreshError("archive sha256 %s does not match candidate seed manifest %s"
                                   % (resolved["archive_sha256"], manifest_macos))
            archive_sha256 = manifest_macos
            if archive_name is None:
                archive_name = "blood-%s-macos-arm64.tar.gz" % version_from_tag(tag)
            if resolved["archive_size"] is None and args.seed_archive is None:
                raise RefreshError("candidate archive size is required (--archive-size or --seed-archive)")
            archive_size = resolved["archive_size"]
            deferred = deferred_from_manifest(tag, candidate_seed_manifest["sha256"])
            candidate_manifest_sha = sha256_bytes(seed_manifest_data)
            manifest_text = git_show(git_dir, commit, "tools/bootstrap-members.txt").decode("utf-8")
            candidate_closure_list = parse_members_manifest(manifest_text)
            candidate_closure = closure_summary(candidate_files, candidate_closure_list)
            candidate_closure["manifest_sha256"] = sha256_bytes(manifest_text.encode("utf-8"))
            candidate_closure["manifest_packages"] = candidate_closure_list
            tools_candidate = {}
            for tool in ("tools/stage-bootstrap-ws.sh", "tools/k2-stage2.sh"):
                data = git_show(git_dir, commit, tool)
                tools_candidate[tool] = sha256_bytes(data)
            candidate_closure["tools"] = tools_candidate
            notices = notice_record(root, entries, provenance_source, current_files,
                                    lambda path: candidate_lookup_from_git(git_dir, commit, path))
        else:
            candidate_tree_check, candidate_files = scan_tree(source_dir)
            if resolved["tree"] is not None and resolved["tree"] != candidate_tree_check:
                raise RefreshError("--candidate-source Git tree %s does not match candidate tree %s"
                                   % (candidate_tree_check, resolved["tree"]))
            candidate_tree = candidate_tree_check
            candidate_files_count = len(candidate_files)
            candidate_tree_verified = True
            source_mode = "source-tree"
            entries = diff_from_trees(current_files, candidate_files)
            seed_manifest_path = source_dir / ".github/release/seed.json"
            if not is_regular(seed_manifest_path):
                raise RefreshError("candidate source tree lacks .github/release/seed.json")
            seed_manifest_data = seed_manifest_path.read_bytes()
            candidate_seed_manifest = parse_seed_manifest_bytes(seed_manifest_data)
            if tag is not None and candidate_seed_manifest["tag"] != tag:
                raise RefreshError("seed tag %s does not match candidate seed manifest tag %s"
                                   % (tag, candidate_seed_manifest["tag"]))
            tag = candidate_seed_manifest["tag"]
            manifest_macos = candidate_seed_manifest["sha256"].get("macos-arm64")
            if manifest_macos is None:
                raise RefreshError("candidate seed manifest lacks macos-arm64 sha256")
            if resolved["archive_sha256"] is not None and resolved["archive_sha256"] != manifest_macos:
                raise RefreshError("archive sha256 %s does not match candidate seed manifest %s"
                                   % (resolved["archive_sha256"], manifest_macos))
            archive_sha256 = manifest_macos
            if archive_name is None:
                archive_name = "blood-%s-macos-arm64.tar.gz" % version_from_tag(tag)
            if resolved["archive_size"] is None and args.seed_archive is None:
                raise RefreshError("candidate archive size is required (--archive-size or --seed-archive)")
            archive_size = resolved["archive_size"]
            deferred = deferred_from_manifest(tag, candidate_seed_manifest["sha256"])
            candidate_manifest_sha = sha256_bytes(seed_manifest_data)
            manifest_path = source_dir / "tools/bootstrap-members.txt"
            if not is_regular(manifest_path):
                raise RefreshError("candidate source tree lacks tools/bootstrap-members.txt")
            manifest_text = manifest_path.read_text(encoding="utf-8")
            candidate_closure_list = parse_members_manifest(manifest_text)
            candidate_closure = closure_summary(candidate_files, candidate_closure_list)
            candidate_closure["manifest_sha256"] = sha256_bytes(manifest_text.encode("utf-8"))
            candidate_closure["manifest_packages"] = candidate_closure_list
            tools_candidate = {}
            for tool in ("tools/stage-bootstrap-ws.sh", "tools/k2-stage2.sh"):
                info = candidate_files.get(tool)
                if info is None:
                    raise RefreshError("candidate source tree lacks %s" % tool)
                tools_candidate[tool] = info["sha256"]
            candidate_closure["tools"] = tools_candidate
            notices = notice_record(root, entries, provenance_source, current_files,
                                    lambda path: candidate_lookup_from_files(candidate_files, path))
        if args.seed_archive:
            seed_path = resolve_under(root, args.seed_archive)
            if not is_regular(seed_path):
                raise RefreshError("--seed-archive is missing or a symlink: %s" % display_path(seed_path, root))
            actual_size = seed_path.stat().st_size
            actual_sha = sha256_file(seed_path)
            if archive_size is not None and actual_size != archive_size:
                raise RefreshError("--seed-archive size %d does not match --archive-size %s"
                                   % (actual_size, archive_size))
            if actual_sha != archive_sha256:
                raise RefreshError("--seed-archive sha256 %s does not match archive sha256 %s"
                                   % (actual_sha, archive_sha256))
            archive_size = actual_size
        if archive_size is None:
            raise RefreshError("archive size is required")
        if not isinstance(archive_size, int):
            raise RefreshError("archive size must be an integer")
        if not HEX64_RE.match(archive_sha256):
            raise RefreshError("archive sha256 must be sha256")
        if archive_name is None:
            raise RefreshError("archive name is required")
        candidate_tree_verified = True

    counts = diff_counts(entries)
    out_path = resolve_under(root, args.out or os.environ.get("TRANSFUSION_REFRESH_OUT")
                             or ".work/refresh/plan.json")
    inventory_path = resolve_under(root, args.inventory_out) if args.inventory_out else \
        out_path.with_name(out_path.stem + "-inventory.tsv")
    inventory_info = write_inventory(inventory_path, entries)
    inventory_rel = display_path(inventory_path, root)
    drift = classify_drift(entries, inventory_path, root)
    drift["notices"] = notices

    current_deferred = sorted(lock["deferred"], key=lambda item: item.get("target", ""))
    tree_identity, tree_identity_text, tree_digest = compute_dev_identity(root, expected)
    if args.current_dev_identity is not None and args.current_dev_identity != tree_identity:
        raise RefreshError("--current-dev-identity %s does not match computed current tree identity %s"
                           % (args.current_dev_identity, tree_identity))
    dev_store = {
        "current_tree_identity": tree_identity,
        "entry_relpath": "entries/%s" % tree_identity,
        "identity_record_relpath": "identities/%s.tsv" % tree_identity,
        "expected": expected,
        "source_tree_digest": tree_digest,
        "host": "%s/%s" % (os.uname().sysname, os.uname().machine),
        "host_cc": host_clang_line(),
        "probe": "absent",
    }
    identity_record = args.identity_record
    identity_record_path = None
    current_dev_identity = args.current_dev_identity
    if identity_record is not None:
        record_path = resolve_under(root, identity_record)
        if not is_regular(record_path):
            raise RefreshError("identity record is missing or a symlink: %s" % display_path(record_path, root))
        record_sha = sha256_file(record_path)
        if current_dev_identity is not None and current_dev_identity != record_sha:
            raise RefreshError("--current-dev-identity %s does not match identity record sha256 %s"
                               % (current_dev_identity, record_sha))
        current_dev_identity = record_sha
        identity_record_path = display_path(record_path, root)
        parse_identity_record(record_path.read_text(encoding="utf-8"))
    elif current_dev_identity is None:
        default_record = root / DEFAULT_IDENTITY_RECORD
        if args.identity_record is None and is_regular(default_record):
            record_sha = sha256_file(default_record)
            current_dev_identity = record_sha
            identity_record_path = DEFAULT_IDENTITY_RECORD
            parse_identity_record(default_record.read_text(encoding="utf-8"))
        else:
            raise RefreshError("current dev-store identity is required (--identity-record or --current-dev-identity)")
    if not HEX64_RE.match(current_dev_identity):
        raise RefreshError("current dev-store identity is not sha256")

    rollback = {
        "current_pin": {
            "repository": lock["source"]["repository"],
            "commit": lock["source"]["commit"],
            "tree": lock["source"]["tree"],
            "tag": lock["tag"],
            "archive_name": lock["archive_name"],
            "archive_size": lock["archive_size"],
            "archive_sha256": lock["archive_sha256"],
            "dev_identity": current_dev_identity,
            "identity_record_path": identity_record_path,
            "identity_record_sha256": current_dev_identity if identity_record_path else None,
        },
        "preserved": [],
        "note": "preserve this dev-store entry and its seed archive; rollback reverts the promotion "
                "commit to restore locks, provenance, scripts and the pristine upstream snapshot, "
                "then HITs the preserved entry",
    }
    if args.preserved_identity is not None:
        if not HEX64_RE.match(args.preserved_identity):
            raise RefreshError("--preserved-identity must be sha256")
        if not args.preserved_tag or not args.preserved_commit:
            raise RefreshError("--preserved-identity requires --preserved-tag and --preserved-commit")
        preserved = {
            "tag": args.preserved_tag,
            "commit": args.preserved_commit,
            "dev_identity": args.preserved_identity,
        }
        if args.preserved_seed_name:
            if args.preserved_seed_size is None or not args.preserved_seed_sha256:
                raise RefreshError("--preserved-seed-name requires --preserved-seed-size and --preserved-seed-sha256")
            preserved["seed_archive"] = {
                "name": args.preserved_seed_name,
                "size": args.preserved_seed_size,
                "sha256": args.preserved_seed_sha256,
            }
        rollback["preserved"].append(preserved)

    promotion = None
    if same_pin and not args.no_gates:
        promotion = build_promotion_section(root, current_dev_identity, identity_record_path,
                                           expected, args)
    elif not same_pin and args.promotion_gates:
        promotion = build_promotion_section(root, current_dev_identity, identity_record_path,
                                           expected, args)

    plan = {
        "schema": SCHEMA_PLAN,
        "kind": "noop" if same_pin else "candidate",
        "scope": SCOPE,
        "target": TARGET,
        "recorded_utc": args.recorded_utc,
        "current": {
            "repository": lock["source"]["repository"],
            "commit": lock["source"]["commit"],
            "tree": lock["source"]["tree"],
            "files": len(current_files),
            "tag": lock["tag"],
            "archive_name": lock["archive_name"],
            "archive_size": lock["archive_size"],
            "archive_sha256": lock["archive_sha256"],
            "seed_manifest": lock["seed_manifest"],
            "seed_manifest_macos_arm64_sha256": lock["seed_manifest_macos_arm64_sha256"],
            "deferred": current_deferred,
            "upstream_tree_verified": True,
        },
        "candidate": {
            "repository": lock["source"]["repository"],
            "ref": resolved["ref"],
            "commit": commit,
            "tree": candidate_tree,
            "files": candidate_files_count,
            "tree_verified": candidate_tree_verified,
            "source_mode": source_mode,
            "seed": {
                "tag": tag,
                "manifest": ".github/release/seed.json",
                "manifest_sha256": candidate_manifest_sha,
                "manifest_macos_arm64_sha256": archive_sha256,
                "archive_name": archive_name,
                "archive_size": archive_size,
                "archive_sha256": archive_sha256,
                "manifest_matches": True,
                "deferred": deferred,
            },
        },
        "diff": {
            "against": {
                "repository": lock["source"]["repository"],
                "commit": lock["source"]["commit"],
                "tree": lock["source"]["tree"],
                "tag": lock["tag"],
            },
            "method": {"same-pin": "same-pin", "git-dir": "git-diff-name-status",
                       "source-tree": "source-tree-sha256"}[source_mode],
            "source_verified": {"current_tree": True, "candidate_tree": candidate_tree_verified},
            "counts": counts,
            "top_level": top_level_counts(entries),
            "renames": [{"old": entry["old_path"], "new": entry["new_path"], "status": entry["status"]}
                        for entry in entries if entry["status"][:1] == "R"],
            "inventory": {
                "path": inventory_rel,
                "sha256": inventory_info["sha256"],
                "bytes": inventory_info["bytes"],
                "entries": inventory_info["entries"],
                "embedded": len(entries) <= EMBED_LIMIT,
            },
            "entries": [artifact_line(entry) for entry in entries] if len(entries) <= EMBED_LIMIT else None,
        },
        "drift": {"classes": drift},
        "inputs": inputs,
        "dev_store": dev_store,
        "bootstrap_closure": {
            "manifest": "tools/bootstrap-members.txt",
            "current": current_closure,
            "candidate": candidate_closure,
            "matches_current": candidate_closure_list == current_closure_list and
                               candidate_closure["closure_digest"] == current_closure["closure_digest"] and
                               candidate_closure["tools"] == current_closure["tools"],
            "provenance_closure_matches": True,
            "lock_bootstrap": lock["bootstrap"],
        },
        "rollback": rollback,
        "promotion": promotion,
    }
    write_json(out_path, plan)
    print_plan_summary(plan, out_path, inventory_path, root)
    return 0


def build_promotion_section(root, identity, identity_record_path, expected, args):
    if identity_record_path is None:
        record_path = resolve_under(root, args.identity_record or DEFAULT_IDENTITY_RECORD)
        if not is_regular(record_path):
            raise RefreshError("promotion identity record is missing: %s" % display_path(record_path, root))
        if sha256_file(record_path) != identity:
            raise RefreshError("promotion identity record sha256 does not match dev-store identity %s" % identity)
        identity_record_path = display_path(record_path, root)
    record_path = resolve_under(root, identity_record_path)
    record_bytes = record_path.read_bytes()
    record_sha = sha256_bytes(record_bytes)
    if record_sha != identity:
        raise RefreshError("promotion identity record sha256 %s does not match dev-store identity %s"
                           % (record_sha, identity))
    parsed_record = parse_identity_record(record_bytes.decode("utf-8"))
    if parsed_record["schema"] != "1":
        raise RefreshError("promotion identity record schema is not 1")
    if parsed_record["expected"] != expected_as_strings(expected):
        raise RefreshError("promotion identity record expected digests do not match scripts/bootstrap-chain.sh")
    oracle_entries = args.oracle if args.oracle else DEFAULT_ORACLES
    frontier_runs = args.frontier_run if args.frontier_run else DEFAULT_FRONTIER_RUNS
    baseline_path = args.baseline or DEFAULT_PROMOTION_BASELINE
    baseline_used = args.baseline_used or DEFAULT_BASELINE_USED
    current_baseline = args.current_baseline or DEFAULT_CURRENT_BASELINE
    preserved_baseline = args.preserved_baseline or DEFAULT_PRESERVED_BASELINE
    ratchet_runs = args.ratchet_run if args.ratchet_run else DEFAULT_RATCHET_RUNS
    subset_receipt = args.subset_receipt or DEFAULT_SUBSET_RECEIPT
    subset_baseline = args.subset_baseline or DEFAULT_SUBSET_BASELINE
    logs = args.gate_log if args.gate_log else DEFAULT_LOGS
    gate_paths = {
        "oracles": [(name, path) for name, path in oracle_entries],
        "frontier_runs": list(frontier_runs),
        "baseline": baseline_path,
        "baseline_used": baseline_used,
        "current_baseline": current_baseline,
        "preserved_baseline": preserved_baseline,
        "ratchet_runs": list(ratchet_runs),
        "subset_receipt": subset_receipt,
        "subset_baseline": subset_baseline,
        "logs": [(name, path) for name, path in logs],
    }
    recorded = build_gate_record(root, gate_paths, identity)
    return {
        "identity": {
            "dev_store_identity": identity,
            "identity_record_path": identity_record_path,
            "identity_record_sha256": identity,
            "entry_relpath": "entries/%s" % identity,
            "identity_record_relpath": "identities/%s.tsv" % identity,
            "expected": expected,
        },
        "gates": recorded,
    }


def gate_paths_from_record(recorded):
    return {
        "oracles": [(item["name"], item["path"]) for item in recorded["oracles"]],
        "frontier_runs": [run["path"] for run in recorded["frontier"]["runs"]],
        "baseline": recorded["frontier"]["baseline_path"],
        "baseline_used": recorded["frontier"]["baseline_used_path"],
        "current_baseline": recorded["current_baseline"]["baseline_path"],
        "preserved_baseline": recorded["current_baseline"]["preserved_baseline_path"],
        "ratchet_runs": [run["path"] for run in recorded["current_baseline"]["runs"]],
        "subset_receipt": recorded["protected_subset"]["receipt_path"],
        "subset_baseline": recorded["protected_subset"]["baseline_path"],
        "logs": [(name, recorded["logs"][key]["path"]) for name, key in LOG_RECORD_KEYS],
    }


def load_receipt_json(root, relpath):
    path = resolve_under(root, relpath)
    if not is_regular(path):
        raise RefreshError("gate receipt is missing or a symlink: %s" % relpath)
    data = read_json(path)
    return data, sha256_file(path)


def read_columns_1_7(path):
    if not is_regular(path):
        raise RefreshError("frontier rows file is missing or a symlink: %s" % path.name)
    raw = path.read_bytes()
    gz_sha = sha256_bytes(raw)
    if path.suffix == ".gz":
        try:
            data = gzip.decompress(raw)
        except OSError as error:
            raise RefreshError("cannot decompress %s: %s" % (path.name, error))
    else:
        data = raw
    lines = data.decode("utf-8").splitlines()
    if not lines:
        raise RefreshError("frontier rows file is empty: %s" % path.name)
    header = lines[0].split("\t")
    legacy_header = ["test_id", "root", "path", "reference_outcome", "candidate_outcome",
                     "verdict", "first_cause", "detail"]
    strict_header = legacy_header + ["candidate_reason_kind"]
    if header not in (legacy_header, strict_header):
        raise RefreshError("unexpected frontier TSV header in %s" % path.name)
    digest = hashlib.sha256()
    digest.update(("\t".join(header[:7]) + "\n").encode("utf-8"))
    for line in lines[1:]:
        parts = line.split("\t")
        if len(parts) != len(header):
            raise RefreshError("bad frontier TSV row in %s" % path.name)
        digest.update(("\t".join(parts[:7]) + "\n").encode("utf-8"))
    return {
        "data_sha256": sha256_bytes(data),
        "data_bytes": len(data),
        "rows": len(lines) - 1,
        "columns_1_7_sha256": digest.hexdigest(),
        "gz_sha256": gz_sha,
    }


def build_gate_record(root, paths, identity):
    problems = []
    oracles = []
    for name, relpath in paths["oracles"]:
        data, digest = load_receipt_json(root, relpath)
        if data.get("schema") != ORACLE_SCHEMA:
            raise RefreshError("oracle receipt %s has schema %r" % (relpath, data.get("schema")))
        if data.get("scope") != SCOPE:
            raise RefreshError("oracle receipt %s scope is not %s" % (relpath, SCOPE))
        if data.get("pass") is not True or data.get("problems") or data.get("warnings"):
            raise RefreshError("oracle receipt %s does not pass cleanly" % relpath)
        cases = data.get("cases")
        verdicts = data.get("verdict_counts")
        if not isinstance(cases, list) or not cases or not isinstance(verdicts, dict):
            raise RefreshError("oracle receipt %s lacks cases/verdict_counts" % relpath)
        if sum(verdicts.values()) != len(cases) or set(verdicts) != {"match"}:
            raise RefreshError("oracle receipt %s verdict counts are not all match" % relpath)
        for case in cases:
            if case.get("verdict") != "match" or case.get("pass") is not True or \
                    case.get("candidate_valid") is not True or case.get("reference_valid") is not True:
                raise RefreshError("oracle receipt %s has a non-matching case" % relpath)
        oracles.append({
            "name": name,
            "path": relpath,
            "sha256": digest,
            "schema": data["schema"],
            "pass": True,
            "cases": len(cases),
            "verdict_counts": {key: verdicts[key] for key in sorted(verdicts)},
        })
    if len(oracles) < 1:
        raise RefreshError("no oracle receipts configured")

    frontier = build_frontier_record(root, paths["frontier_runs"], paths["baseline"],
                                     paths["baseline_used"])
    current_baseline = build_current_baseline_record(root, paths["current_baseline"],
                                                     paths["ratchet_runs"],
                                                     paths["preserved_baseline"])
    subset = build_subset_record(root, paths["subset_receipt"], paths["subset_baseline"], frontier)

    logs = build_logs_record(root, paths["logs"], identity)
    binaries = logs["binary_digests"]
    for run in frontier["runs"]:
        for role in ("xsh", "xsht"):
            expected_digest = binaries[role]["sha256"]
            if run["candidate"][role]["sha256"] != expected_digest:
                raise RefreshError("frontier run %s candidate %s digest does not match binary-digests"
                                   % (run["path"], role))
            if run["candidate"][role]["size"] != binaries[role]["size"]:
                raise RefreshError("frontier run %s candidate %s size does not match binary-digests"
                                   % (run["path"], role))
    for role in ("xsh", "xsht"):
        if subset["candidate"][role]["sha256"] != binaries[role]["sha256"]:
            raise RefreshError("protected-subset candidate %s digest does not match binary-digests" % role)
    if logs["dev_apps_build"]["identity"] != identity:
        raise RefreshError("dev-apps-build receipt identity does not match dev-store identity")
    if logs["dev_store_check"]["identity"] != identity:
        raise RefreshError("dev-store-check receipt identity does not match dev-store identity")
    return {
        "oracles": oracles,
        "frontier": frontier,
        "current_baseline": current_baseline,
        "protected_subset": subset,
        "logs": logs,
    }


def baseline_entries(baseline_data, label):
    if baseline_data.get("schema") != BASELINE_SCHEMA:
        raise RefreshError("%s schema is not %s" % (label, BASELINE_SCHEMA))
    protection = baseline_data.get("protection")
    protected = baseline_data.get("protected")
    if not isinstance(protection, dict) or not isinstance(protected, list) or not protected:
        raise RefreshError("%s lacks protection/protected" % label)
    outcome_counter = Counter(item.get("outcome") for item in protected)
    if any(protection.get(key, 0) != outcome_counter.get(key, 0) for key in protection):
        raise RefreshError("%s protection counts do not match its protected list" % label)
    if sum(protection.values()) != len(protected):
        raise RefreshError("%s protection does not sum to protected count" % label)
    for item in protected:
        if not isinstance(item.get("test_id"), str) or item.get("outcome") not in protection:
            raise RefreshError("%s protected entry is malformed" % label)
    return protection, protected


def build_frontier_record(root, run_paths, baseline_path, baseline_used_path):
    if len(run_paths) != 2:
        raise RefreshError("frontier gate requires exactly two run receipts")
    baseline_data, baseline_sha = load_receipt_json(root, baseline_path)
    protection, protected = baseline_entries(baseline_data, "promotion baseline")
    if not is_regular(resolve_under(root, baseline_used_path)):
        raise RefreshError("baseline-used copy is missing or a symlink: %s" % baseline_used_path)
    baseline_used_sha = sha256_file(resolve_under(root, baseline_used_path))
    if baseline_used_sha != baseline_sha:
        raise RefreshError("baseline-used copy digest does not match the preserved promotion baseline")
    baseline_dir_val = baseline_path.rsplit("/", 1)[0] if "/" in baseline_path else "."
    baseline_prefix = baseline_dir_val.rstrip("/") + "/" if baseline_dir_val else ""
    basename_prefix = baseline_dir_val.split("/")[-1] + "/"
    runs = []
    for relpath in run_paths:
        data, digest = load_receipt_json(root, relpath)
        if data.get("schema") != RUN_SCHEMA:
            raise RefreshError("frontier run %s schema is not %s" % (relpath, RUN_SCHEMA))
        if data.get("problems"):
            raise RefreshError("frontier run %s reports problems" % relpath)
        scope = data.get("scope", {})
        if scope.get("complete") is not True or scope.get("full_scope") is not True:
            raise RefreshError("frontier run %s is not a complete full-scope run" % relpath)
        matched_by_outcome = data.get("counts", {}).get("matched_by_outcome", {})
        for key, value in protection.items():
            if matched_by_outcome.get(key) != value:
                raise RefreshError("frontier run %s matched_by_outcome[%s] differs from baseline protection"
                                   % (relpath, key))
        protected_block = data.get("protected", {})
        recorded_baseline = protected_block.get("baseline")
        if recorded_baseline == CURRENT_BASELINE_PATH and baseline_path == DEFAULT_PRESERVED_BASELINE:
            pass
        elif recorded_baseline not in (baseline_path, baseline_prefix + "baseline.json",
                                       basename_prefix + "baseline.json"):
            raise RefreshError("frontier run %s protected baseline path %r does not name %s"
                               % (relpath, recorded_baseline, baseline_path))
        if protected_block.get("count") != len(protected) or \
                protected_block.get("matched") != len(protected):
            raise RefreshError("frontier run %s protected counts do not match baseline" % relpath)
        if protected_block.get("regressed") != []:
            raise RefreshError("frontier run %s reports regressed protected ids" % relpath)
        if data.get("counts", {}).get("matched") != len(protected):
            raise RefreshError("frontier run %s matched count differs from protected count" % relpath)
        rows_name = data.get("rows", {}).get("frontier_tsv")
        if not rows_name:
            raise RefreshError("frontier run %s lacks rows.frontier_tsv" % relpath)
        run_dir = (resolve_under(root, relpath)).parent
        rows_path = run_dir / (rows_name + ".gz")
        if not rows_path.exists():
            rows_path = run_dir / rows_name
        rows_info = read_columns_1_7(rows_path)
        if rows_info["data_sha256"] != data["rows"].get("sha256") or \
                rows_info["data_bytes"] != data["rows"].get("bytes"):
            raise RefreshError("frontier run %s rows file digest does not match run.json" % relpath)
        runs.append({
            "path": relpath,
            "sha256": digest,
            "rows_gz_path": display_path(rows_path, root),
            "rows_gz_sha256": rows_info["gz_sha256"],
            "rows_sha256": rows_info["data_sha256"],
            "rows_bytes": rows_info["data_bytes"],
            "columns_1_7_sha256": rows_info["columns_1_7_sha256"],
            "matched_sha256": data.get("matched_sha256"),
            "counts": data.get("counts"),
            "protected": protected_block,
            "candidate": data.get("candidate"),
            "reference_inputs_sha256": data.get("reference", {}).get("inputs_sha256"),
            "scope_complete": scope.get("complete"),
            "scope_full_scope": scope.get("full_scope"),
            "first_cause_sha256": sha256_bytes(canonical_json(data.get("first_cause", {}))),
            "by_root_sha256": sha256_bytes(canonical_json(data.get("by_root", {}))),
        })
    first, second = runs
    if first["candidate"] != second["candidate"]:
        raise RefreshError("frontier runs used different candidate binaries")
    if first["reference_inputs_sha256"] != second["reference_inputs_sha256"]:
        raise RefreshError("frontier runs used different reference inputs")
    if first["counts"] != second["counts"]:
        raise RefreshError("frontier runs disagree on counts")
    if first["matched_sha256"] != second["matched_sha256"]:
        raise RefreshError("frontier runs disagree on matched outcome digest")
    if not HEX64_RE.match(str(first["matched_sha256"])):
        raise RefreshError("frontier matched_sha256 is not sha256")
    if first["protected"] != second["protected"]:
        raise RefreshError("frontier runs disagree on protected outcomes")
    if first["first_cause_sha256"] != second["first_cause_sha256"]:
        raise RefreshError("frontier runs disagree on first-cause distribution")
    if first["by_root_sha256"] != second["by_root_sha256"]:
        raise RefreshError("frontier runs disagree on per-root summary")
    if first["columns_1_7_sha256"] != second["columns_1_7_sha256"]:
        raise RefreshError("frontier runs disagree on frontier.tsv columns 1-7")
    if baseline_data.get("reference", {}).get("inputs_sha256") != first["reference_inputs_sha256"]:
        raise RefreshError("frontier runs used reference inputs different from baseline")
    return {
        "baseline_path": baseline_path,
        "baseline_sha256": baseline_sha,
        "baseline_used_path": baseline_used_path,
        "baseline_used_sha256": baseline_used_sha,
        "baseline_protection": {key: protection[key] for key in sorted(protection)},
        "baseline_protected_count": len(protected),
        "expected_matched_sha256": first["matched_sha256"],
        "runs": runs,
    }


def build_current_baseline_record(root, baseline_path, ratchet_run_paths, preserved_baseline_path):
    baseline, baseline_sha = load_receipt_json(root, baseline_path)
    protection, protected = baseline_entries(baseline, "current baseline")
    baseline_file = resolve_under(root, baseline_path)
    baseline_gz = baseline_file.parent / baseline["frontier_tsv_gz"]
    baseline_rows = read_columns_1_7(baseline_gz)
    if baseline_rows["gz_sha256"] != baseline["frontier_tsv_gz_sha256"] or \
            baseline_rows["data_sha256"] != baseline["frontier_tsv_sha256"] or \
            baseline_rows["data_bytes"] != baseline["frontier_tsv_bytes"]:
        raise RefreshError("current baseline frontier rows file does not match baseline.json digests")
    reference_tests = baseline.get("reference", {}).get("tests")
    if reference_tests is not None and baseline_rows["rows"] != reference_tests:
        raise RefreshError("current baseline frontier.tsv row count differs from reference test count")
    protected_map = {item["test_id"]: item for item in protected}

    preserved, preserved_sha = load_receipt_json(root, preserved_baseline_path)
    preserved_protection, preserved_items = baseline_entries(preserved, "preserved baseline")
    if preserved["reference"].get("inputs_sha256") != baseline["reference"].get("inputs_sha256"):
        raise RefreshError("preserved baseline used different reference inputs")
    strict = baseline.get("strict") is True and baseline.get("judge") in ("strict-v1", "strict-v2")
    if strict:
        strict_outcomes = ("passed",) if baseline.get("judge") == "strict-v1" else ("passed", "skipped", "failed")
        for item in protected:
            if item.get("outcome") not in strict_outcomes:
                raise RefreshError("strict baseline protects non-qualifying outcome %r" % item["test_id"])
            if item.get("outcome") != "passed" and (
                    item.get("candidate_outcome") != item.get("outcome") or
                    item.get("candidate_reason_kind") != item.get("reason_kind")):
                raise RefreshError("strict baseline %s outcome lacks matching candidate evidence %r"
                                   % (item.get("outcome"), item["test_id"]))
        readme_path = resolve_under(root, "receipts/frontier/README.md")
        if not is_regular(readme_path) or STRICT_README_MARKER not in readme_path.read_text(encoding="utf-8"):
            raise RefreshError("strict baseline lacks a documented strict re-anchor section in receipts/frontier/README.md")
        remanded = set()
        ledger_path = resolve_under(root, REMANDED_IDS_LEDGER)
        if is_regular(ledger_path):
            lines = ledger_path.read_text(encoding="utf-8").splitlines()
            for line in lines[1:]:
                if line.strip():
                    remanded.add(line.split("\t", 1)[0])
        for item in preserved_items:
            if item["test_id"] in protected_map:
                continue
            if item.get("outcome") == "failed" or item["test_id"] in remanded:
                continue
            raise RefreshError("strict baseline drops undocumented protected id %r" % item["test_id"])
        strict_remanded_missing = len([item for item in preserved_items if item["test_id"] not in protected_map])
    else:
        for item in preserved_items:
            found = protected_map.get(item["test_id"])
            if found is None or found["outcome"] != item["outcome"] or \
                    found.get("reason_kind") != item.get("reason_kind"):
                raise RefreshError("current baseline does not preserve protected id %r" % item["test_id"])
        strict_remanded_missing = 0

    if len(ratchet_run_paths) != 2:
        raise RefreshError("current baseline ratchet requires exactly two run receipts")
    runs = []
    for relpath in ratchet_run_paths:
        data, digest = load_receipt_json(root, relpath)
        if data.get("schema") != RUN_SCHEMA:
            raise RefreshError("ratchet run %s schema is not %s" % (relpath, RUN_SCHEMA))
        if data.get("problems"):
            raise RefreshError("ratchet run %s reports problems" % relpath)
        scope = data.get("scope", {})
        if scope.get("complete") is not True or scope.get("full_scope") is not True:
            raise RefreshError("ratchet run %s is not a complete full-scope run" % relpath)
        matched_by_outcome = data.get("counts", {}).get("matched_by_outcome", {})
        for key, value in protection.items():
            if matched_by_outcome.get(key) != value:
                raise RefreshError("ratchet run %s matched_by_outcome[%s] differs from current baseline protection"
                                   % (relpath, key))
        protected_block = data.get("protected") or {}
        if strict:
            if protected_block.get("regressed") not in (None, []):
                raise RefreshError("ratchet run %s reports regressed protected ids" % relpath)
        else:
            if protected_block.get("baseline") != baseline_path:
                raise RefreshError("ratchet run %s protected baseline path %r does not name %s"
                                   % (relpath, protected_block.get("baseline"), baseline_path))
            if protected_block.get("count") != len(preserved_items) or \
                    protected_block.get("matched") != len(preserved_items):
                raise RefreshError("ratchet run %s protected counts do not match the preserved baseline" % relpath)
            if protected_block.get("regressed") != []:
                raise RefreshError("ratchet run %s reports regressed protected ids" % relpath)
        if data.get("counts", {}).get("matched") != len(protected):
            raise RefreshError("ratchet run %s matched count differs from current baseline protected count" % relpath)
        if data.get("candidate") != baseline.get("candidate"):
            raise RefreshError("ratchet run %s candidate binaries differ from current baseline candidate" % relpath)
        if data.get("reference", {}).get("inputs_sha256") != baseline["reference"].get("inputs_sha256"):
            raise RefreshError("ratchet run %s used reference inputs different from current baseline" % relpath)
        by_root = data.get("by_root", {})
        by_root_totals = {
            root_name: {key: by_root[root_name].get(key) for key in ("tests", "matched", "refused", "differ")}
            for root_name in sorted(by_root)
        }
        runs.append({
            "path": relpath,
            "sha256": digest,
            "matched_sha256": data.get("matched_sha256"),
            "rows_sha256": data.get("rows", {}).get("sha256"),
            "counts": data.get("counts"),
            "protected": protected_block,
            "candidate": data.get("candidate"),
            "scope_complete": scope.get("complete"),
            "scope_full_scope": scope.get("full_scope"),
            "first_cause_sha256": sha256_bytes(canonical_json(data.get("first_cause", {}))),
            "by_root_sha256": sha256_bytes(canonical_json(by_root)),
            "by_root_totals": by_root_totals,
        })
    first, second = runs
    counted = lambda run: {key: value for key, value in run["counts"].items() if key != "timeouts_excluded"}
    if counted(first) != counted(second):
        raise RefreshError("ratchet runs disagree on counts")
    if first["matched_sha256"] != second["matched_sha256"]:
        raise RefreshError("ratchet runs disagree on matched outcome digest")
    if not HEX64_RE.match(str(first["matched_sha256"])):
        raise RefreshError("ratchet matched_sha256 is not sha256")
    if first["protected"] != second["protected"]:
        raise RefreshError("ratchet runs disagree on protected outcomes")
    if first["by_root_totals"] != second["by_root_totals"]:
        raise RefreshError("ratchet runs disagree on per-root outcome totals")
    confirmed = baseline.get("confirmed_by")
    if not isinstance(confirmed, list) or len(confirmed) != 2:
        raise RefreshError("current baseline confirmed_by does not name two runs")
    for item, run in zip(confirmed, runs):
        if item.get("run_json_sha256") != run["sha256"]:
            raise RefreshError("current baseline confirmed_by run_json_sha256 does not match %s" % run["path"])
        if item.get("matched_sha256") != run["matched_sha256"]:
            raise RefreshError("current baseline confirmed_by matched_sha256 does not match %s" % run["path"])
        if item.get("rows_sha256") != run["rows_sha256"]:
            raise RefreshError("current baseline confirmed_by rows_sha256 does not match %s" % run["path"])
    if first["matched_sha256"] != baseline.get("confirmed_by", [{}])[0].get("matched_sha256"):
        raise RefreshError("ratchet matched_sha256 differs from current baseline")
    return {
        "baseline_path": baseline_path,
        "baseline_sha256": baseline_sha,
        "baseline_protection": {key: protection[key] for key in sorted(protection)},
        "baseline_protected_count": len(protected),
        "baseline_candidate": baseline.get("candidate"),
        "baseline_frontier_tsv_gz_sha256": baseline_rows["gz_sha256"],
        "baseline_frontier_tsv_sha256": baseline_rows["data_sha256"],
        "baseline_frontier_tsv_bytes": baseline_rows["data_bytes"],
        "baseline_frontier_tsv_rows": baseline_rows["rows"],
        "baseline_columns_1_7_sha256": baseline_rows["columns_1_7_sha256"],
        "expected_matched_sha256": first["matched_sha256"],
        "strict": strict,
        "strict_remanded_missing": strict_remanded_missing,
        "preserved_baseline_path": preserved_baseline_path,
        "preserved_baseline_sha256": preserved_sha,
        "preserved_protected_count": len(preserved_items),
        "preserved_protection": {key: preserved_protection[key] for key in sorted(preserved_protection)},
        "runs": runs,
    }


def build_subset_record(root, receipt_path, baseline_path, frontier):
    baseline_data, baseline_sha = load_receipt_json(root, baseline_path)
    if baseline_data.get("schema") != BASELINE_SCHEMA:
        raise RefreshError("protected-subset baseline schema is not %s" % BASELINE_SCHEMA)
    subset_items = baseline_data.get("protected")
    if not isinstance(subset_items, list) or not subset_items:
        raise RefreshError("protected-subset baseline lacks protected entries")
    main_baseline, _ = load_receipt_json(root, frontier["baseline_path"])
    main_map = {item["test_id"]: item for item in main_baseline["protected"]}
    for item in subset_items:
        found = main_map.get(item.get("test_id"))
        if found is None or found.get("outcome") != item.get("outcome") or \
                found.get("reason_kind") != item.get("reason_kind"):
            raise RefreshError("protected-subset baseline entry %r is not preserved in the main baseline"
                               % item.get("test_id"))
    data, digest = load_receipt_json(root, receipt_path)
    if data.get("schema") != RUN_SCHEMA:
        raise RefreshError("protected-subset receipt schema is not %s" % RUN_SCHEMA)
    if data.get("problems"):
        raise RefreshError("protected-subset receipt reports problems")
    counts = data.get("counts", {})
    protected = data.get("protected", {})
    if counts.get("matched") != len(subset_items) or counts.get("reference") != len(subset_items) or \
            protected.get("count") != len(subset_items) or protected.get("matched") != len(subset_items):
        raise RefreshError("protected-subset receipt counts do not match its baseline")
    if protected.get("regressed") != []:
        raise RefreshError("protected-subset receipt reports regressed ids")
    outcome_counter = Counter(item.get("outcome") for item in subset_items)
    matched_by_outcome = counts.get("matched_by_outcome", {})
    for key, value in matched_by_outcome.items():
        if outcome_counter.get(key, 0) != value:
            raise RefreshError("protected-subset matched_by_outcome[%s] differs from baseline" % key)
    return {
        "receipt_path": receipt_path,
        "receipt_sha256": digest,
        "baseline_path": baseline_path,
        "baseline_sha256": baseline_sha,
        "protected_count": len(subset_items),
        "matched": counts.get("matched"),
        "regressed": [],
        "candidate": data.get("candidate"),
    }


def build_logs_record(root, logs, identity):
    result = {}
    for name, relpath in logs:
        path = resolve_under(root, relpath)
        if not is_regular(path):
            raise RefreshError("gate log is missing or a symlink: %s" % relpath)
        raw = path.read_bytes()
        digest = sha256_bytes(raw)
        text = raw.decode("utf-8", "replace")
        entry = {"path": relpath, "sha256": digest}
        if name == "bootstrap-check":
            pass_lines = sum(1 for line in text.splitlines() if line.startswith("check: PASS "))
            lines = [line for line in text.splitlines() if line.strip()]
            if "check: FAIL" in text or not lines or lines[-1] != "check: OK":
                raise RefreshError("bootstrap-check log is not a clean pass")
            entry.update({"pass_lines": pass_lines, "ok": True})
            result["bootstrap_check"] = entry
        elif name == "dev-store-check":
            ident = re.search(r"^dev-identity\t([0-9a-f]{64})$", text, re.MULTILINE) or \
                re.search(r"dev-store-check: OK identity=([0-9a-f]{64})", text)
            ok_line = re.search(r"^dev-store-check\tOK\t", text, re.MULTILINE) or \
                re.search(r"^dev-store-check: OK", text, re.MULTILINE)
            if not ident or not ok_line:
                raise RefreshError("dev-store-check log lacks an OK identity line")
            entry.update({"ok": True, "identity": ident.group(1)})
            result["dev_store_check"] = entry
        elif name == "dev-apps-build":
            ident = re.search(r"^dev-identity\t([0-9a-f]{64})$", text, re.MULTILINE)
            hit = "dev-store\tHIT\t" in text
            app_lines = re.findall(r"^app\t(out/xsh|out/xsht)\t(\d+)\t([0-9a-f]{64})$", text, re.MULTILINE)
            apps = {path: {"size": int(size), "sha256": sha} for path, size, sha in app_lines}
            if not ident or not hit or set(apps) != {"out/xsh", "out/xsht"}:
                raise RefreshError("dev-apps-build log lacks a verified store HIT and app digests")
            entry.update({"identity": ident.group(1), "hit": True, "apps": apps})
            result["dev_apps_build"] = entry
        elif name == "binary-digests":
            parsed = {}
            for line in text.splitlines():
                match = re.match(r"^([0-9a-f]{64})\s+(\S+)$", line.strip())
                if match and match.group(2).endswith(("/xsh", "/xsht")):
                    role = match.group(2).rsplit("/", 1)[-1]
                    parsed[role] = match.group(1)
            if set(parsed) != {"xsh", "xsht"}:
                raise RefreshError("binary-digests receipt lacks xsh/xsht digests")
            sizes = {}
            for line in text.splitlines():
                match = re.match(r"^\s*(\d+)\s+(\S+)$", line)
                if match and match.group(2).endswith(("/xsh", "/xsht")):
                    role = match.group(2).rsplit("/", 1)[-1]
                    sizes[role] = int(match.group(1))
            result["binary_digests"] = {
                "path": relpath,
                "sha256": digest,
                "xsh": {"sha256": parsed["xsh"], "size": sizes.get("xsh")},
                "xsht": {"sha256": parsed["xsht"], "size": sizes.get("xsht")},
            }
            if sizes.get("xsh") is None or sizes.get("xsht") is None:
                raise RefreshError("binary-digests receipt lacks xsh/xsht sizes")
        elif name == "check-json":
            data = json.loads(text)
            if data.get("ok") is not True or data.get("diagnostics") != [] or data.get("route") != "query-v2":
                raise RefreshError("check.json is not a clean query-v2 receipt")
            entry.update({"ok": True, "diagnostics": 0})
            result["check_json"] = entry
        elif name == "test-bxsh":
            data = json.loads(text)
            counts = {key: data.get(key) for key in ("picked", "executed", "passed", "failed", "skipped", "refused")}
            if data.get("ok") is not True or counts["failed"] != 0 or counts["picked"] != counts["executed"] or \
                    counts["executed"] != counts["passed"]:
                raise RefreshError("test-bxsh.json is not a clean pass receipt")
            entry.update({"ok": True, "counts": counts})
            result["test_bxsh"] = entry
        else:
            raise RefreshError("unknown gate log name: %s" % name)
    for _, key in LOG_RECORD_KEYS:
        if key not in result:
            raise RefreshError("missing required gate log: %s" % key)
    apps = result["dev_apps_build"]["apps"]
    binaries = result["binary_digests"]
    for role, path in (("xsh", "out/xsh"), ("xsht", "out/xsht")):
        if apps[path]["sha256"] != binaries[role]["sha256"] or apps[path]["size"] != binaries[role]["size"]:
            raise RefreshError("dev-apps-build app %s digest does not match binary-digests" % role)
    return result


def validate_gate_record(root, recorded, identity):
    paths = gate_paths_from_record(recorded)
    rebuilt = build_gate_record(root, paths, identity)
    problems = []
    if rebuilt != recorded:
        for key in sorted(set(rebuilt) | set(recorded)):
            if rebuilt.get(key) != recorded.get(key):
                problems.append("gate record differs from on-disk receipts: %s" % key)
    return problems, rebuilt


def resolve_dev_store(root, override):
    if override:
        path = resolve_under(root, override)
        return path
    env_value = os.environ.get("TRANSFUSION_DEV_STORE")
    if env_value:
        path = Path(env_value)
        if not path.is_absolute():
            raise RefreshError("TRANSFUSION_DEV_STORE must be an absolute path")
        return path
    common = git_common_dir(root)
    if common is not None:
        common_root = common.parent
        return common_root / ".work/cache/devbuild"
    return root / ".work/cache/devbuild"


def resolve_seed_cache(root, override):
    if override:
        return resolve_under(root, override)
    env_value = os.environ.get("TRANSFUSION_CACHE")
    if env_value:
        return Path(env_value) / "seed"
    common = git_common_dir(root)
    if common is not None:
        return common.parent / ".work/cache/seed"
    return root / ".work/cache/seed"


def git_common_dir(root):
    try:
        proc = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-common-dir"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    value = proc.stdout.decode("utf-8").strip()
    if not value:
        return None
    path = Path(value)
    if not path.is_absolute():
        path = (Path(root) / path)
    try:
        return path.resolve()
    except OSError:
        return None


def verify_manifest_expected(manifest_text, identity):
    fields = {}
    for line in manifest_text.splitlines():
        if not line:
            continue
        parts = line.split("\t")
        if parts[0] == "devbuild-store-schema" and len(parts) == 2:
            fields["schema"] = parts[1]
        elif parts[0] == "identity" and len(parts) == 2:
            fields["identity"] = parts[1]
        elif len(parts) == 2:
            fields[parts[0]] = parts[1]
        else:
            raise RefreshError("unexpected entry manifest line: %r" % line[:80])
    if fields.get("schema") != "1":
        raise RefreshError("entry manifest schema is not 1")
    if fields.get("identity") != identity:
        raise RefreshError("entry manifest identity does not match directory name")
    for key in EXPECTED_KEYS:
        if key not in fields:
            raise RefreshError("entry manifest lacks %s" % key)
    return fields


def tree_manifest_digest(directory):
    directory = Path(directory)
    if not directory.is_dir() or directory.is_symlink():
        raise RefreshError("std-store is missing or a symlink")
    entries = []
    for current, dirs, files in os.walk(directory):
        dirs.sort()
        files.sort()
        current_path = Path(current)
        for name in dirs:
            child = current_path / name
            if child.is_symlink():
                raise RefreshError("std-store contains a symlink")
            entries.append((child.relative_to(directory).as_posix(), "d", 0, ""))
        for name in files:
            child = current_path / name
            if child.is_symlink() or not child.is_file():
                raise RefreshError("std-store contains a non-regular file")
            entries.append((child.relative_to(directory).as_posix(), "f", child.stat().st_size,
                            sha256_file(child)))
    entries.sort(key=lambda item: item[0])
    lines = []
    for rel, kind, size, sha in entries:
        if kind == "d":
            lines.append("d\t%s\n" % rel)
        else:
            lines.append("f\t%d\t%s\t%s\n" % (size, sha, rel))
    return sha256_bytes("".join(lines).encode("utf-8"))


def verify_store_entry(store, identity, expected=None, identity_record_bytes=None):
    problems = []
    entry = Path(store) / "entries" / identity
    if not entry.is_dir() or entry.is_symlink():
        return ["entry directory is missing or a symlink"], None
    top = sorted(os.listdir(entry))
    if top != ["manifest.tsv", "stage4", "std-store"]:
        problems.append("entry top-level entries are %s" % ", ".join(top))
    if stat.S_IMODE(os.lstat(entry).st_mode) & 0o222:
        problems.append("entry is writable at .")
    for current, dirs, files in os.walk(entry):
        for name in dirs + files:
            child = Path(current) / name
            try:
                mode = stat.S_IMODE(os.lstat(child).st_mode)
            except OSError:
                problems.append("entry path is unreadable")
                continue
            if stat.S_ISLNK(os.lstat(child).st_mode):
                problems.append("entry contains a symlink: %s" % child.relative_to(entry).as_posix())
            if mode & 0o222:
                problems.append("entry is writable at %s" % child.relative_to(entry).as_posix())
    stage4 = entry / "stage4"
    manifest = entry / "manifest.tsv"
    std_store = entry / "std-store"
    if not is_regular(stage4) or not (os.lstat(stage4).st_mode & 0o111):
        problems.append("stage4 is missing or not executable")
    if not is_regular(manifest):
        problems.append("manifest.tsv is missing or a symlink")
        return problems, None
    try:
        fields = verify_manifest_expected(manifest.read_text(encoding="utf-8"), identity)
    except RefreshError as error:
        problems.append(str(error))
        return problems, None
    if expected is not None:
        for key in EXPECTED_KEYS:
            if str(fields.get(key)) != str(expected.get(key)):
                problems.append("manifest %s=%s does not match pinned expected %s"
                                % (key, fields.get(key), expected.get(key)))
    if is_regular(stage4):
        size = stage4.stat().st_size
        digest = sha256_file(stage4)
        if size != int(fields["stage4_bytes"]) or digest != fields["stage4_sha256"]:
            problems.append("stage4 bytes/sha256 does not match entry manifest")
    if not std_store.is_dir() or std_store.is_symlink():
        problems.append("std-store is missing or a symlink")
    else:
        sysroot = std_store / "sysroot.k2"
        if not is_regular(sysroot):
            problems.append("std-store/sysroot.k2 is missing or a symlink")
        else:
            if sysroot.stat().st_size != int(fields["std_store_sysroot_k2_bytes"]) or \
                    sha256_file(sysroot) != fields["std_store_sysroot_k2_sha256"]:
                problems.append("std-store/sysroot.k2 bytes/sha256 does not match entry manifest")
        try:
            tree_digest = tree_manifest_digest(std_store)
            if tree_digest != fields["std_store_manifest_sha256"]:
                problems.append("std-store tree manifest digest does not match entry manifest")
        except RefreshError as error:
            problems.append(str(error))
    record = Path(store) / "identities" / (identity + ".tsv")
    if not is_regular(record):
        problems.append("identity record is missing or a symlink")
    else:
        if not read_mode_nonwritable(record):
            problems.append("identity record is writable")
        record_bytes = record.read_bytes()
        if sha256_bytes(record_bytes) != identity:
            problems.append("identity record sha256 does not match entry identity")
        elif identity_record_bytes is not None and record_bytes != identity_record_bytes:
            problems.append("store identity record differs from the committed promotion identity record")
    return problems, fields


def verify_plan(args):
    root = resolve_root(args.root)
    plan_value = args.plan or os.environ.get("TRANSFUSION_REFRESH_PLAN") or DEFAULT_PLAN
    plan_path = resolve_under(root, plan_value)
    plan_sha = None
    problems = []
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": sanitize_text(detail, root)})
        if not ok:
            problems.append("%s: %s" % (name, sanitize_text(detail, root)))

    if not is_regular(plan_path):
        raise RefreshError("plan receipt is missing or a symlink: %s" % display_path(plan_path, root))
    plan_sha = sha256_file(plan_path)
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise RefreshError("plan receipt is not JSON: %s" % error)
    plan_rel = display_path(plan_path, root)

    ok = plan.get("schema") == SCHEMA_PLAN and plan.get("kind") == "noop" and \
        plan.get("scope") == SCOPE and plan.get("target") == TARGET
    add("plan/schema", ok, "schema=%s kind=%s scope=%s" % (plan.get("schema"), plan.get("kind"),
                                                           plan.get("scope")))
    if plan.get("kind") == "candidate":
        problems.append("plan/schema: candidate plans are pre-promotion planning receipts; "
                        "regenerate a noop plan on the promoted tree before refresh-verify")

    recomputed_inputs = collect_inputs(root)
    recorded_inputs = plan.get("inputs")
    ok = recorded_inputs == recomputed_inputs
    detail = "files=%d digest=%s" % (recomputed_inputs["file_count"], recomputed_inputs["digest"])
    if not ok:
        detail = "recorded digest %s/files %s does not match working tree digest %s/files %s" % (
            (recorded_inputs or {}).get("digest"), (recorded_inputs or {}).get("file_count"),
            recomputed_inputs["digest"], recomputed_inputs["file_count"])
    add("inputs/working-tree", ok, detail)

    lock = load_lock(root)
    current = plan.get("current", {})
    candidate = plan.get("candidate", {})
    expected_current = {
        "repository": lock["source"]["repository"],
        "commit": lock["source"]["commit"],
        "tree": lock["source"]["tree"],
        "tag": lock["tag"],
        "archive_name": lock["archive_name"],
        "archive_size": lock["archive_size"],
        "archive_sha256": lock["archive_sha256"],
        "seed_manifest": lock["seed_manifest"],
        "seed_manifest_macos_arm64_sha256": lock["seed_manifest_macos_arm64_sha256"],
    }
    mismatches = [key for key, value in expected_current.items() if current.get(key) != value]
    if current.get("deferred") is not None:
        if not compare_deferred(current.get("deferred", []), lock["deferred"]):
            mismatches.append("deferred")
    else:
        mismatches.append("deferred")
    add("inputs/current-lock", not mismatches,
        "locks/blood.json matches plan.current" if not mismatches else "mismatched fields: " + ", ".join(mismatches))
    candidate_seed = candidate.get("seed", {})
    cand_mismatch = []
    if candidate.get("commit") != lock["source"]["commit"]:
        cand_mismatch.append("commit")
    if candidate.get("tree") != lock["source"]["tree"]:
        cand_mismatch.append("tree")
    for key, value in (("tag", lock["tag"]), ("archive_name", lock["archive_name"]),
                       ("archive_size", lock["archive_size"]), ("archive_sha256", lock["archive_sha256"])):
        if candidate_seed.get(key) != value:
            cand_mismatch.append("seed." + key)
    if not compare_deferred(candidate_seed.get("deferred", []), lock["deferred"]):
        cand_mismatch.append("seed.deferred")
    add("inputs/candidate-promoted", not cand_mismatch,
        "candidate matches promoted lock pin" if not cand_mismatch else "mismatched: " + ", ".join(cand_mismatch))

    tree_oid, files = scan_tree(root / "upstream/blood")
    provenance_source = load_provenance_source(root)
    ok = tree_oid == lock["source"]["tree"] and len(files) == provenance_source["inventory"].get("files") \
        and provenance_source["source"].get("commit") == lock["source"]["commit"] \
        and provenance_source["source"].get("tree") == lock["source"]["tree"] \
        and provenance_source["inventory"].get("matched_pinned_tree") is True
    add("upstream/tree", ok, "tree=%s files=%d" % (tree_oid, len(files)))
    prov_ok = True
    for name, record in sorted(provenance_source.get("records", {}).items()):
        if name == "notices":
            continue
        path = record.get("path")
        digest = record.get("sha256")
        if path and digest:
            target = root / path
            if not is_regular(target) or sha256_file(target) != digest:
                prov_ok = False
    add("provenance/source-records", prov_ok,
        "provenance records match working tree" if prov_ok else "provenance record digest mismatch")

    provenance_closure = load_provenance_closure(root)
    closure_manifest = root / "upstream/blood/tools/bootstrap-members.txt"
    closure_ok = is_regular(closure_manifest)
    closure_detail = "manifest missing"
    current_closure = {}
    if closure_ok:
        manifest_text = closure_manifest.read_text(encoding="utf-8")
        closure_list = parse_members_manifest(manifest_text)
        current_closure = closure_summary(files, closure_list)
        current_closure["manifest_sha256"] = sha256_bytes(manifest_text.encode("utf-8"))
        current_closure["manifest_packages"] = closure_list
        tools = {}
        tools_ok = True
        for tool in ("tools/stage-bootstrap-ws.sh", "tools/k2-stage2.sh"):
            if tool in files:
                tools[tool] = files[tool]["sha256"]
            else:
                tools_ok = False
        current_closure["tools"] = tools
        plan_closure = plan.get("bootstrap_closure", {})
        closure_ok = tools_ok and provenance_closure.get("closure") == closure_list and \
            provenance_closure.get("matches_manifest") is True and \
            provenance_closure.get("source_commit") == lock["source"]["commit"] and \
            provenance_closure.get("source_tree") == lock["source"]["tree"] and \
            plan_closure.get("current") == current_closure and \
            plan_closure.get("candidate") == current_closure and plan_closure.get("matches_current") is True
        closure_detail = "digest=%s files=%d" % (current_closure["closure_digest"], current_closure["files"])
        for name, record in sorted(provenance_closure.get("records", {}).items()):
            path = record.get("path")
            digest = record.get("sha256")
            if path and digest:
                target = root / path
                if not is_regular(target) or sha256_file(target) != digest:
                    closure_ok = False
                    closure_detail = "provenance closure record mismatch: %s" % path
    add("bootstrap-closure/current", closure_ok, closure_detail)
    add("bootstrap-closure/manifest", plan.get("bootstrap_closure", {}).get("manifest") == "tools/bootstrap-members.txt",
        "manifest=tools/bootstrap-members.txt")

    expected = script_expected_digests(root)
    tree_identity, tree_identity_text, tree_digest = compute_dev_identity(root, expected)
    dev_store_plan = plan.get("dev_store")
    store = resolve_dev_store(root, args.dev_store)
    current_tree_problems = []
    if not isinstance(dev_store_plan, dict):
        current_tree_problems.append("plan has no dev_store section")
    else:
        for key, value in (("current_tree_identity", tree_identity), ("expected", expected),
                           ("source_tree_digest", tree_digest),
                           ("host", "%s/%s" % (os.uname().sysname, os.uname().machine)),
                           ("host_cc", host_clang_line()), ("probe", "absent"),
                           ("entry_relpath", "entries/%s" % tree_identity),
                           ("identity_record_relpath", "identities/%s.tsv" % tree_identity)):
            if dev_store_plan.get(key) != value:
                current_tree_problems.append("plan.dev_store.%s does not match the current tree" % key)
        entry_problems, _ = verify_store_entry(store, tree_identity, expected=expected,
                                               identity_record_bytes=tree_identity_text.encode("utf-8"))
        current_tree_problems.extend(entry_problems)
    add("dev-store/current-tree", not current_tree_problems,
        "identity=%s entry=entries/%s sealed-and-verified" % (tree_identity, tree_identity)
        if not current_tree_problems else "; ".join(current_tree_problems[:6]))
    promotion = plan.get("promotion")
    identity = None
    identity_ok = False
    identity_detail = "no promotion section"
    if isinstance(promotion, dict):
        identity_block = promotion.get("identity", {})
        identity = identity_block.get("dev_store_identity")
        recorded_expected = identity_block.get("expected")
        record_rel = identity_block.get("identity_record_path")
        record_ok = False
        record_bytes = None
        if identity and HEX64_RE.match(identity) and record_rel:
            record_path = resolve_under(root, record_rel)
            if is_regular(record_path):
                record_bytes = record_path.read_bytes()
                record_ok = sha256_bytes(record_bytes) == identity and sha256_file(record_path) == \
                    identity_block.get("identity_record_sha256") == identity
        expected_ok = recorded_expected == expected
        if record_bytes is not None:
            try:
                parsed = parse_identity_record(record_bytes.decode("utf-8"))
                expected_ok = expected_ok and parsed["expected"] == expected_as_strings(expected) and \
                    parsed["schema"] == "1"
            except RefreshError:
                expected_ok = False
        else:
            expected_ok = False
        identity_ok = bool(identity) and HEX64_RE.match(identity or "") is not None and record_ok and expected_ok
        identity_detail = "identity=%s record=%s expected=%s" % (
            identity, "ok" if record_ok else "mismatch", "ok" if expected_ok else "mismatch")
        add("dev-store/identity-record", identity_ok, identity_detail)
        store_problems = ["no identity"] if not identity else []
        if identity:
            store_problems, _ = verify_store_entry(store, identity, expected=expected,
                                                   identity_record_bytes=record_bytes)
        add("dev-store/entry", not store_problems,
            "identity=%s entry=entries/%s sealed-and-verified" % (identity, identity) if not store_problems
            else "; ".join(store_problems[:6]))

        gates = promotion.get("gates")
        gate_problems = []
        if not isinstance(gates, dict):
            gate_problems.append("promotion.gates is missing")
        elif identity:
            try:
                gate_problems, _ = validate_gate_record(root, gates, identity)
            except RefreshError as error:
                gate_problems.append(sanitize_text(str(error), root))
        baseline_record = gates.get("current_baseline", {}) if isinstance(gates, dict) else {}
        add("gates/receipts", not gate_problems,
            "oracles=%d promotion_frontier_runs=2 promotion_protected=%s promotion_matched_sha256=%s "
            "current_baseline=%s current_protected=%s ratchet_matched_sha256=%s" % (
                len(gates.get("oracles", [])) if isinstance(gates, dict) else 0,
                gates.get("frontier", {}).get("baseline_protected_count") if isinstance(gates, dict) else 0,
                gates.get("frontier", {}).get("expected_matched_sha256") if isinstance(gates, dict) else "?",
                baseline_record.get("baseline_sha256", "?"), baseline_record.get("baseline_protected_count", "?"),
                baseline_record.get("expected_matched_sha256", "?"))
            if not gate_problems else "; ".join(gate_problems[:6]))
    else:
        add("dev-store/identity-record", False, "plan has no promotion identity section")
        add("dev-store/entry", False, "plan has no promotion identity section")
        add("gates/receipts", False, "plan has no promotion gates")

    rollback = plan.get("rollback", {})
    current_pin = rollback.get("current_pin", {})
    rollback_identity = current_pin.get("dev_identity")
    rollback_problems = []
    if not rollback_identity or not HEX64_RE.match(rollback_identity):
        rollback_problems.append("rollback.current_pin.dev_identity is missing or not sha256")
    if current_pin.get("commit") != lock["source"]["commit"] or current_pin.get("tree") != lock["source"]["tree"] \
            or current_pin.get("tag") != lock["tag"]:
        rollback_problems.append("rollback.current_pin does not match locks/blood.json")
    if rollback_identity and rollback_identity != identity:
        rollback_problems.append("rollback.current_pin.dev_identity differs from promotion identity")
    if rollback_identity and HEX64_RE.match(rollback_identity):
        if rollback_identity != identity:
            entry_problems, _ = verify_store_entry(store, rollback_identity)
            rollback_problems.extend(entry_problems)
    add("rollback/current", not rollback_problems,
        "identity=%s entry=entries/%s" % (rollback_identity, rollback_identity)
        if not rollback_problems else "; ".join(rollback_problems[:6]))

    preserved_problems = []
    preserved = rollback.get("preserved", [])
    if not isinstance(preserved, list):
        preserved_problems.append("rollback.preserved is not a list")
        preserved = []
    seed_cache = resolve_seed_cache(root, args.seed_cache)
    for item in preserved:
        ident = item.get("dev_identity")
        if not ident or not HEX64_RE.match(ident):
            preserved_problems.append("preserved entry lacks sha256 dev_identity")
            continue
        entry_problems, _ = verify_store_entry(store, ident)
        for problem in entry_problems:
            preserved_problems.append("%s: %s" % (item.get("tag", ident), problem))
        seed_info = item.get("seed_archive")
        if seed_info:
            archive = seed_cache / seed_info["name"]
            if not is_regular(archive):
                preserved_problems.append("%s: rollback seed archive missing from cache" % item.get("tag"))
            else:
                if archive.stat().st_size != seed_info["size"] or sha256_file(archive) != seed_info["sha256"]:
                    preserved_problems.append("%s: rollback seed archive digest mismatch" % item.get("tag"))
    add("rollback/preserved", not preserved_problems,
        "entries=%d" % len(preserved) if not preserved_problems else "; ".join(preserved_problems[:6]))

    inventory = plan.get("diff", {}).get("inventory", {})
    inv_rel = inventory.get("path")
    inv_ok = False
    inv_detail = "inventory path missing"
    if inv_rel:
        inv_path = resolve_under(root, inv_rel)
        if is_regular(inv_path):
            inv_data = inv_path.read_bytes()
            lines = inv_data.decode("utf-8").splitlines()
            rows = lines[1:] if lines else []
            inv_ok = sha256_bytes(inv_data) == inventory.get("sha256") and \
                len(inv_data) == inventory.get("bytes") and \
                len(rows) == inventory.get("entries") and \
                (not lines or lines[0] == "status\told_path\tnew_path")
            embedded = plan.get("diff", {}).get("entries")
            if embedded is not None and embedded != rows:
                inv_ok = False
                inv_detail = "embedded entries differ from inventory file"
            elif inv_ok:
                inv_detail = "path=%s entries=%d sha256=%s" % (inv_rel, len(rows), sha256_bytes(inv_data))
            elif inv_ok is False and inv_detail == "inventory path missing":
                inv_detail = "inventory digest or row count mismatch"
        else:
            inv_detail = "inventory file missing"
    add("diff/inventory", inv_ok, inv_detail)

    counts = plan.get("diff", {}).get("counts", {})
    classes = plan.get("drift", {}).get("classes", {})
    noop_ok = plan.get("kind") == "noop" and all(value == 0 for key, value in counts.items() if key != "changed_paths") \
        and counts.get("changed_paths") == 0 and all(
            (classes.get(name, {}).get("count") == 0)
            for name in ("package", "abi", "ownership", "effect", "syntax", "guide", "build",
                         "target", "test-inventory"))
    add("diff/noop-empty", noop_ok, "changed_paths=%s" % counts.get("changed_paths"))
    notices = classes.get("notices", {})
    notices_ok = plan.get("kind") == "noop" and notices.get("changed") is False and all(
        item.get("status") == "unchanged" for item in notices.get("tracked", [])) and \
        bool(notices.get("tracked"))
    add("diff/notices-unchanged", notices_ok,
        "tracked=%d changed=%s" % (len(notices.get("tracked", [])), notices.get("changed")))

    status = "pass" if not problems else "fail"
    receipt = {
        "schema": SCHEMA_VERIFY,
        "scope": SCOPE,
        "target": TARGET,
        "status": status,
        "recorded_utc": args.recorded_utc,
        "plan": {"path": plan_rel, "sha256": plan_sha, "kind": plan.get("kind"),
                 "inputs_digest": (plan.get("inputs") or {}).get("digest")},
        "checks": checks,
        "problems": [sanitize_text(item, root) for item in problems],
        "identity": {
            "dev_store_identity": identity,
            "entry": ("entries/%s" % identity) if identity else None,
            "sealed": bool(identity_ok),
        },
        "dev_store": {
            "current_tree_identity": tree_identity,
            "entry": "entries/%s" % tree_identity,
            "sealed": not current_tree_problems,
        },
        "rollback": {
            "current": {"tag": current_pin.get("tag"), "commit": current_pin.get("commit"),
                        "dev_identity": rollback_identity},
            "preserved": [
                {"tag": item.get("tag"), "commit": item.get("commit"),
                 "dev_identity": item.get("dev_identity"),
                 "seed_archive": item.get("seed_archive", {}).get("name") if item.get("seed_archive") else None}
                for item in preserved
            ],
        },
        "gates": {
            "oracles": (promotion or {}).get("gates", {}).get("oracles", []) if isinstance(promotion, dict) else [],
            "current_baseline": {
                "baseline_sha256": (promotion or {}).get("gates", {}).get("current_baseline", {}).get("baseline_sha256") if isinstance(promotion, dict) else None,
                "protected_count": (promotion or {}).get("gates", {}).get("current_baseline", {}).get("baseline_protected_count") if isinstance(promotion, dict) else None,
                "matched_sha256": (promotion or {}).get("gates", {}).get("current_baseline", {}).get("expected_matched_sha256") if isinstance(promotion, dict) else None,
                "preserved_baseline_sha256": (promotion or {}).get("gates", {}).get("current_baseline", {}).get("preserved_baseline_sha256") if isinstance(promotion, dict) else None,
                "runs": [
                    {"path": run.get("path"), "sha256": run.get("sha256"),
                     "matched_sha256": run.get("matched_sha256"), "rows_sha256": run.get("rows_sha256")}
                    for run in ((promotion or {}).get("gates", {}).get("current_baseline", {}).get("runs", [])
                                if isinstance(promotion, dict) else [])
                ],
            },
            "frontier": {
                "baseline_sha256": (promotion or {}).get("gates", {}).get("frontier", {}).get("baseline_sha256")
                if isinstance(promotion, dict) else None,
                "matched_sha256": (promotion or {}).get("gates", {}).get("frontier", {}).get("expected_matched_sha256")
                if isinstance(promotion, dict) else None,
                "protected_count": (promotion or {}).get("gates", {}).get("frontier", {}).get("baseline_protected_count")
                if isinstance(promotion, dict) else None,
                "runs": [
                    {"path": run.get("path"), "sha256": run.get("sha256"),
                     "rows_sha256": run.get("rows_sha256"),
                     "columns_1_7_sha256": run.get("columns_1_7_sha256")}
                    for run in ((promotion or {}).get("gates", {}).get("frontier", {}).get("runs", [])
                                if isinstance(promotion, dict) else [])
                ],
            },
            "protected_subset": (promotion or {}).get("gates", {}).get("protected_subset") if isinstance(promotion, dict) else None,
        },
    }
    out_path = resolve_under(root, args.out or os.environ.get("TRANSFUSION_REFRESH_VERIFY_OUT")
                             or ".work/refresh/verify.json")
    write_json(out_path, receipt)
    print_verify_summary(receipt, out_path, root)
    return 0 if status == "pass" else 1


def print_plan_summary(plan, out_path, inventory_path, root):
    counts = plan["diff"]["counts"]
    classes = plan["drift"]["classes"]
    drift_bits = []
    for name in ("package", "abi", "ownership", "effect", "syntax", "guide", "build", "target",
                 "test-inventory"):
        drift_bits.append("%s=%d" % (name, classes[name]["count"]))
    drift_bits.append("notices=%s" % ("changed" if classes["notices"]["changed"] else "unchanged"))
    print("refresh-plan: OK")
    print("plan: %s sha256 %s" % (display_path(out_path, root), sha256_file(out_path)))
    print("kind: %s (%s)" % (plan["kind"], "candidate matches current pin"
                              if plan["kind"] == "noop" else "candidate differs from current pin"))
    print("current: %s@%s tag %s tree %s (%d files, Git tree verified)"
          % (plan["current"]["repository"], plan["current"]["commit"], plan["current"]["tag"],
             plan["current"]["tree"], plan["current"]["files"]))
    print("candidate: %s@%s tag %s tree %s (%d files, mode %s)"
          % (plan["candidate"]["repository"], plan["candidate"]["commit"], plan["candidate"]["seed"]["tag"],
             plan["candidate"]["tree"], plan["candidate"]["files"], plan["candidate"]["source_mode"]))
    print("seed: %s %s %s bytes sha256 %s"
          % (plan["candidate"]["seed"]["tag"], plan["candidate"]["seed"]["archive_name"],
             plan["candidate"]["seed"]["archive_size"], plan["candidate"]["seed"]["archive_sha256"]))
    print("diff: %d changed paths (added %d, modified %d, removed %d, renamed %d, type_changed %d); "
          "inventory %s sha256 %s (%d bytes, %d entries)"
          % (counts["changed_paths"], counts["added"], counts["modified"], counts["removed"],
             counts["renamed"], counts["type_changed"], display_path(inventory_path, root),
             plan["diff"]["inventory"]["sha256"], plan["diff"]["inventory"]["bytes"],
             plan["diff"]["inventory"]["entries"]))
    print("drift: " + " ".join(drift_bits))
    print("inputs: %d files digest %s" % (plan["inputs"]["file_count"], plan["inputs"]["digest"]))
    closure = plan["bootstrap_closure"]["current"]
    print("bootstrap-closure: %d packages, %d files, digest %s; candidate matches current: %s"
          % (len(closure["packages"]), closure["files"], closure["closure_digest"],
             "yes" if plan["bootstrap_closure"]["matches_current"] else "no"))
    dev_store = plan["dev_store"]
    print("dev-store current tree identity: %s (entry %s, sealed store verified by refresh-verify)"
          % (dev_store["current_tree_identity"], dev_store["entry_relpath"]))
    roll = plan["rollback"]
    print("rollback: current pin %s@%s dev-store identity %s; preserved entries: %d"
          % (roll["current_pin"]["tag"], roll["current_pin"]["commit"], roll["current_pin"]["dev_identity"],
             len(roll["preserved"])))
    if plan.get("promotion"):
        gate = plan["promotion"]["gates"]
        frontier = gate["frontier"]
        current_baseline = gate["current_baseline"]
        print("promotion: identity %s sealed expected; oracles %d; frontier 2 runs agreeing "
              "matched_sha256 %s protected %d/%d baseline %s"
              % (plan["promotion"]["identity"]["dev_store_identity"], len(gate["oracles"]),
                 frontier["expected_matched_sha256"], frontier["baseline_protected_count"],
                 frontier["baseline_protected_count"], frontier["baseline_sha256"]))
        print("current-baseline: %s sha256 %s protected %d; ratchet 2 runs agreeing matched_sha256 %s; "
              "preserved baseline %s protected %d"
              % (current_baseline["baseline_path"], current_baseline["baseline_sha256"],
                 current_baseline["baseline_protected_count"], current_baseline["expected_matched_sha256"],
                 current_baseline["preserved_baseline_path"], current_baseline["preserved_protected_count"]))


def print_verify_summary(receipt, out_path, root):
    print("refresh-verify: %s" % receipt["status"].upper())
    print("plan: %s sha256 %s kind %s" % (receipt["plan"]["path"], receipt["plan"]["sha256"],
                                           receipt["plan"]["kind"]))
    print("checks: %d passed, %d failed" % (sum(1 for check in receipt["checks"] if check["ok"]),
                                             sum(1 for check in receipt["checks"] if not check["ok"])))
    for check in receipt["checks"]:
        if not check["ok"]:
            print("  FAIL %s: %s" % (check["name"], check["detail"]))
    if receipt.get("dev_store"):
        print("dev-store current tree identity: %s entry %s" % (
            receipt["dev_store"].get("current_tree_identity"), receipt["dev_store"].get("entry")))
    if receipt.get("identity", {}).get("dev_store_identity"):
        print("promotion dev-store identity: %s entry %s" % (receipt["identity"]["dev_store_identity"],
                                                               receipt["identity"]["entry"]))
    rollback = receipt.get("rollback", {})
    if rollback.get("current"):
        line = "rollback: current %s@%s identity %s" % (
            rollback["current"].get("tag"), rollback["current"].get("commit"),
            rollback["current"].get("dev_identity"))
        if rollback.get("preserved"):
            line += "; preserved " + ", ".join(
                "%s %s" % (item["tag"], item["dev_identity"]) for item in rollback["preserved"])
        print(line)
    print("receipt: %s sha256 %s" % (display_path(out_path, root), sha256_file(out_path)))


def build_parser():
    parser = argparse.ArgumentParser(prog="refresh.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="record a refresh plan receipt")
    plan.add_argument("--root", default=None)
    plan.add_argument("--candidate-commit", default=None)
    plan.add_argument("--candidate-tree", default=None)
    plan.add_argument("--candidate-ref", default=None)
    plan.add_argument("--candidate-git", default=None)
    plan.add_argument("--candidate-source", default=None)
    plan.add_argument("--observation", default=None)
    plan.add_argument("--seed-tag", default=None)
    plan.add_argument("--archive-name", default=None)
    plan.add_argument("--archive-size", type=int, default=None)
    plan.add_argument("--archive-sha256", default=None)
    plan.add_argument("--seed-archive", default=None)
    plan.add_argument("--identity-record", default=None)
    plan.add_argument("--current-dev-identity", default=None)
    plan.add_argument("--preserved-tag", default=None)
    plan.add_argument("--preserved-commit", default=None)
    plan.add_argument("--preserved-identity", default=None)
    plan.add_argument("--preserved-seed-name", default=None)
    plan.add_argument("--preserved-seed-size", type=int, default=None)
    plan.add_argument("--preserved-seed-sha256", default=None)
    plan.add_argument("--out", default=None)
    plan.add_argument("--inventory-out", default=None)
    plan.add_argument("--recorded-utc", default=None)
    plan.add_argument("--oracle", action="append", nargs=2, metavar=("NAME", "PATH"), default=None)
    plan.add_argument("--frontier-run", action="append", default=None)
    plan.add_argument("--baseline", default=None)
    plan.add_argument("--baseline-used", default=None)
    plan.add_argument("--current-baseline", default=None)
    plan.add_argument("--preserved-baseline", default=None)
    plan.add_argument("--ratchet-run", action="append", default=None)
    plan.add_argument("--subset-receipt", default=None)
    plan.add_argument("--subset-baseline", default=None)
    plan.add_argument("--gate-log", action="append", nargs=2, metavar=("NAME", "PATH"), default=None)
    plan.add_argument("--promotion-gates", action="store_true")
    plan.add_argument("--no-gates", action="store_true")

    verify = sub.add_parser("verify", help="verify a post-promotion plan receipt")
    verify.add_argument("--root", default=None)
    verify.add_argument("--plan", default=None)
    verify.add_argument("--dev-store", default=None)
    verify.add_argument("--seed-cache", default=None)
    verify.add_argument("--out", default=None)
    verify.add_argument("--recorded-utc", default=None)

    selftest = sub.add_parser("selftest", help="run offline positive and negative controls")
    selftest.add_argument("--root", default=None)
    selftest.add_argument("--out", default=None)
    selftest.add_argument("--keep", action="store_true")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if sys.platform != "darwin" or platform.machine() != "arm64":
        print("refresh: unsupported host %s/%s; scoped to macOS arm64 only"
              % (sys.platform, platform.machine()), file=sys.stderr)
        return 1
    previous = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous[sig] = signal.signal(sig, _handle_signal)
        if args.command == "plan":
            return build_plan(args)
        if args.command == "verify":
            return verify_plan(args)
        if args.command == "selftest":
            return run_selftest(args)
    except RefreshError as error:
        prefix = "refresh-%s" % args.command
        print("%s: ERROR %s" % (prefix, sanitize_text(str(error), resolve_root(args.root))), file=sys.stderr)
        return 1
    except Interrupted as interrupted:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
        prefix = "refresh-%s" % args.command
        print("%s: interrupted by signal %d" % (prefix, interrupted.signum), file=sys.stderr)
        sys.stdout.flush()
        sys.stderr.flush()
        signal.signal(interrupted.signum, signal.SIG_DFL)
        os.kill(os.getpid(), interrupted.signum)
        return 128 + interrupted.signum
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return 2


def _capture_cli(argv):
    import contextlib
    import io
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = main(argv)
    return rc, out.getvalue(), err.getvalue()


def _write_file(path, data, executable=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.write_bytes(data)
    if executable:
        path.chmod(0o755)
    return path


def _git(repo, *argv, env=None):
    command = ["git", "-C", str(repo)] + list(argv)
    proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    if proc.returncode != 0:
        raise RefreshError("fixture git %s failed: %s" % (argv[0], proc.stderr.decode("utf-8", "replace")))
    return proc.stdout.decode("utf-8").strip()


def _seed_manifest(tag, macos_sha, linux_arm_sha, linux_x86_sha):
    return json.dumps({
        "tag": tag,
        "sha256": {
            "linux-arm64": linux_arm_sha,
            "linux-x86_64": linux_x86_sha,
            "macos-arm64": macos_sha,
        },
    }, indent=2, sort_keys=True) + "\n"


FIXTURE_EXPECTED = {
    "stage3_bytes": 11,
    "stage3_sha256": sha256_bytes(b"fixture-stage3"),
    "stage4_bytes": 13,
    "stage4_sha256": sha256_bytes(b"fixture-stage4"),
    "std_store_manifest_sha256": sha256_bytes(b"fixture-std-store-manifest"),
    "std_store_sysroot_k2_bytes": 15,
    "std_store_sysroot_k2_sha256": sha256_bytes(b"fixture-sysroot"),
}


def _fixture_script(expected):
    lines = ["#!/bin/sh", "# Fixture chain constants for refresh selftest."]
    for script_key, canonical_key in SCRIPT_EXPECTED_NAMES.items():
        lines.append("dev_expected_%s=%s" % (script_key, expected[canonical_key]))
    lines.append("exit 0")
    return "\n".join(lines) + "\n"


def _make_fixture(root, tmp):
    repo = tmp / "candidate-git"
    repo.mkdir(parents=True)
    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "Transfusion Fixture",
        "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        "GIT_COMMITTER_NAME": "Transfusion Fixture",
        "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
        "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    })
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True, env=env)
    sha_a = sha256_bytes(b"fixture-seed-v1")
    sha_b = sha256_bytes(b"fixture-seed-v2")
    linux_arm_a = sha256_bytes(b"fixture-linux-arm-v1")
    linux_x86_a = sha256_bytes(b"fixture-linux-x86-v1")
    linux_arm_b = sha256_bytes(b"fixture-linux-arm-v2")
    linux_x86_b = sha256_bytes(b"fixture-linux-x86-v2")
    files_a = {
        "LICENSE": ("fixture license v1\n", False),
        "THIRD-PARTY-NOTICES.md": ("fixture notices v1\n", False),
        "UNICODE-LICENSE.txt": ("fixture unicode v1\n", False),
        "editors/textmate/LICENSE": ("fixture license v1\n", False),
        "package.blood": ("package blood v1\n", False),
        "workspace.blood": ("workspace v1\n", False),
        ".github/release/seed.json": (_seed_manifest("v0.fixture.1", sha_a, linux_arm_a, linux_x86_a), False),
        "tools/bootstrap-members.txt": ("# fixture closure\nstd\ncompiler\n", False),
        "tools/stage-bootstrap-ws.sh": ("#!/bin/sh\necho stage v1\n", True),
        "tools/k2-stage2.sh": ("#!/bin/sh\necho k2 v1\n", True),
        "std/a.blood": ("std a v1\n", False),
        "compiler/main.blood": ("compiler main v1\n", False),
        "compiler/syntax/parser.blood": ("parser v1\n", False),
        "compiler/codegen/target_profile.blood": ("target v1\n", False),
        "docs/guide/ownership.md": ("ownership guide v1\n", False),
        "docs/targets.md": ("targets v1\n", False),
        "docs/guide/effects.md": ("effects guide v1\n", False),
    }
    for rel, (content, executable) in sorted(files_a.items()):
        _write_file(repo / rel, content, executable)
    _git(repo, "add", "-A", env=env)
    _git(repo, "commit", "-q", "-m", "fixture base", env=env)
    commit_a = _git(repo, "rev-parse", "HEAD")
    tree_a = _git(repo, "rev-parse", "HEAD^{tree}")
    fixture = tmp / "fixture-root"
    snapshot = fixture / "upstream/blood"
    shutil.copytree(repo, snapshot, ignore=shutil.ignore_patterns(".git"), copy_function=shutil.copy2)
    scan_a_tree, files_a_scan = scan_tree(snapshot)
    if scan_a_tree != tree_a:
        raise RefreshError("fixture Git tree hash mismatch")
    manifest_a = "# fixture closure\nstd\ncompiler\n"
    deferred_a = deferred_from_manifest("v0.fixture.1", {
        "linux-arm64": linux_arm_a, "linux-x86_64": linux_x86_a, "macos-arm64": sha_a})
    lock = {
        "schema": 1,
        "target": TARGET,
        "host": "fixture host",
        "source": {"repository": "anomalyco/blood", "commit": commit_a, "tree": tree_a},
        "tag": "v0.fixture.1",
        "archive_name": "blood-0.fixture.1-macos-arm64.tar.gz",
        "archive_url": "https://example.invalid/fixture-v1.tar.gz",
        "archive_size": 111,
        "archive_sha256": sha_a,
        "seed_manifest": ".github/release/seed.json",
        "seed_manifest_macos_arm64_sha256": sha_a,
        "deferred": deferred_a,
        "bootstrap": {"xsh_runtime": "fixture-runtime", "xsh_archive_sha256": sha256_bytes(b"xsh")},
    }
    lock_bytes = pretty_json(lock).encode("utf-8")
    _write_file(fixture / "locks/blood.json", lock_bytes)
    _write_file(fixture / "scripts/bootstrap-chain.sh", _fixture_script(FIXTURE_EXPECTED))
    _write_file(fixture / "bootstrap/buildlib-tasks", "fixture launcher\n")
    _write_file(fixture / "bootstrap/buildlib-tasks.lock", "fixture lock\n")
    _write_file(fixture / "build.xsh", "fixture catalog\n")
    _write_file(fixture / "provenance/blood-source.manifest.tsv", "fixture manifest\n")
    _write_file(fixture / "provenance/blood-source.sha256", "fixture sha list\n")
    _write_file(fixture / "provenance/blood-source.executable.txt", "tools/stage-bootstrap-ws.sh\n")
    _write_file(fixture / "provenance/blood-notices.md", "# fixture notices\n")
    _write_file(fixture / "provenance/blood-package-graph.tsv", "package\tdir\nstd\tstd\n")
    _write_file(fixture / "provenance/blood-bootstrap-edges.tsv", "package\tdep\n")
    _write_file(fixture / "provenance/blood-package-classification.tsv", "package\tclass\n")
    prov_dir = fixture / "provenance"
    notice_files = []
    for rel in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt", "editors/textmate/LICENSE"):
        notice_files.append({"path": rel, "sha256": files_a_scan[rel]["sha256"]})
    source_record = {
        "schema": 1,
        "target": TARGET,
        "source": {"repository": "anomalyco/blood", "url": "https://example.invalid/blood",
                   "commit": commit_a, "tree": tree_a, "snapshot": "upstream/blood"},
        "inventory": {"files": len(files_a_scan),
                      "total_bytes": sum(item["bytes"] for item in files_a_scan.values()),
                      "modes": {"100644": sum(1 for item in files_a_scan.values() if item["mode"] == "100644"),
                                "100755": sum(1 for item in files_a_scan.values() if item["mode"] == "100755")},
                      "symlinks": 0, "submodules": 0, "matched_pinned_tree": True},
        "exclusions": [],
        "records": {
            "manifest": {"path": "provenance/blood-source.manifest.tsv",
                         "sha256": sha256_file(prov_dir / "blood-source.manifest.tsv")},
            "sha256": {"path": "provenance/blood-source.sha256",
                       "sha256": sha256_file(prov_dir / "blood-source.sha256")},
            "executables": {"path": "provenance/blood-source.executable.txt",
                            "sha256": sha256_file(prov_dir / "blood-source.executable.txt")},
            "notices": {"path": "provenance/blood-notices.md"},
        },
        "notice_files": notice_files,
    }
    _write_file(prov_dir / "blood-source.json", pretty_json(source_record))
    closure_record = {
        "schema": 1,
        "target": TARGET,
        "source_commit": commit_a,
        "source_tree": tree_a,
        "manifest": "upstream/blood/tools/bootstrap-members.txt",
        "derived_from": "fixture",
        "matches_manifest": True,
        "closure": ["std", "compiler"],
        "listed_in_manifest": ["std", "compiler"],
        "edges": [],
        "classes": {},
        "records": {
            "package_graph": {"path": "provenance/blood-package-graph.tsv",
                              "sha256": sha256_file(prov_dir / "blood-package-graph.tsv")},
            "bootstrap_edges": {"path": "provenance/blood-bootstrap-edges.tsv",
                                "sha256": sha256_file(prov_dir / "blood-bootstrap-edges.tsv")},
            "classification": {"path": "provenance/blood-package-classification.tsv",
                               "sha256": sha256_file(prov_dir / "blood-package-classification.tsv")},
        },
    }
    _write_file(prov_dir / "blood-bootstrap-closure.json", pretty_json(closure_record))

    _write_file(repo / "std/a.blood", "std a v2\n")
    (repo / "compiler/syntax/parser.blood").unlink()
    _write_file(repo / "docs/guide/ownership.md", "ownership guide v2\n")
    _write_file(repo / "LICENSE", "fixture license v2\n")
    _write_file(repo / "pkg/new/package.blood", "package new\n")
    _write_file(repo / "pkg/new/x.blood", "x\n")
    _write_file(repo / "compiler/ownership.blood", "own\n")
    _write_file(repo / "compiler/effects.blood", "effects\n")
    _write_file(repo / "tools/build.sh", "#!/bin/sh\necho build\n")
    _write_file(repo / "docs/targets.md", "targets v2\n")
    _write_file(repo / "compiler/foo_tests.blood", "test\n")
    _write_file(repo / ".github/release/seed.json",
                _seed_manifest("v0.fixture.2", sha_b, linux_arm_b, linux_x86_b))
    _git(repo, "mv", "compiler/main.blood", "compiler/core_main.blood", env=env)
    _git(repo, "add", "-A", env=env)
    _git(repo, "commit", "-q", "-m", "fixture candidate", env=env)
    commit_b = _git(repo, "rev-parse", "HEAD")
    tree_b = _git(repo, "rev-parse", "HEAD^{tree}")
    source_b = tmp / "source-b"
    shutil.copytree(repo, source_b, ignore=shutil.ignore_patterns(".git"), copy_function=shutil.copy2)
    role_record_rel = ".work/tmp/fixture-role.tsv"
    role_text = "devbuild-identity-schema\t1\nhost\tDarwin/arm64\n"
    _write_file(fixture / role_record_rel, role_text)
    return {
        "fixture": fixture,
        "repo": repo,
        "commit_a": commit_a,
        "tree_a": tree_a,
        "commit_b": commit_b,
        "tree_b": tree_b,
        "sha_a": sha_a,
        "sha_b": sha_b,
        "source_b": source_b,
        "files_a": files_a_scan,
        "role_record_rel": role_record_rel,
        "role_identity": sha256_bytes(role_text.encode("utf-8")),
    }


def _fake_identity_record(expected, extra_tag):
    lines = [
        "devbuild-identity-schema\t1",
        "host\tDarwin/arm64",
        "host_cc\tfixture clang",
        "host_sdk\tfixture sdk",
        "input\tupstream/blood-tree\t%s" % sha256_bytes(extra_tag.encode()),
    ]
    for key in IDENTITY_INPUT_ORDER[1:]:
        lines.append("input\t%s\t%s" % (key, sha256_bytes(extra_tag.encode() + key.encode())))
    for key in EXPECTED_KEYS:
        lines.append("expected\t%s\t%s" % (key, expected[key]))
    lines.append("probe\ttransfusion-dev-identity-probe\tabsent")
    return "\n".join(lines) + "\n"


def _build_store_fixture(store, expected, record_text):
    import stat as stat_module
    store = Path(store)
    identity = sha256_bytes(record_text.encode("utf-8"))
    entry = store / "entries" / identity
    std_store = entry / "std-store"
    (std_store / "k2-std").mkdir(parents=True)
    stage4 = entry / "stage4"
    stage4.write_bytes(b"stage4 fixture\n")
    os.chmod(stage4, 0o555)
    sysroot = std_store / "sysroot.k2"
    sysroot.write_bytes(b"sysroot fixture\n")
    os.chmod(sysroot, 0o444)
    pack = std_store / "k2-std/blk"
    pack.write_bytes(b"fixture pack\n")
    os.chmod(pack, 0o444)
    os.chmod(std_store / "k2-std", 0o555)
    os.chmod(std_store, 0o555)
    manifest_lines = [
        "devbuild-store-schema\t1",
        "identity\t%s" % identity,
    ]
    for key in EXPECTED_KEYS:
        manifest_lines.append("%s\t%s" % (key, expected[key]))
    manifest = entry / "manifest.tsv"
    manifest.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    os.chmod(manifest, 0o444)
    os.chmod(entry, 0o555)
    records = store / "identities"
    records.mkdir(parents=True)
    record = records / (identity + ".tsv")
    record.write_text(record_text, encoding="utf-8")
    os.chmod(record, 0o444)
    return identity


def _fixture_expected_digests():
    stage4 = b"stage4 fixture\n"
    sysroot = b"sysroot fixture\n"
    tmp_store = Path(os.environ.get("TMPDIR", "/tmp")) / ("refresh-expected-%d" % os.getpid())
    shutil.rmtree(tmp_store, ignore_errors=True)
    std_root = tmp_store / "std-store"
    (std_root / "k2-std").mkdir(parents=True)
    (std_root / "sysroot.k2").write_bytes(sysroot)
    (std_root / "k2-std/blk").write_bytes(b"fixture pack\n")
    tree_digest = tree_manifest_digest(std_root)
    shutil.rmtree(tmp_store, ignore_errors=True)
    return {
        "stage3_bytes": 11,
        "stage3_sha256": sha256_bytes(b"fixture-stage3"),
        "stage4_bytes": len(stage4),
        "stage4_sha256": sha256_bytes(stage4),
        "std_store_manifest_sha256": tree_digest,
        "std_store_sysroot_k2_bytes": len(sysroot),
        "std_store_sysroot_k2_sha256": sha256_bytes(sysroot),
    }


def _read_only_reset(path):
    path = Path(path)
    if path.is_dir() and not path.is_symlink():
        os.chmod(path, 0o755)
        for current, dirs, files in os.walk(path):
            for name in dirs:
                child = Path(current) / name
                if not child.is_symlink():
                    os.chmod(child, 0o755)
            for name in files:
                child = Path(current) / name
                if not child.is_symlink():
                    os.chmod(child, 0o644)
    elif path.exists() or path.is_symlink():
        os.chmod(path, 0o644)


def run_selftest(args):
    root = resolve_root(args.root)
    tmp = root / ".work/tmp" / ("refresh-selftest-%d" % os.getpid())
    if tmp.exists():
        _read_only_reset(tmp)
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    tmp_rel = tmp.relative_to(root).as_posix()
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": sanitize_text(detail, root)})

    try:
        lock = load_lock(root)
        tree_oid, files = scan_tree(root / "upstream/blood")
        provenance = load_provenance_source(root)
        add("tree-hash/upstream", tree_oid == lock["source"]["tree"] and
            len(files) == provenance["inventory"]["files"],
            "tree=%s files=%d" % (tree_oid, len(files)))

        plan_rel = tmp_rel + "/real-plan.json"
        inv_rel = tmp_rel + "/real-plan-inventory.tsv"
        rc, out, err = _capture_cli(["plan", "--root", str(root), "--out", plan_rel,
                                     "--inventory-out", inv_rel])
        first_bytes = (root / plan_rel).read_bytes() if (root / plan_rel).is_file() else b""
        rc2, _, err2 = _capture_cli(["plan", "--root", str(root), "--out", plan_rel,
                                     "--inventory-out", inv_rel])
        second_bytes = (root / plan_rel).read_bytes() if (root / plan_rel).is_file() else b""
        plan = json.loads(first_bytes.decode("utf-8")) if first_bytes else {}
        add("plan/noop", rc == 0 and rc2 == 0 and plan.get("kind") == "noop" and
            plan.get("diff", {}).get("counts", {}).get("changed_paths") == 0 and
            plan.get("promotion", {}).get("identity", {}).get("dev_store_identity") is not None,
            "kind=%s changed=%s" % (plan.get("kind"), plan.get("diff", {}).get("counts")))
        add("plan/deterministic", first_bytes == second_bytes and bool(first_bytes),
            "sha256=%s" % sha256_bytes(first_bytes))
        add("plan/sanitized", str(root) not in out + err and str(Path.home()) not in out + err,
            "no absolute host paths")
        verify_rel = tmp_rel + "/real-verify.json"
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan", plan_rel,
                                     "--out", verify_rel])
        verify_receipt = json.loads((root / verify_rel).read_text(encoding="utf-8")) \
            if (root / verify_rel).is_file() else {}
        add("verify/noop-pass", rc == 0 and verify_receipt.get("status") == "pass",
            "status=%s problems=%s" % (verify_receipt.get("status"), verify_receipt.get("problems")))

        rc, out, err = _capture_cli(["plan", "--root", str(root), "--candidate-commit", lock["source"]["commit"],
                                     "--archive-sha256", "0" * 64, "--out", tmp_rel + "/mismatch.json"])
        add("plan/same-pin-mismatch", rc == 1 and "same-pin candidate" in err and "archive sha256" in err,
            err.strip().splitlines()[-1] if err.strip() else "no error")
        rc, out, err = _capture_cli(["plan", "--root", str(root), "--candidate-commit", "1" * 40,
                                     "--candidate-tree", "2" * 40, "--seed-tag", "v0.0.23",
                                     "--archive-size", "1", "--archive-sha256", "3" * 64,
                                     "--out", tmp_rel + "/no-source.json"])
        add("plan/no-source-fails-closed", rc == 1 and "fail closed" in err and "candidate-git" in err,
            err.strip().splitlines()[-1] if err.strip() else "no error")

        fixture = _make_fixture(root, tmp)
        fixture_root = fixture["fixture"]
        fake_identity = fixture["role_identity"]
        role_record = fixture["role_record_rel"]
        git_out = ".work/tmp/git-plan.json"
        git_inv = ".work/tmp/git-inventory.tsv"
        rc, out, err = _capture_cli([
            "plan", "--root", str(fixture_root), "--candidate-commit", fixture["commit_b"],
            "--candidate-tree", fixture["tree_b"], "--candidate-git", str(fixture["repo"]),
            "--archive-size", "222", "--identity-record", role_record,
            "--out", git_out, "--inventory-out", git_inv, "--no-gates",
        ])
        git_failed = rc != 0
        if git_failed:
            add("plan/fixture-git", False, sanitize_text(err.strip() or out.strip(), fixture_root))
            git_plan = {}
        else:
            git_plan = json.loads((fixture_root / git_out).read_text(encoding="utf-8"))
            counts = git_plan["diff"]["counts"]
            drift = git_plan["drift"]["classes"]
            expected_counts = {"changed_paths": 13, "added": 6, "modified": 5, "removed": 1,
                               "renamed": 1, "type_changed": 0, "copied": 0}
            ok = git_plan["kind"] == "candidate" and git_plan["candidate"]["tree_verified"] and \
                git_plan["candidate"]["source_mode"] == "git-dir" and counts == expected_counts and \
                drift["package"]["count"] == 1 and drift["abi"]["count"] == 0 and \
                drift["ownership"]["count"] == 2 and drift["effect"]["count"] == 1 and \
                drift["syntax"]["count"] == 1 and drift["guide"]["count"] == 2 and \
                drift["build"]["count"] == 2 and drift["target"]["count"] == 1 and \
                drift["test-inventory"]["count"] == 1 and drift["notices"]["changed"] is True and \
                git_plan["bootstrap_closure"]["matches_current"] is False and \
                git_plan["bootstrap_closure"]["candidate"]["packages"] == ["std", "compiler"] and \
                git_plan["rollback"]["current_pin"]["commit"] == fixture["commit_a"] and \
                git_plan["rollback"]["current_pin"]["dev_identity"] == fake_identity and \
                HEX64_RE.match(git_plan["dev_store"]["current_tree_identity"]) is not None and \
                len(git_plan["diff"]["renames"]) == 1 and git_plan["promotion"] is None
            add("plan/fixture-git", ok, "counts=%s drift=%s" % (counts, {k: drift[k]["count"] for k in
                ("package", "abi", "ownership", "effect", "syntax", "guide", "build", "target",
                 "test-inventory")}))
            git_bytes = (fixture_root / git_out).read_bytes()
            rc, _, _ = _capture_cli([
                "plan", "--root", str(fixture_root), "--candidate-commit", fixture["commit_b"],
                "--candidate-tree", fixture["tree_b"], "--candidate-git", str(fixture["repo"]),
                "--archive-size", "222", "--identity-record", role_record,
                "--out", git_out, "--inventory-out", git_inv, "--no-gates",
            ])
            add("plan/fixture-git-deterministic",
                rc == 0 and (fixture_root / git_out).read_bytes() == git_bytes,
                "sha256=%s" % sha256_bytes(git_bytes))
        rc, out, err = _capture_cli([
            "plan", "--root", str(fixture_root), "--candidate-commit", fixture["commit_b"],
            "--candidate-tree", fixture["tree_b"], "--candidate-git", str(fixture["repo"]),
            "--archive-size", "222", "--archive-sha256", "4" * 64,
            "--identity-record", role_record, "--out", ".work/tmp/bad-seed.json",
            "--no-gates",
        ])
        add("plan/fixture-seed-mismatch", rc == 1 and "does not match candidate seed manifest" in err,
            err.strip().splitlines()[-1] if err.strip() else "no error")
        src_out = ".work/tmp/source-plan.json"
        src_inv = ".work/tmp/source-inventory.tsv"
        rc, out, err = _capture_cli([
            "plan", "--root", str(fixture_root), "--candidate-commit", fixture["commit_b"],
            "--candidate-tree", fixture["tree_b"], "--candidate-source", str(fixture["source_b"]),
            "--archive-size", "222", "--identity-record", role_record,
            "--out", src_out, "--inventory-out", src_inv, "--no-gates",
        ])
        source_plan = json.loads((fixture_root / src_out).read_text(encoding="utf-8")) \
            if rc == 0 and (fixture_root / src_out).is_file() else {}
        ok = rc == 0 and source_plan.get("kind") == "candidate" and \
            source_plan.get("candidate", {}).get("source_mode") == "source-tree" and \
            not git_failed and source_plan.get("diff", {}).get("counts") == git_plan.get("diff", {}).get("counts")
        add("plan/fixture-source", ok, "counts=%s" % source_plan.get("diff", {}).get("counts"))
        fixture_tree_identity = compute_dev_identity(fixture_root, script_expected_digests(fixture_root))[0] \
            if fixture_root.is_dir() else None
        add("plan/current-tree-identity", bool(git_plan) and
            git_plan.get("dev_store", {}).get("current_tree_identity") == fixture_tree_identity,
            "identity=%s" % (git_plan.get("dev_store", {}).get("current_tree_identity")))
        bad_source = tmp / "source-bad"
        shutil.copytree(fixture["source_b"], bad_source, copy_function=shutil.copy2)
        with open(bad_source / "std/a.blood", "ab") as handle:
            handle.write(b"tamper\n")
        rc, out, err = _capture_cli([
            "plan", "--root", str(fixture_root), "--candidate-commit", fixture["commit_b"],
            "--candidate-tree", fixture["tree_b"], "--candidate-source", str(bad_source),
            "--archive-size", "222", "--identity-record", role_record,
            "--out", ".work/tmp/bad-source.json", "--no-gates",
        ])
        add("plan/fixture-source-tamper", rc == 1 and "does not match candidate tree" in err,
            err.strip().splitlines()[-1] if err.strip() else "no error")
        rc, out, err = _capture_cli(["verify", "--root", str(fixture_root), "--plan", git_out,
                                     "--out", ".work/tmp/candidate-verify.json"])
        candidate_verify_path = fixture_root / ".work/tmp/candidate-verify.json"
        candidate_receipt = json.loads(candidate_verify_path.read_text(encoding="utf-8")) \
            if candidate_verify_path.is_file() else {}
        add("verify/candidate-plan-rejected", rc == 1 and candidate_receipt.get("status") == "fail" and
            any("pre-promotion" in problem for problem in candidate_receipt.get("problems", [])),
            "status=%s" % candidate_receipt.get("status"))

        expected = _fixture_expected_digests()
        record_text = _fake_identity_record(expected, "fixture-identity")
        store_rel = tmp_rel + "/fixture-store"
        identity = _build_store_fixture(root / store_rel, expected, record_text)
        problems, fields = verify_store_entry(root / store_rel, identity, expected=expected,
                                              identity_record_bytes=record_text.encode("utf-8"))
        add("store/pristine-accepted", not problems and fields is not None,
            "identity=%s" % identity)
        other_expected = dict(expected)
        other_expected["stage4_sha256"] = "0" * 64
        problems, _ = verify_store_entry(root / store_rel, identity, expected=other_expected)
        add("store/expected-mismatch-rejected", any("does not match pinned expected" in item for item in problems),
            "; ".join(problems[:2]))

        def fresh_store(name):
            target = tmp / name
            ident = _build_store_fixture(target, expected, record_text)
            return target, ident

        target, ident = fresh_store("store-writable")
        os.chmod(target / "entries" / ident / "stage4", 0o755)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/writable-rejected", any("writable" in item for item in problems), "; ".join(problems[:2]))

        target, ident = fresh_store("store-stage4-tamper")
        stage4 = target / "entries" / ident / "stage4"
        os.chmod(stage4, 0o755)
        with open(stage4, "ab") as handle:
            handle.write(b"x")
        os.chmod(stage4, 0o555)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/stage4-tamper-rejected", any("stage4 bytes/sha256" in item for item in problems),
            "; ".join(problems[:2]))

        target, ident = fresh_store("store-extra-file")
        entry_dir = target / "entries" / ident
        os.chmod(entry_dir, 0o755)
        extra = entry_dir / "extra"
        extra.write_bytes(b"extra")
        os.chmod(extra, 0o444)
        os.chmod(entry_dir, 0o555)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/extra-entry-rejected", any("top-level entries" in item for item in problems),
            "; ".join(problems[:2]))

        target, ident = fresh_store("store-std-tamper")
        pack = target / "entries" / ident / "std-store/k2-std/blk"
        os.chmod(pack, 0o644)
        pack.write_bytes(b"fixture pack tampered\n")
        os.chmod(pack, 0o444)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/std-store-tamper-rejected",
            any("std-store tree manifest digest" in item for item in problems), "; ".join(problems[:2]))

        target, ident = fresh_store("store-symlink")
        entry = target / "entries" / ident
        moved = target / "entries" / (ident + ".real")
        os.chmod(target / "entries", 0o755)
        os.rename(entry, moved)
        os.symlink(moved.name, entry)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/symlink-rejected", any("missing or a symlink" in item for item in problems),
            "; ".join(problems[:2]))

        target, ident = fresh_store("store-missing-record")
        os.chmod(target / "identities", 0o755)
        os.unlink(target / "identities" / (ident + ".tsv"))
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/missing-identity-record-rejected",
            any("identity record is missing" in item for item in problems), "; ".join(problems[:2]))

        target, ident = fresh_store("store-record-tamper")
        record_path = target / "identities" / (ident + ".tsv")
        os.chmod(record_path, 0o644)
        with open(record_path, "ab") as handle:
            handle.write(b"\n")
        os.chmod(record_path, 0o444)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/identity-record-tamper-rejected",
            any("identity record sha256" in item for item in problems), "; ".join(problems[:2]))

        target, ident = fresh_store("store-missing-entry")
        _read_only_reset(target / "entries" / ident)
        shutil.rmtree(target / "entries" / ident)
        problems, _ = verify_store_entry(target, ident, expected=expected)
        add("store/missing-entry-rejected", any("missing or a symlink" in item for item in problems),
            "; ".join(problems[:2]))

        plan_copy = root / tmp_rel / "plan-tamper-input.json"
        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["inputs"]["digest"] = "0" * 64
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-input.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-input.json").read_text(encoding="utf-8"))
        add("verify/tampered-plan-input-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "inputs/working-tree" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))

        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["promotion"]["gates"]["oracles"][0]["sha256"] = "0" * 64
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-gate.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-gate.json").read_text(encoding="utf-8"))
        add("verify/tampered-plan-gate-digest-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "gates/receipts" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))

        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["promotion"]["gates"]["frontier"]["expected_matched_sha256"] = "0" * 64
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-frontier.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-frontier.json").read_text(encoding="utf-8"))
        add("verify/tampered-frontier-digest-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "gates/receipts" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))

        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["rollback"]["preserved"] = [{"tag": "v0.0.19", "commit": "1" * 40,
                                               "dev_identity": "2" * 64}]
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-rollback.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-rollback.json").read_text(encoding="utf-8"))
        add("verify/missing-rollback-entry-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "rollback/preserved" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))

        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["promotion"]["identity"]["dev_store_identity"] = "0" * 64
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-identity.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-identity.json").read_text(encoding="utf-8"))
        add("verify/tampered-identity-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "dev-store/entry" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))

        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["dev_store"]["current_tree_identity"] = "0" * 64
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-current-tree.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-current-tree.json").read_text(encoding="utf-8"))
        add("verify/tampered-current-tree-identity-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "dev-store/current-tree" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))

        tampered = json.loads(first_bytes.decode("utf-8"))
        tampered["promotion"]["gates"]["current_baseline"]["expected_matched_sha256"] = "0" * 64
        plan_copy.write_text(pretty_json(tampered), encoding="utf-8")
        rc, out, err = _capture_cli(["verify", "--root", str(root), "--plan",
                                     tmp_rel + "/plan-tamper-input.json",
                                     "--out", tmp_rel + "/verify-tamper-current-baseline.json"])
        receipt = json.loads((root / tmp_rel / "verify-tamper-current-baseline.json").read_text(encoding="utf-8"))
        add("verify/tampered-current-baseline-rejected", rc == 1 and receipt["status"] == "fail" and
            any(item["name"] == "gates/receipts" and not item["ok"] for item in receipt["checks"]),
            "; ".join(receipt["problems"][:2]))
    finally:
        if not args.keep:
            _read_only_reset(tmp)
            shutil.rmtree(tmp, ignore_errors=True)

    summary = {
        "schema": SCHEMA_SELFTEST,
        "scope": SCOPE,
        "ok": all(item["ok"] for item in checks),
        "counts": {"total": len(checks), "passed": sum(1 for item in checks if item["ok"]),
                   "failed": sum(1 for item in checks if not item["ok"])},
        "checks": checks,
    }
    if args.out:
        write_json(resolve_under(root, args.out), summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
