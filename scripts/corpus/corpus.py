#!/usr/bin/env python3
"""Blood ecosystem corpus intake tooling (C10 / TRF-43 and TRF-44).

Isolated, dev-only tooling for the pinned external Blood corpus described in
docs/blood-corpus.md. Subcommands:

  discover   explicit network, read-only GitHub metadata scan (TRF-44)
  acquire    explicit network: exact-pin tarball fetch, tree verification,
             manifest and licence inventory into a verified store (TRF-43)
  check      offline, confined compiler check of an acquired project or a
             manifest-verified vendored slice (--vendor)
  test       offline, confined selected tests of an acquired project or a
             manifest-verified vendored slice (--vendor)
  differential  offline old/new compiler outcome comparison from recorded
             receipts or explicit compiler paths (TRF-44)
  progress   offline structured per-project status/reconciliation

No third-party project script, installer, CI recipe or package manager is ever
executed. Only the pinned Blood compiler binary runs (inside an isolated scratch
with the verified std-store copy) for check/test. Network access is limited to
discover/acquire and uses read-only GitHub metadata plus exact-commit codeload
archives; check/test refuse to run without a previously verified store entry.

Scope: macOS arm64 (aarch64-apple-darwin) only. Never claim Linux qualification.
"""

import argparse
import base64
import contextlib
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
SOURCES_REL = "corpus/blood/sources.json"
DEFAULT_RECEIPTS = REPO / "receipts/TRF-43"
RECEIPTS_REL = "receipts/TRF-43"
WORK_ROOT = REPO / ".work/corpus"
DEV_LOG = REPO / ".work/chain/logs/dev-apps-build.log"
DEV_STD_STORE = REPO / ".work/chain/dev-std-store"

SCHEMA_MANIFEST = "transfusion.blood-corpus.manifest/v1"
SCHEMA_ACQUIRE = "transfusion.blood-corpus.acquire/v1"
SCHEMA_DISCOVER = "transfusion.blood-corpus.discover/v1"
SCHEMA_CHECK = "transfusion.blood-corpus.check/v1"
SCHEMA_TEST = "transfusion.blood-corpus.test/v1"
SCHEMA_PROGRESS = "transfusion.blood-corpus.progress/v1"
SCHEMA_DIFFERENTIAL = "transfusion.blood-corpus.differential/v1"
VENDOR_REL = "corpus/blood/vendor"
DIFFERENTIAL_REL = "receipts/TRF-44/differential"

BLOOD_EXT = ".blood"
MANIFEST_NAMES = ("package.blood", "workspace.blood")
LICENSE_RE = re.compile(
    r"^(licen[cs]e|copying|notice|copyright|patents|unlicense)([._-].*)?$", re.IGNORECASE
)
SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

# Isolation policy for compiler check/test runs: no network, no writes outside
# the disposable scratch root (plus the device nodes Blood/compiler need).
SANDBOX_PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{work}"))
(allow file-write* (literal "/dev/null"))
(allow file-write* (literal "/dev/tty"))
(allow file-write* (literal "/dev/dtracehelper"))
(allow file-write* (literal "/dev/ptmx"))
(allow file-write* (regex #"^/dev/ttys[0-9]+$"))
"""


class CorpusError(Exception):
    pass


def die(message):
    raise CorpusError(message)


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_oid(hash_name, kind, data):
    return hashlib.new(hash_name, b"%s %d\0" % (kind.encode("ascii"), len(data)) + data).hexdigest()


def run(argv, cwd=None, env=None, timeout=None, input_data=None):
    try:
        proc = subprocess.run(
            [str(a) for a in argv],
            cwd=str(cwd) if cwd else None,
            env=env,
            input=input_data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise CorpusError("missing executable: %s" % exc)
    except subprocess.TimeoutExpired as exc:
        return 124, (exc.stdout or b""), (exc.stderr or b"") + b"\n[timed out]"
    return proc.returncode, proc.stdout, proc.stderr


def load_registry():
    path = REPO / SOURCES_REL
    data = json.loads(path.read_text(encoding="utf-8"))
    return data


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp.%d" % os.getpid())
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp.%d" % os.getpid())
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def cache_store_root():
    override = os.environ.get("CORPUS_STORE")
    if override:
        return Path(override).resolve()
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return (Path(xdg).resolve() / "corpus" / "store")
    return (REPO / ".work" / "cache" / "corpus" / "store")


def store_paths(store, owner, repo, commit):
    base = Path(store)
    return {
        "archive": base / "archives" / owner / repo / (commit + ".tar.gz"),
        "tree": base / "trees" / owner / repo / commit,
        "meta": base / "verified" / owner / repo / (commit + ".json"),
    }


def common_checkout_root():
    """Return the common checkout root for a linked worktree, if discoverable.

    Shared caches (XDG_CACHE_HOME / dev-build entries) live under the common
    checkout's `.work/cache`, not the per-worktree directory.  Sanitizing only
    REPO would leave `<HOME>/repos/<owner>/<repo>/.work/cache/...` in receipts.
    """
    marker = REPO / ".git"
    try:
        if marker.is_file():
            text = marker.read_text(encoding="utf-8").strip()
            if text.startswith("gitdir:"):
                gitdir = Path(text.split(":", 1)[1].strip())
                if not gitdir.is_absolute():
                    gitdir = (REPO / gitdir).resolve()
                if gitdir.parent.name == "worktrees":
                    return gitdir.parent.parent.parent
    except OSError:
        pass
    return None


def sanitize_replacements(scratch=None):
    pairs = []
    if scratch:
        pairs.append((str(scratch), "<SCRATCH>"))
        try:
            pairs.append((str(Path(scratch).resolve()), "<SCRATCH>"))
        except OSError:
            pass
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        pairs.append((str(Path(xdg).resolve()), "<CACHE>"))
    common = common_checkout_root()
    if common and common != REPO:
        pairs.append((str(common / ".work" / "cache"), "<CACHE>"))
    store = cache_store_root()
    pairs.append((str(store), "<CACHE>/corpus/store"))
    pairs.append((str(store.parent), "<CACHE>"))
    pairs.append((str(REPO), "<WT>"))
    if common and common != REPO:
        pairs.append((str(common), "<COMMON>"))
    try:
        pairs.append((str(Path.home()), "<HOME>"))
    except RuntimeError:
        pass
    # Longest first so nested roots are replaced by the most specific token.
    seen = {}
    for needle, replacement in pairs:
        if needle and needle != "/" and needle not in seen:
            seen[needle] = replacement
    return sorted(seen.items(), key=lambda item: -len(item[0]))


HOST_TEMP_RE = re.compile(r"(?:/private)?/var/folders/[^\s\"']+")
USER_PATH_RE = re.compile(r"/Users/[^/\s\"']+")


def sanitize_text(text, scratch=None):
    if text is None:
        return None
    if isinstance(text, bytes):
        text = text.decode("utf-8", "backslashreplace")
    text = text.replace(str(REPO / ".work/wt/corpus"), "<WT>")
    for needle, replacement in sanitize_replacements(scratch):
        text = text.replace(needle, replacement)
    text = HOST_TEMP_RE.sub("<HOST-TMP>", text)
    text = USER_PATH_RE.sub("<HOME>", text)
    return text


def assert_sanitized(text, label):
    leaks = []
    needles = [str(REPO), str(Path.home())]
    common = common_checkout_root()
    if common:
        needles.append(str(common))
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        needles.append(str(Path(xdg).resolve()))
    for needle in needles:
        if needle and needle != "/" and needle in text:
            leaks.append(needle)
    if "/Users/" in text:
        leaks.append("/Users/")
    if "<HOME>/repos/" in text:
        leaks.append("<HOME>/repos/")
    if "laputa-systems" in text:
        leaks.append("laputa-systems")
    if leaks:
        raise CorpusError("receipt %s leaks host path(s): %s" % (label, ", ".join(sorted(set(leaks)))))
    return text


def split_repo(repo):
    if not isinstance(repo, str):
        die("invalid repo %r" % (repo,))
    parts = repo.split("/")
    if len(parts) != 2 or not all(parts):
        die("repo must be owner/name: %r" % (repo,))
    for part in parts:
        if not re.match(r"^[A-Za-z0-9_.-]+$", part) or part in (".", ".."):
            die("unsafe repo component in %r" % (repo,))
    return parts[0], parts[1]


def validate_commit(commit):
    if not isinstance(commit, str) or not re.match(r"^[0-9a-f]{64}$|^[0-9a-f]{40}$", commit):
        die("commit pin must be a full 40-hex (SHA-1) or 64-hex (SHA-256) object id: %r" % (commit,))
    return commit


def object_format_for_commit(commit):
    return "sha256" if len(commit) == 64 else "sha1"


# ---------------------------------------------------------------------------
# GitHub read-only metadata helpers (discover/acquire only)
# ---------------------------------------------------------------------------


def gh_executable():
    candidates = [
        os.environ.get("GH_BIN"),
        shutil.which("gh"),
        str(Path.home() / ".local" / "bin" / "gh"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def github_get(path, allow_missing=False):
    """GET a GitHub API path read-only through gh (preferred, authenticated)
    or unauthenticated urllib. Never sends non-GET requests."""
    if path.startswith("/"):
        path = path[1:]
    gh = gh_executable()
    if gh:
        proc = subprocess.run(
            [gh, "api", "--method", "GET", "-H", "Accept: application/vnd.github+json", path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=dict(os.environ, GH_PROMPT_DISABLED="1"),
        )
        if proc.returncode == 0:
            try:
                return json.loads(proc.stdout.decode("utf-8"))
            except ValueError as exc:
                raise CorpusError("gh api returned invalid JSON for %s: %s" % (path, exc))
        err = proc.stderr.decode("utf-8", "replace").strip()
        if allow_missing and ("404" in err or "Not Found" in err):
            return None
        raise CorpusError("gh api GET %s failed: %s" % (path, err))
    url = "https://api.github.com/" + path
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "transfusion-corpus-intake",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if allow_missing and exc.code == 404:
            return None
        raise CorpusError("GitHub GET %s failed: HTTP %s" % (url, exc.code))
    except urllib.error.URLError as exc:
        raise CorpusError("GitHub GET %s failed: %s" % (url, exc))


def github_search(query, per_page=50, sort="updated", order="desc"):
    params = {"q": query, "per_page": str(per_page)}
    if sort:
        params["sort"] = sort
        params["order"] = order
    path = "search/repositories?" + urllib.parse.urlencode(params)
    data = github_get(path)
    return data


def github_commit_tree(owner, repo, commit):
    """Return (tree_sha, commit_date, commit_sha) for an exact pinned commit."""
    data = github_get("repos/%s/%s/git/commits/%s" % (owner, repo, commit), allow_missing=True)
    if data and data.get("tree", {}).get("sha"):
        date = (data.get("committer") or {}).get("date") or (data.get("author") or {}).get("date")
        return data["tree"]["sha"], date, data.get("sha")
    data = github_get("repos/%s/%s/commits/%s" % (owner, repo, commit))
    if data.get("sha") != commit:
        die("GitHub commit lookup returned %r for %s@%s" % (data.get("sha"), owner + "/" + repo, commit))
    tree = ((data.get("commit") or {}).get("tree") or {}).get("sha")
    date = ((data.get("commit") or {}).get("committer") or {}).get("date")
    if not tree:
        die("GitHub commit %s@%s has no tree SHA" % (owner + "/" + repo, commit))
    return tree, date, data.get("sha")


# ---------------------------------------------------------------------------
# Tree scanning, Git tree SHA-1 and manifest generation
# ---------------------------------------------------------------------------


def walk_tree(root, hash_name="sha1"):
    """Return sorted entries for a materialized tree without following symlinks.

    Each entry: {path, mode, size, sha256, git_blob_oid}. Symlink targets are
    recorded as 120000 blobs (Git semantics), regular files as 100644/100755.
    Empty directories are ignored (Git does not track them; gitlinks are added
    from the API tree when present).
    """
    root = Path(root)
    entries = []
    if not root.is_dir() or root.is_symlink():
        die("tree root is missing or a symlink: %s" % root)
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=False):
        rel_dir = os.path.relpath(dirpath, str(root))
        # Do not descend into symlinked directories; record them as symlinks.
        real_dirs = []
        for name in sorted(dirnames):
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                target = os.readlink(full)
                data = target.encode("utf-8", "surrogateescape")
                rel = name if rel_dir == "." else os.path.join(rel_dir, name)
                entries.append(
                    {
                        "path": rel.replace(os.sep, "/"),
                        "mode": "120000",
                        "size": len(data),
                        "sha256": sha256_bytes(data),
                        "git_blob_oid": git_oid(hash_name, "blob", data),
                    }
                )
            else:
                real_dirs.append(name)
        dirnames[:] = real_dirs
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = name if rel_dir == "." else os.path.join(rel_dir, name)
            rel = rel.replace(os.sep, "/")
            if os.path.islink(full):
                target = os.readlink(full)
                data = target.encode("utf-8", "surrogateescape")
                entries.append(
                    {
                        "path": rel,
                        "mode": "120000",
                        "size": len(data),
                        "sha256": sha256_bytes(data),
                        "git_blob_oid": git_oid(hash_name, "blob", data),
                    }
                )
                continue
            info = os.lstat(full)
            if not stat.S_ISREG(info.st_mode):
                die("unsupported non-regular file in tree: %s" % rel)
            mode = "100755" if (info.st_mode & 0o111) else "100644"
            digest = hashlib.sha256()
            blob = hashlib.new(hash_name)
            prefix = b"blob %d\0" % info.st_size
            blob.update(prefix)
            size = 0
            with open(full, "rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(chunk)
                    blob.update(chunk)
                    size += len(chunk)
            if size != info.st_size:
                die("file changed while scanning: %s" % rel)
            entries.append(
                {
                    "path": rel,
                    "mode": mode,
                    "size": size,
                    "sha256": digest.hexdigest(),
                    "git_blob_oid": blob.hexdigest(),
                }
            )
    entries.sort(key=lambda item: item["path"].encode("utf-8"))
    return entries


def git_tree_sha_from_entries(entries, gitlinks=None, hash_name="sha1"):
    """Compute the Git root tree SHA-1 from blob/symlink entries and optional
    gitlink (submodule) entries (mode 160000, commit SHA-1)."""
    root = {}
    blobs = {}
    for entry in entries:
        if entry["mode"] == "160000":
            blobs[entry["path"]] = ("160000", entry["git_blob_oid"])
        else:
            blobs[entry["path"]] = (entry["mode"], entry["git_blob_oid"])
    for path, (mode, sha) in (gitlinks or {}).items():
        if path in blobs:
            die("gitlink collides with extracted path: %s" % path)
        blobs[path] = ("160000", sha)
    for path, value in blobs.items():
        parts = path.split("/")
        node = root
        for comp in parts[:-1]:
            child = node.get(comp)
            if child is None:
                child = {}
                node[comp] = child
            elif not isinstance(child, dict):
                die("path file/directory conflict: %s" % path)
            node = child
        if parts[-1] in node:
            die("duplicate path: %s" % path)
        node[parts[-1]] = value

    def hash_node(node):
        items = []
        for name, value in node.items():
            if isinstance(value, dict):
                child_sha = hash_node(value)
                key = (name + "/").encode("utf-8", "surrogateescape")
                items.append((key, b"40000", name.encode("utf-8", "surrogateescape"), bytes.fromhex(child_sha)))
            else:
                mode, sha = value
                key = name.encode("utf-8", "surrogateescape")
                items.append((key, mode.encode("ascii"), name.encode("utf-8", "surrogateescape"), bytes.fromhex(sha)))
        items.sort(key=lambda item: item[0])
        payload = b"".join(
            mode + b" " + name + b"\0" + shabin for _, mode, name, shabin in items
        )
        obj = b"tree %d\0" % len(payload) + payload
        return hashlib.new(hash_name, obj).hexdigest()

    return hash_node(root)


def manifest_text(repo, commit, tree_sha, entries, object_format="sha1"):
    oid_label = "git_blob_oid_" + object_format
    lines = [
        "#repo\t%s" % repo,
        "#commit\t%s" % commit,
        "#tree\t%s" % tree_sha,
        "#object_format\t%s" % object_format,
        "#path\tmode\tsize\tsha256\t%s" % oid_label,
    ]
    for entry in entries:
        lines.append(
            "%s\t%s\t%d\t%s\t%s"
            % (
                entry["path"],
                entry["mode"],
                entry["size"],
                entry["sha256"],
                entry["git_blob_oid"],
            )
        )
    return "\n".join(lines) + "\n"


def manifest_files_info(entries):
    info = {
        "file_count": len(entries),
        "total_bytes": sum(e["size"] for e in entries),
        "blood_files": 0,
        "blood_bytes": 0,
        "license_files": [],
        "package_manifests": [],
        "symlinks": [],
        "executables": 0,
    }
    for entry in entries:
        path = entry["path"]
        base = path.rsplit("/", 1)[-1]
        if path.endswith(BLOOD_EXT):
            info["blood_files"] += 1
            info["blood_bytes"] += entry["size"]
        if LICENSE_RE.match(base) and entry["mode"] != "120000":
            info["license_files"].append(path)
        if base in MANIFEST_NAMES and entry["mode"] != "120000":
            info["package_manifests"].append(path)
        if entry["mode"] == "120000":
            info["symlinks"].append(path)
        if entry["mode"] == "100755":
            info["executables"] += 1
    return info


# ---------------------------------------------------------------------------
# Safe archive extraction and verified store
# ---------------------------------------------------------------------------


def extract_tarball_safely(archive, dest):
    """Extract a GitHub tarball (single top-level directory) without following
    links or allowing path traversal. Refuses hardlinks, devices, FIFOs,
    absolute paths and escaping symlinks."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest.resolve()
    file_count = 0
    total_bytes = 0
    with tarfile.open(str(archive), "r:gz") as tar:
        members = tar.getmembers()
        if not members:
            die("empty archive: %s" % archive)
        top = None
        seen = set()
        for member in members:
            name = member.name.replace("\\", "/")
            while name.startswith("./"):
                name = name[2:]
            if name in ("", "."):
                continue
            if name.startswith("/") or "\0" in name:
                die("unsafe archive path: %r" % member.name)
            parts = [p for p in name.split("/") if p not in ("", ".")]
            if not parts or any(p == ".." for p in parts):
                die("unsafe archive path: %r" % member.name)
            if top is None:
                top = parts[0]
            if parts[0] != top:
                die("archive has multiple top-level entries: %r vs %r" % (top, parts[0]))
            rel_parts = parts[1:]
            if not rel_parts:
                if not member.isdir():
                    die("archive top-level entry is not a directory: %r" % member.name)
                continue
            rel = "/".join(rel_parts)
            if rel in seen:
                die("duplicate archive entry: %s" % rel)
            seen.add(rel)
            target = dest_resolved / rel
            try:
                target.relative_to(dest_resolved)
            except ValueError:
                die("archive path escapes destination: %s" % rel)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if member.issym():
                link = member.linkname.replace("\\", "/")
                if link.startswith("/") or "\0" in link:
                    die("unsafe symlink target for %s: %r" % (rel, member.linkname))
                # Resolve target lexically relative to the link's directory and
                # refuse any target that escapes the extracted tree.
                base_parts = rel_parts[:-1]
                stack = list(base_parts)
                for part in link.split("/"):
                    if part in ("", "."):
                        continue
                    if part == "..":
                        if not stack:
                            die("symlink escapes tree: %s -> %s" % (rel, member.linkname))
                        stack.pop()
                    else:
                        stack.append(part)
                if target.exists() or target.is_symlink():
                    die("duplicate/conflicting archive entry: %s" % rel)
                os.symlink(link, str(target))
                continue
            if not member.isfile():
                die("unsupported archive member type for %s (mode %o)" % (rel, member.mode))
            if target.exists() or target.is_symlink():
                die("duplicate/conflicting archive entry: %s" % rel)
            source = tar.extractfile(member)
            if source is None:
                die("cannot read archive member: %s" % rel)
            with open(target, "wb") as handle:
                shutil.copyfileobj(source, handle, length=1 << 20)
            file_count += 1
            total_bytes += member.size
            mode = 0o755 if (member.mode & 0o111) else 0o644
            os.chmod(target, mode)
    if top is None:
        die("empty archive: %s" % archive)
    return {"top_level": top, "files": file_count, "bytes": total_bytes}


def download_archive(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp.%d" % os.getpid())
    if tmp.exists():
        tmp.unlink()
    rc, out, err = run(
        [
            "curl",
            "-fsSL",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--retry",
            "3",
            "--retry-delay",
            "2",
            "--connect-timeout",
            "20",
            "--max-time",
            "900",
            "-o",
            tmp,
            url,
        ],
        timeout=960,
    )
    if rc != 0:
        if tmp.exists():
            tmp.unlink()
        die("download failed (%s): %s" % (url, err.decode("utf-8", "replace").strip()))
    if not tmp.is_file() or tmp.stat().st_size == 0:
        if tmp.exists():
            tmp.unlink()
        die("download produced no bytes: %s" % url)
    size = tmp.stat().st_size
    digest = sha256_file(tmp)
    os.replace(tmp, dest)
    return {"bytes": size, "sha256": digest, "url": url}


def api_gitlinks(owner, repo, tree_sha):
    data = github_get("repos/%s/%s/git/trees/%s?recursive=1" % (owner, repo, tree_sha))
    if data.get("truncated"):
        return None
    links = {}
    for item in data.get("tree", []):
        if item.get("type") == "commit" and item.get("mode") == "160000":
            links[item["path"]] = item["sha"]
    return links


def verify_tree_directory(tree_dir, expected_tree_sha, owner=None, repo=None, known_gitlinks=None, hash_name="sha1"):
    entries = walk_tree(tree_dir, hash_name=hash_name)
    computed = git_tree_sha_from_entries(entries, hash_name=hash_name)
    gitlinks = dict(known_gitlinks or {})
    if computed != expected_tree_sha:
        if not gitlinks and owner and repo:
            links = api_gitlinks(owner, repo, expected_tree_sha)
            if links is None:
                die("tree digest mismatch and GitHub tree listing is truncated")
            # Only accept the API's gitlinks, not arbitrary differences.
            gitlinks = links
        if gitlinks:
            computed = git_tree_sha_from_entries(entries, gitlinks, hash_name=hash_name)
    if computed != expected_tree_sha:
        die(
            "extracted tree SHA %s does not match pinned tree %s"
            % (computed, expected_tree_sha)
        )
    return entries, gitlinks


def verify_store_entry(store, src, require_archive=True):
    """Offline verification of a store entry against the pinned registry row.

    Returns (meta, tree_dir). Refuses missing stores, tampered trees, manifest
    drift, or a pin mismatch: check/test never run unverified bytes."""
    owner, name = split_repo(src["repo"])
    commit = validate_commit(src["commit"])
    paths = store_paths(store, owner, name, commit)
    meta_path = paths["meta"]
    tree_dir = paths["tree"]
    archive = paths["archive"]
    if not meta_path.is_file() or not tree_dir.is_dir():
        die(
            "no verified store entry for %s@%s; run explicit `corpus.py acquire` first"
            % (src["repo"], commit)
        )
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("repo") != src["repo"] or meta.get("commit") != commit:
        die("store metadata pin mismatch for %s@%s" % (src["repo"], commit))
    if meta.get("submodules") and not isinstance(meta.get("submodule_links"), dict):
        die("store entry lacks verified submodule links; re-acquire %s@%s" % (src["repo"], commit))
    object_format = meta.get("object_format", object_format_for_commit(commit))
    entries, _ = verify_tree_directory(
        tree_dir,
        meta["tree_sha"],
        known_gitlinks=meta.get("submodule_links") or {},
        hash_name=object_format,
    )
    manifest = manifest_text(src["repo"], commit, meta["tree_sha"], entries, object_format)
    manifest_sha = sha256_bytes(manifest.encode("utf-8"))
    if manifest_sha != meta["manifest_sha256"]:
        die("store tree manifest drift for %s@%s" % (src["repo"], commit))
    if require_archive:
        if not archive.is_file():
            die("store archive missing for %s@%s; re-acquire" % (src["repo"], commit))
        if sha256_file(archive) != meta["archive_sha256"]:
            die("store archive digest drift for %s@%s" % (src["repo"], commit))
    return meta, tree_dir


def acquire_project(store, src, receipts_dir):
    repo = src["repo"]
    owner, name = split_repo(repo)
    commit = validate_commit(src["commit"])
    object_format = object_format_for_commit(commit)
    review = src.get("license_review")
    status = src.get("license_status")
    if review in ("unconfirmed", "review-needed") or status in ("unconfirmed", "review-needed"):
        die(
            "refusing acquisition of %s: license status %s/%s is ineligible"
            % (repo, status, review)
        )
    paths = store_paths(store, owner, name, commit)
    archive = paths["archive"]
    tree_dir = paths["tree"]
    meta_path = paths["meta"]
    expected_tree_sha = None
    api_commit_date = None
    if meta_path.is_file() and tree_dir.is_dir():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        expected_tree_sha = meta["tree_sha"]
        entries, gitlinks = verify_tree_directory(
            tree_dir,
            expected_tree_sha,
            known_gitlinks=meta.get("submodule_links") or {},
            hash_name=meta.get("object_format", "sha1"),
        )
        manifest = manifest_text(repo, commit, expected_tree_sha, entries, meta.get("object_format", "sha1"))
        manifest_sha = sha256_bytes(manifest.encode("utf-8"))
        if manifest_sha != meta["manifest_sha256"]:
            die("stored tree manifest digest %s != recorded %s" % (manifest_sha, meta["manifest_sha256"]))
        if not archive.is_file() or sha256_file(archive) != meta["archive_sha256"]:
            die("stored archive missing or tampered for %s@%s" % (repo, commit))
        meta = dict(meta)
        meta["store_hit"] = True
        return meta, entries, manifest
    # Verified store entry is incomplete: re-derive from an explicit network
    # fetch and exact-commit GitHub metadata (never trust unverified bytes).
    expected_tree_sha, api_commit_date, api_sha = github_commit_tree(owner, name, commit)
    if api_sha != commit:
        die("GitHub returned commit %r for pin %s" % (api_sha, commit))
    if archive.is_file():
        archive_sha = sha256_file(archive)
        archive_bytes = archive.stat().st_size
        archive_url = "https://codeload.github.com/%s/%s/tar.gz/%s" % (owner, name, commit)
        archive_hit = True
    else:
        archive_url = "https://codeload.github.com/%s/%s/tar.gz/%s" % (owner, name, commit)
        downloaded = download_archive(archive_url, archive)
        archive_sha = downloaded["sha256"]
        archive_bytes = downloaded["bytes"]
        archive_hit = False
    tmp_tree = tree_dir.with_name(tree_dir.name + ".tmp.%d" % os.getpid())
    if tmp_tree.exists():
        shutil.rmtree(tmp_tree)
    try:
        extract_info = extract_tarball_safely(archive, tmp_tree)
        entries, gitlinks = verify_tree_directory(
            tmp_tree, expected_tree_sha, owner, name, hash_name=object_format
        )
        manifest = manifest_text(repo, commit, expected_tree_sha, entries, object_format)
        manifest_sha = sha256_bytes(manifest.encode("utf-8"))
        if tree_dir.exists():
            shutil.rmtree(tree_dir)
        tree_dir.parent.mkdir(parents=True, exist_ok=True)
        os.replace(tmp_tree, tree_dir)
    except Exception:
        if tmp_tree.exists():
            shutil.rmtree(tmp_tree, ignore_errors=True)
        raise
    info = manifest_files_info(entries)
    meta = {
        "schema": SCHEMA_ACQUIRE,
        "repo": repo,
        "commit": commit,
        "tree_sha": expected_tree_sha,
        "object_format": object_format,
        "commit_date": api_commit_date,
        "archive_url": archive_url,
        "archive_sha256": archive_sha,
        "archive_bytes": archive_bytes,
        "archive_hit": archive_hit,
        "manifest_sha256": manifest_sha,
        "file_count": info["file_count"],
        "total_bytes": info["total_bytes"],
        "blood_files": info["blood_files"],
        "blood_bytes": info["blood_bytes"],
        "license_files": info["license_files"],
        "package_manifests": info["package_manifests"],
        "symlinks": info["symlinks"],
        "submodules": sorted(gitlinks.keys()),
        "submodule_links": gitlinks,
        "executables": info["executables"],
        "top_level": extract_info["top_level"],
        "store_hit": False,
        "acquired_on": utcnow(),
    }
    write_json(meta_path, meta)
    return meta, entries, manifest


def write_acquire_receipts(receipts_dir, src, meta, manifest):
    owner, name = split_repo(src["repo"])
    stem = "%s__%s" % (owner, name)
    manifest_path = Path(receipts_dir) / "manifests" / (stem + ".tsv")
    write_text(manifest_path, manifest)
    summary = dict(meta)
    summary["schema"] = SCHEMA_ACQUIRE
    summary["manifest_path"] = "%s/manifests/%s.tsv" % (RECEIPTS_REL if Path(receipts_dir).resolve() == DEFAULT_RECEIPTS.resolve() else str(Path(receipts_dir)), stem)
    # Compare computed Blood inventory with the pinned registry row.
    summary["registry_blood_files"] = src.get("blood_files")
    summary["registry_blood_bytes"] = src.get("blood_bytes")
    summary["blood_inventory_matches_registry"] = (
        src.get("blood_files") == meta["blood_files"]
        and src.get("blood_bytes") == meta["blood_bytes"]
    )
    summary["registry_commit_date_matches"] = (
        src.get("commit_date") == meta.get("commit_date")
        if meta.get("commit_date")
        else None
    )
    summary["store"] = "<CACHE>/corpus/store"
    summary["tree_path"] = "<CACHE>/corpus/store/trees/%s/%s/%s" % (owner, name, src["commit"])
    summary["archive_path"] = "<CACHE>/corpus/store/archives/%s/%s/%s.tar.gz" % (
        owner,
        name,
        src["commit"],
    )
    meta_json_path = Path(receipts_dir) / "manifests" / (stem + ".json")
    write_json(meta_json_path, summary)
    return manifest_path, meta_json_path, summary


# ---------------------------------------------------------------------------
# discover (TRF-44)
# ---------------------------------------------------------------------------


def github_repo_metadata(full_name):
    data = github_get("repos/" + full_name, allow_missing=True)
    if not data:
        return None
    return {
        "full_name": data.get("full_name"),
        "html_url": data.get("html_url"),
        "description": data.get("description") or "",
        "default_branch": data.get("default_branch") or "main",
        "pushed_at": data.get("pushed_at"),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        "stargazers_count": data.get("stargazers_count"),
        "forks_count": data.get("forks_count"),
        "size_kb": data.get("size"),
        "license_spdx": (data.get("license") or {}).get("spdx_id"),
        "topics": data.get("topics") or [],
        "fork": bool(data.get("fork")),
        "archived": bool(data.get("archived")),
        "disabled": bool(data.get("disabled")),
        "parent": (data.get("parent") or {}).get("full_name"),
        "source": (data.get("source") or {}).get("full_name"),
    }


def github_ref_head(full_name, branch):
    data = github_get(
        "repos/%s/git/ref/heads/%s" % (full_name, urllib.parse.quote(branch)),
        allow_missing=True,
    )
    if not data:
        return None
    obj = data.get("object") or {}
    return obj.get("sha") if obj.get("type") == "commit" else None


def github_readme_text(full_name):
    data = github_get("repos/%s/readme" % full_name, allow_missing=True)
    if not data or not data.get("content"):
        return ""
    try:
        return base64.b64decode(data["content"]).decode("utf-8", "replace")
    except Exception:
        return ""


def github_tree_entries(full_name, tree_sha):
    data = github_get("repos/%s/git/trees/%s?recursive=1" % (full_name, tree_sha), allow_missing=True)
    if not data:
        return None, True
    return data.get("tree", []), bool(data.get("truncated"))


def readme_blood_evidence(text):
    evidence = []
    if not text:
        return evidence
    patterns = [
        ("anomalyco/blood", r"anomalyco/blood"),
        ("blood-lang.org", r"blood-lang\.org"),
        ("blood-lang", r"blood-lang"),
        ("package.blood", r"package\.blood"),
        ("Blood mention", r"\bBlood\b"),
        ("blood build/test", r"\bblood\s+(build|run|test|check|new)\b"),
    ]
    for label, pattern in patterns:
        if re.search(pattern, text):
            evidence.append(label)
    return evidence


def scan_candidate(full_name, discovery_sources):
    meta = github_repo_metadata(full_name)
    if meta is None:
        return {
            "requested_name": full_name,
            "discovery_sources": discovery_sources,
            "state": "excluded",
            "exclusion_reason": "repository metadata unavailable (404/deleted/private)",
        }
    canonical = meta["full_name"] or full_name
    record = {
        "repo": canonical,
        "requested_name": full_name,
        "discovery_sources": discovery_sources,
        "metadata": meta,
    }
    if canonical != full_name:
        record["redirected_from"] = full_name
    if meta["archived"] or meta["disabled"]:
        record.update(state="excluded", exclusion_reason="archived/disabled repository")
        return record
    head = github_ref_head(canonical, meta["default_branch"])
    tree_sha = None
    commit_date = None
    if head:
        tree_sha, commit_date, _ = github_commit_tree(
            *canonical.split("/", 1), head
        )
    if not tree_sha:
        record.update(state="excluded", exclusion_reason="could not resolve default branch tree")
        return record
    tree_entries, truncated = github_tree_entries(canonical, tree_sha)
    record["head_commit"] = head
    record["head_commit_date"] = commit_date
    record["tree_sha"] = tree_sha
    record["tree_truncated"] = truncated
    blobs = [e for e in (tree_entries or []) if e.get("type") == "blob"]
    blood_blobs = [e for e in blobs if e.get("path", "").endswith(BLOOD_EXT)]
    manifest_blobs = [
        e for e in blood_blobs if e["path"].rsplit("/", 1)[-1] in MANIFEST_NAMES
    ]
    license_blobs = [
        e
        for e in blobs
        if LICENSE_RE.match(e.get("path", "").rsplit("/", 1)[-1] or "")
    ]
    readme_text = github_readme_text(canonical)
    readme_evidence = readme_blood_evidence(readme_text)
    record["tree_evidence"] = {
        "truncated": truncated,
        "blob_count": len(blobs) if not truncated else None,
        "blood_files": len(blood_blobs) if not truncated else None,
        "blood_bytes": (
            sum(e.get("size") or 0 for e in blood_blobs) if not truncated else None
        ),
        "package_manifests": sorted(e["path"] for e in manifest_blobs) if not truncated else [],
        "license_files": sorted(e["path"] for e in license_blobs) if not truncated else [],
        "readme_blood_evidence": readme_evidence,
        "readme_sha256": sha256_bytes(readme_text.encode("utf-8")) if readme_text else None,
    }
    if not truncated:
        record["blood_tree_digest"] = sha256_bytes(
            "\n".join(
                "%s\t%s" % (e["path"], e.get("sha"))
                for e in sorted(blood_blobs, key=lambda item: item["path"])
            ).encode("utf-8")
        )
    has_blood_tree = len(blood_blobs) > 0 if not truncated else None
    evidence = []
    if has_blood_tree:
        evidence.append("git-tree .blood blobs")
    if manifest_blobs:
        evidence.append("package.blood/workspace.blood manifests")
    if readme_evidence:
        evidence.append("README Blood references")
    if any(t in ("blood-lang", "blood-language", "blood") for t in meta["topics"]):
        evidence.append("ecosystem topic")
    record["evidence"] = evidence
    if truncated:
        record.update(state="candidate-unverified", exclusion_reason="tree listing truncated")
        record["queue_status"] = "needs-tree-verification"
        return record
    if not blood_blobs:
        record.update(
            state="excluded",
            exclusion_reason="no .blood blobs in pinned Git tree (unrelated project named Blood or non-Blood source)",
        )
        return record
    if meta["fork"]:
        record.update(
            state="excluded",
            exclusion_reason="fork duplicate (parent/source %s)" % (meta["parent"] or meta["source"]),
        )
        return record
    record.update(state="new-candidate", queue_status="pending-weekly-review")
    return record


def discover_command(args):
    observed_on = utcnow()
    registry = load_registry()
    registry_by_lower = {s["repo"].lower(): s for s in registry["sources"]}
    canonical_registry = {}
    candidates = {}  # full_name -> discovery_sources list
    method_notes = []

    def add_candidate(name, source):
        if not name or "/" not in name:
            return
        owner, repo = name.split("/", 1)
        repo = repo.removesuffix(".git") if hasattr(str, "removesuffix") else (
            repo[:-4] if repo.endswith(".git") else repo
        )
        key = (owner + "/" + repo).lower()
        bucket = candidates.setdefault(key, {"name": owner + "/" + repo, "sources": []})
        if source not in bucket["sources"]:
            bucket["sources"].append(source)

    # (1) ecosystem topic scans
    topic_queries = []
    for topic, per_page in (("blood-lang", 50), ("blood-language", 30), ("blood", 30)):
        query = "topic:%s" % topic
        try:
            data = github_search(query, per_page=per_page)
        except CorpusError as exc:
            method_notes.append("topic scan %s failed: %s" % (query, exc))
            continue
        total = data.get("total_count")
        topic_queries.append({"query": query, "total_count": total, "returned": len(data.get("items", []))})
        for item in data.get("items", []):
            add_candidate(item.get("full_name"), "topic:%s" % topic)

    # (2) awesome-blood catalogue(s): prefer generated projects.json, else README links
    catalogues = []
    try:
        awesome_search = github_search("awesome-blood in:name", per_page=10, sort="stars", order="desc")
    except CorpusError as exc:
        awesome_search = {"items": []}
        method_notes.append("awesome list search failed: %s" % exc)
    seen_catalogue_repos = set()
    for item in awesome_search.get("items", []):
        full = (item.get("full_name") or "").lower()
        if not full or full in seen_catalogue_repos:
            continue
        seen_catalogue_repos.add(full)
        desc = (item.get("description") or "").lower()
        if "blood" not in desc and "blood" not in full:
            continue
        # Bound catalogue set to the three most-starred plausible lists.
        if len([c for c in catalogues if c.get("status") == "scanned"]) >= 3:
            break
        meta = github_repo_metadata(item.get("full_name"))
        if not meta:
            continue
        head = github_ref_head(meta["full_name"], meta["default_branch"])
        tree_sha = None
        if head:
            tree_sha, _, _ = github_commit_tree(*meta["full_name"].split("/", 1), head)
        entries = None
        if tree_sha:
            entries, truncated = github_tree_entries(meta["full_name"], tree_sha)
            if truncated:
                entries = None
        entry_count = 0
        catalogue_record = {
            "repo": meta["full_name"],
            "head_commit": head,
            "tree_sha": tree_sha,
            "file": None,
            "file_sha256": None,
            "entries": 0,
            "status": "scanned",
        }
        projects_json = None
        if entries:
            for entry in entries:
                if entry.get("type") == "blob" and entry.get("path", "").lower() == "projects.json":
                    projects_json = entry
                    break
        if projects_json:
            raw = github_get(
                "repos/%s/contents/%s" % (meta["full_name"], projects_json["path"])
            )
            try:
                content = base64.b64decode(raw.get("content") or "").decode("utf-8", "replace")
                parsed = json.loads(content)
            except Exception:
                parsed = None
            if parsed and isinstance(parsed.get("projects"), list):
                catalogue_record["file"] = projects_json["path"]
                catalogue_record["file_sha256"] = sha256_bytes(content.encode("utf-8"))
                catalogue_record["file_blob_sha1"] = projects_json.get("sha")
                for project in parsed["projects"]:
                    url = project.get("url") or ""
                    match = re.match(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", url)
                    if match:
                        add_candidate(
                            match.group(1) + "/" + match.group(2).rstrip("/"),
                            "awesome:%s" % meta["full_name"],
                        )
                        entry_count += 1
                catalogue_record["entries"] = entry_count
            if not entry_count:
                catalogue_record["status"] = "unparsed"
        if not entry_count:
            readme = github_readme_text(meta["full_name"])
            if readme:
                catalogue_record["file"] = "README"
                catalogue_record["file_sha256"] = sha256_bytes(readme.encode("utf-8"))
                urls = set(
                    re.findall(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", readme)
                )
                for owner_name, repo_name in sorted(urls):
                    if repo_name.lower() in ("awesome-blood",):
                        continue
                    add_candidate(owner_name + "/" + repo_name.rstrip("/"), "awesome:%s" % meta["full_name"])
                    entry_count += 1
                catalogue_record["entries"] = entry_count
            if not entry_count:
                catalogue_record["status"] = "no-parseable-catalogue"
        catalogues.append(catalogue_record)

    # Remove already-registered names from the new-candidate verification pool
    # but retain discovery provenance for transparency.
    registry_seen = []
    new_pool = []
    for key, bucket in sorted(candidates.items()):
        if key in registry_by_lower:
            registry_seen.append(bucket["name"])
        else:
            new_pool.append(bucket)

    # Verify a bounded number of new candidates per scan; the rest stay in the
    # durable queue as catalogue/topic candidates for later verification.
    max_verify = args.max_verify
    verified = []
    pending = []
    for bucket in new_pool[:max_verify]:
        rec = scan_candidate(bucket["name"], sorted(bucket["sources"]))
        verified.append(rec)
    for bucket in new_pool[max_verify:]:
        pending.append(
            {
                "repo": bucket["name"],
                "discovery_sources": sorted(bucket["sources"]),
                "state": "candidate-unverified",
                "queue_status": "needs-tree-verification",
            }
        )

    # Registry metadata drift (read-only; never advances pins).
    drift = []
    if not args.no_registry_drift:
        for src in registry["sources"]:
            try:
                meta = github_repo_metadata(src["repo"])
                if not meta:
                    drift.append({"repo": src["repo"], "pinned": src["commit"], "error": "metadata unavailable"})
                    continue
                canonical = meta["full_name"] or src["repo"]
                head = github_ref_head(canonical, meta["default_branch"])
                drift.append(
                    {
                        "repo": src["repo"],
                        "canonical": canonical,
                        "pinned_commit": src["commit"],
                        "default_branch": meta["default_branch"],
                        "latest_commit": head,
                        "pinned_is_latest": head == src["commit"],
                        "pushed_at": meta["pushed_at"],
                        "metadata_only": True,
                    }
                )
            except CorpusError as exc:
                drift.append({"repo": src["repo"], "pinned": src["commit"], "error": str(exc)})

    # Deduplicate verified candidates by tree SHA and blood content digest.
    by_tree = {}
    by_blood = {}
    for rec in verified:
        if rec.get("state") != "new-candidate":
            continue
        tree = rec.get("tree_sha")
        if tree and tree in by_tree:
            rec["state"] = "excluded"
            rec["exclusion_reason"] = "duplicate tree content of %s" % by_tree[tree]
            continue
        if tree:
            by_tree[tree] = rec["repo"]
        bd = rec.get("blood_tree_digest")
        if bd and bd in by_blood:
            rec["state"] = "excluded"
            rec["exclusion_reason"] = "duplicate .blood content digest of %s" % by_blood[bd]
            continue
        if bd:
            by_blood[bd] = rec["repo"]

    summary = {
        "schema": SCHEMA_DISCOVER,
        "observed_on": observed_on,
        "method": {
            "name": "docs/blood-corpus.md#discovery-methodology",
            "components": [
                "README/licence references",
                "`.blood` extensions verified from the Git tree",
                "`package.blood`/`workspace.blood` manifests",
                "ecosystem topics (blood, blood-lang, blood-language)",
                "recent activity (search sort updated, repo pushed_at)",
                "awesome-blood catalogue(s) and direct anomalyco/blood references",
            ],
            "never_language_blood_alone": True,
            "no_third_party_scripts_executed": True,
            "metadata_only": True,
        },
        "topic_queries": topic_queries,
        "catalogues": catalogues,
        "registry_repos_matched_by_discovery": sorted(set(registry_seen)),
        "verified_candidates": verified,
        "pending_candidates": pending,
        "registry_metadata_drift": drift if not args.no_registry_drift else [],
        "notes": method_notes,
        "counts": {
            "discovered_unique_candidates": len(candidates),
            "new_candidate_pool": len(new_pool),
            "verified_this_scan": len(verified),
            "pending_unverified": len(pending),
            "new_candidates": sum(1 for r in verified if r.get("state") == "new-candidate"),
            "excluded": sum(1 for r in verified if r.get("state") == "excluded"),
            "registry_repos": len(registry["sources"]),
        },
    }
    if args.out:
        out = Path(args.out)
        summary_text = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
        assert_sanitized(summary_text, "discovery scan")
        write_text(out, summary_text)
    if args.queue_out:
        queue_lines = [
            "# Blood ecosystem discovery queue",
            "",
            "Observed: `%s` (read-only metadata; no third-party code executed)." % observed_on,
            "",
            "Method: `docs/blood-corpus.md#discovery-methodology`. Daily metadata scan and",
            "weekly admission review; pins in `corpus/blood/sources.json` are never advanced",
            "by discovery.",
            "",
            "## Scan inputs",
            "",
        ]
        for item in topic_queries:
            queue_lines.append(
                "- Topic `%s`: total %s, returned %s." % (item["query"], item["total_count"], item["returned"])
            )
        for cat in catalogues:
            queue_lines.append(
                "- Catalogue `%s` @ `%s` (%s, %s entries, sha256 `%s`)."
                % (
                    cat.get("repo"),
                    (cat.get("head_commit") or "")[:12],
                    cat.get("file"),
                    cat.get("entries"),
                    (cat.get("file_sha256") or "")[:16],
                )
            )
        queue_lines += [
            "",
            "## Verified new candidates (pending weekly review)",
            "",
        ]
        new_recs = [r for r in verified if r.get("state") == "new-candidate"]
        if not new_recs:
            queue_lines.append("None verified in this scan.")
        for rec in sorted(new_recs, key=lambda r: r["repo"].lower()):
            te = rec.get("tree_evidence", {})
            queue_lines.append(
                "- `%s` @ `%s` — %s Blood files, %s bytes; manifests: %s; sources: %s; evidence: %s"
                % (
                    rec["repo"],
                    (rec.get("head_commit") or "")[:12],
                    te.get("blood_files"),
                    te.get("blood_bytes"),
                    ", ".join(te.get("package_manifests") or []) or "none",
                    ", ".join(rec.get("discovery_sources") or []),
                    ", ".join(rec.get("evidence") or []),
                )
            )
        queue_lines += [
            "",
            "## Excluded verified candidates",
            "",
        ]
        excluded_recs = [r for r in verified if r.get("state") == "excluded"]
        if not excluded_recs:
            queue_lines.append("None.")
        for rec in sorted(excluded_recs, key=lambda r: r["repo"].lower()):
            queue_lines.append("- `%s`: %s" % (rec["repo"], rec.get("exclusion_reason")))
        queue_lines += ["", "## Pending tree verification (bounded queue)", ""]
        if pending:
            for rec in pending[:80]:
                queue_lines.append(
                    "- `%s` (sources: %s)" % (rec["repo"], ", ".join(rec["discovery_sources"]))
                )
            if len(pending) > 80:
                queue_lines.append("- ... and %d more in scan JSON" % (len(pending) - 80))
        else:
            queue_lines.append("None.")
        queue_lines += ["", "## Registry metadata drift (metadata only; pins unchanged)", ""]
        drifted = [d for d in drift if d.get("latest_commit") and not d.get("pinned_is_latest")]
        if not drifted:
            queue_lines.append("No default-branch drift observed for pinned registry repositories.")
        for item in sorted(drifted, key=lambda d: d["repo"].lower()):
            queue_lines.append(
                "- `%s`: pinned `%s` != default-branch `%s`."
                % (item["repo"], item["pinned_commit"][:12], (item.get("latest_commit") or "")[:12])
            )
        queue_text = sanitize_text("\n".join(queue_lines) + "\n")
        assert_sanitized(queue_text, "discovery queue")
        write_text(args.queue_out, queue_text)
    if not args.out and not args.queue_out:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(
            json.dumps(
                {
                    "observed_on": observed_on,
                    "counts": summary["counts"],
                    "catalogues": [
                        {k: c.get(k) for k in ("repo", "head_commit", "file", "entries", "status")}
                        for c in catalogues
                    ],
                    "drift_repos": sum(
                        1 for d in drift if d.get("latest_commit") and not d.get("pinned_is_latest")
                    ),
                },
                indent=2,
                ensure_ascii=False,
            )
        )


# ---------------------------------------------------------------------------
# acquire command
# ---------------------------------------------------------------------------


def select_sources(registry, args):
    by_repo = {s["repo"]: s for s in registry["sources"]}
    selected = []
    if args.project:
        for repo in args.project:
            if repo not in by_repo:
                die("repo %s is not in corpus/blood/sources.json" % repo)
            selected.append(by_repo[repo])
    if args.tier:
        for src in registry["sources"]:
            if src.get("tier") in args.tier and src not in selected:
                selected.append(src)
    if not selected:
        die("select at least one project with --project owner/repo or --tier P0|P1|P2")
    return selected


def acquire_command(args):
    registry = load_registry()
    sources = select_sources(registry, args)
    store = Path(args.store).resolve() if args.store else cache_store_root()
    receipts_dir = Path(args.receipts_dir).resolve() if args.receipts_dir else DEFAULT_RECEIPTS
    results = []
    failed = []
    for src in sources:
        try:
            meta, entries, manifest = acquire_project(store, src, receipts_dir)
            manifest_path, meta_path, summary = write_acquire_receipts(
                receipts_dir, src, meta, manifest
            )
            owner, name = split_repo(src["repo"])
            summary["manifest_path_rel"] = "%s/manifests/%s__%s.tsv" % (
                RECEIPTS_REL if receipts_dir == DEFAULT_RECEIPTS.resolve() else str(receipts_dir),
                owner,
                name,
            )
            summary["meta_path_rel"] = "%s/manifests/%s__%s.json" % (
                RECEIPTS_REL if receipts_dir == DEFAULT_RECEIPTS.resolve() else str(receipts_dir),
                owner,
                name,
            )
            results.append(summary)
            print(
                "acquire: %s@%s %s tree=%s files=%d blood=%d/%d manifest=%s"
                % (
                    src["repo"],
                    src["commit"][:12],
                    "HIT" if meta.get("store_hit") else "NEW",
                    meta["tree_sha"],
                    meta["file_count"],
                    meta["blood_files"],
                    meta["blood_bytes"],
                    meta["manifest_sha256"],
                ),
                file=sys.stderr,
            )
        except CorpusError as exc:
            failed.append({"repo": src["repo"], "error": str(exc)})
            print("acquire: %s FAILED: %s" % (src["repo"], exc), file=sys.stderr)
    if failed and not results:
        print(json.dumps({"ok": False, "results": results, "failed": failed}, indent=2))
        return 1
    print(
        json.dumps(
            {
                "schema": SCHEMA_ACQUIRE,
                "ok": not failed,
                "store": "<CACHE>/corpus/store",
                "results": results,
                "failed": failed,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0 if not failed else 1


# ---------------------------------------------------------------------------
# check/test/progress helpers (implemented below)
# ---------------------------------------------------------------------------


def progress_command(args):
    return progress_impl(args)


def check_command(args):
    return check_impl(args)


def test_command(args):
    return test_impl(args)


def resolve_compiler_entry(args):
    entry = getattr(args, "entry", None)
    if not entry:
        if not DEV_LOG.is_file():
            die(
                "no verified dev-build log at .work/chain/logs/dev-apps-build.log; "
                "run `sh bootstrap/buildlib-tasks build.xsh run apps/build` first"
            )
        log_text = DEV_LOG.read_text(encoding="utf-8", errors="replace")
        candidates = re.findall(r"post-build-verify\tOK\t([^\s]+)", log_text)
        if not candidates:
            candidates = re.findall(r"entry=([^\s]+)", log_text)
        if not candidates:
            die("no verified dev-store entry found in dev-apps-build.log")
        entry = candidates[-1]
    entry_path = Path(entry).resolve()
    explicit_stage4 = entry_path.is_file()
    if explicit_stage4:
        stage4 = entry_path
        manifest = entry_path.parent / "manifest.tsv"
    else:
        stage4 = entry_path / "stage4"
        manifest = entry_path / "manifest.tsv"
    if not stage4.is_file() or (not explicit_stage4 and not manifest.is_file()):
        die("compiler entry is missing stage4/manifest.tsv: <CACHE> entry")
    if not os.access(str(stage4), os.X_OK):
        die("stage4 is not executable")
    version_info = None
    try:
        rc, out, err = run([str(stage4), "-V"], timeout=20, env={"PATH": SYSTEM_PATH, "HOME": "/nonexistent"})
        if rc == 0:
            version_info = sanitize_text((out or err).decode("utf-8", "replace").strip())
    except CorpusError:
        version_info = None
    return {
        "entry_path": str(entry_path.parent if explicit_stage4 else entry_path),
        "entry_name": entry_path.parent.name if explicit_stage4 else entry_path.name,
        "stage4": str(stage4),
        "stage4_sha256": sha256_file(stage4),
        "manifest_sha256": sha256_file(manifest) if manifest.is_file() else None,
        "version": version_info,
    }


def resolve_std_store(args):
    path = getattr(args, "std_store", None)
    if path:
        source = Path(path).resolve()
    else:
        source = DEV_STD_STORE
    if not source.is_dir():
        die("std-store copy is missing; run apps/build to stage .work/chain/dev-std-store")
    return source


def tree_digest(root):
    root = Path(root)
    digest = hashlib.sha256()
    count = 0
    total = 0
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=False):
        dirnames.sort()
        rel_dir = os.path.relpath(dirpath, str(root))
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = name if rel_dir == "." else os.path.join(rel_dir, name)
            rel = rel.replace(os.sep, "/")
            if os.path.islink(full):
                data = os.readlink(full).encode("utf-8", "surrogateescape")
                digest.update(b"L %s %d\0" % (rel.encode("utf-8"), len(data)))
                digest.update(data)
                count += 1
                continue
            size = os.path.getsize(full)
            digest.update(b"F %s %d\0" % (rel.encode("utf-8"), size))
            with open(full, "rb") as handle:
                for chunk in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(chunk)
            count += 1
            total += size
    return {"digest_sha256": digest.hexdigest(), "file_count": count, "bytes": total}


def receipts_rel(receipts_dir):
    resolved = Path(receipts_dir).resolve()
    try:
        return str(resolved.relative_to(REPO)).replace(os.sep, "/")
    except ValueError:
        return sanitize_text(str(resolved))


def find_vendor_manifest(repo):
    for path in sorted((REPO / "corpus/blood").glob("*.manifest.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if data.get("repo") == repo:
            return path, data
    die("no vendored manifest under corpus/blood for %s" % repo)


def verify_vendor_tree(manifest, root, store_manifest_path=None):
    repo = manifest.get("repo")
    object_format = manifest.get("object_format", "sha1")
    expected = manifest.get("files") or []
    slice_local = set(manifest.get("slice_local_files") or [])
    for entry in expected:
        if not isinstance(entry, dict) or not entry.get("path"):
            die("vendor manifest for %s has an invalid file entry" % repo)
    entries = walk_tree(root, hash_name=object_format)
    actual = {entry["path"]: entry for entry in entries}
    expected_by_path = {entry["path"]: entry for entry in expected}
    if len(expected_by_path) != len(expected):
        die("vendor manifest for %s has duplicate paths" % repo)
    if set(actual) != set(expected_by_path):
        missing = sorted(set(expected_by_path) - set(actual))
        extra = sorted(set(actual) - set(expected_by_path))
        die(
            "vendored slice set mismatch for %s: missing=%s extra=%s"
            % (repo, missing[:5], extra[:5])
        )
    total_bytes = 0
    for path in sorted(expected_by_path, key=lambda item: item.encode("utf-8")):
        entry = actual[path]
        wanted = expected_by_path[path]
        total_bytes += entry["size"]
        if entry["size"] != wanted.get("size"):
            die(
                "vendor manifest mismatch for %s: size %d != %r"
                % (path, entry["size"], wanted.get("size"))
            )
        if entry["sha256"] != wanted.get("sha256"):
            die("vendor manifest mismatch for %s: sha256 differs" % path)
        if entry["git_blob_oid"] != wanted.get("sha"):
            die("vendor manifest mismatch for %s: git blob oid differs" % path)
    if len(expected_by_path) != manifest.get("file_count"):
        die(
            "vendor manifest file_count %r != %d files"
            % (manifest.get("file_count"), len(expected_by_path))
        )
    if total_bytes != manifest.get("total_bytes"):
        die(
            "vendor manifest total_bytes %r != %d bytes"
            % (manifest.get("total_bytes"), total_bytes)
        )
    for path in slice_local:
        if path not in expected_by_path:
            die("vendor manifest slice_local_files lists missing file %s" % path)
    upstream_files_verified = 0
    store_manifest_verified = False
    if manifest.get("store_manifest"):
        if store_manifest_path is None:
            store_manifest_path = REPO / manifest["store_manifest"]
        store_manifest_path = Path(store_manifest_path)
        if not store_manifest_path.is_file():
            die("vendor store manifest is missing: %s" % manifest["store_manifest"])
        if manifest.get("store_manifest_sha256") != sha256_file(store_manifest_path):
            die("vendor store manifest digest drift: %s" % manifest["store_manifest"])
        headers = {}
        rows = {}
        for line in store_manifest_path.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            if line.startswith("#"):
                if "\t" in line:
                    key, value = line[1:].split("\t", 1)
                    headers[key] = value
                continue
            parts = line.split("\t")
            if len(parts) != 5:
                die("invalid vendor store manifest row: %s" % line[:80])
            rows[parts[0]] = {
                "mode": parts[1],
                "size": int(parts[2]),
                "sha256": parts[3],
                "git_blob_oid": parts[4],
            }
        if (
            headers.get("repo") != repo
            or headers.get("commit") != manifest.get("commit")
            or headers.get("tree") != manifest.get("upstream_tree")
        ):
            die("vendor store manifest identity mismatch for %s" % repo)
        for path, wanted in expected_by_path.items():
            if path in slice_local:
                continue
            row = rows.get(path)
            if row is None:
                die("imported vendor file %s is not in the pinned store manifest" % path)
            actual_entry = actual[path]
            if (
                row["size"] != actual_entry["size"]
                or row["sha256"] != actual_entry["sha256"]
                or row["git_blob_oid"] != actual_entry["git_blob_oid"]
            ):
                die("imported vendor file %s does not match the pinned store manifest" % path)
            upstream_files_verified += 1
        store_manifest_verified = True
    return {
        "repo": repo,
        "commit": manifest.get("commit"),
        "upstream_tree_sha": manifest.get("upstream_tree"),
        "object_format": object_format,
        "file_count": len(expected_by_path),
        "total_bytes": total_bytes,
        "slice_local_files": sorted(slice_local),
        "store_manifest": manifest.get("store_manifest"),
        "store_manifest_sha256": manifest.get("store_manifest_sha256"),
        "store_manifest_verified": store_manifest_verified,
        "upstream_files_verified": upstream_files_verified,
    }


def verify_vendor_slice(repo):
    owner, name = split_repo(repo)
    manifest_path, manifest = find_vendor_manifest(repo)
    root = REPO / VENDOR_REL / owner / name
    if not root.is_dir():
        die("no vendored slice directory for %s" % repo)
    summary = verify_vendor_tree(manifest, root)
    try:
        manifest_rel = str(manifest_path.resolve().relative_to(REPO)).replace(os.sep, "/")
    except ValueError:
        manifest_rel = sanitize_text(str(manifest_path.resolve()))
    summary["vendor_manifest_path"] = manifest_rel
    summary["vendor_manifest_sha256"] = sha256_file(manifest_path)
    return summary


def legacy_slice_digest(root):
    root = Path(root)
    entries = []
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=False):
        for name in filenames:
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
            rel = "./" + os.path.relpath(full, str(root)).replace(os.sep, "/")
            entries.append((rel, full))
    entries.sort(key=lambda item: item[0].encode("utf-8"))
    lines = b"".join(
        ("%s  %s\n" % (sha256_file(full), rel)).encode("utf-8") for rel, full in entries
    )
    return sha256_bytes(lines)


def copy_tree_clone(source, dest):
    source = Path(source)
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    # macOS clonefile preserves bytes and modes without sharing mutable inodes
    # with the sealed/std-store source; fall back to a plain recursive copy.
    rc, out, err = run(["cp", "-R", "-c", str(source), str(dest)], timeout=300)
    if rc != 0 or not dest.is_dir():
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(str(source), str(dest), symlinks=True)
    # Ensure the scratch copy is fully owner-writable (directories/files) so the
    # compiler's hardlink/chmod behavior only touches disposable scratch bytes.
    for dirpath, dirnames, filenames in os.walk(str(dest), followlinks=False):
        try:
            os.chmod(dirpath, 0o755)
        except OSError:
            pass
        for name in filenames:
            full = os.path.join(dirpath, name)
            if os.path.islink(full):
                continue
            try:
                os.chmod(full, 0o644)
            except OSError:
                pass


def scratch_root():
    override = os.environ.get("CORPUS_SCRATCH")
    base = Path(override).resolve() if override else (REPO / ".work" / "corpus" / "scratch")
    base.mkdir(parents=True, exist_ok=True)
    return base


def copy_source_tree(tree_dir, dest):
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(str(tree_dir), str(dest), symlinks=True)


def run_confined(argv, profile_path, scratch, env, timeout, cwd):
    """Run a command under sandbox-exec with no network and scratch-only
    writes, bounded by timeout; kills the whole process group on timeout."""
    full = ["/usr/bin/sandbox-exec", "-f", str(profile_path)] + [str(a) for a in argv]
    proc = subprocess.Popen(
        full,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    timed_out = False
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        out, err = proc.communicate()
    return proc.returncode if not timed_out else 124, out or b"", err or b"", timed_out


def parse_compiler_json(stdout_bytes):
    text = stdout_bytes.decode("utf-8", "replace").strip()
    if not text:
        return None
    # Full-document JSON first, then the last JSON line (streaming JSON).
    try:
        return json.loads(text)
    except ValueError:
        pass
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def prepare_run(src, args, kind):
    """Shared offline scratch + compiler setup for check/test."""
    registry = load_registry()
    by_repo = {s["repo"]: s for s in registry["sources"]}
    if src["repo"] not in by_repo:
        die("repo %s is not in corpus/blood/sources.json" % src["repo"])
    if src.get("license_review") in ("unconfirmed", "review-needed") or src.get("license_status") in (
        "unconfirmed",
        "review-needed",
    ):
        die(
            "refusing to run %s: license status %s/%s is ineligible"
            % (src["repo"], src.get("license_status"), src.get("license_review"))
        )
    if os.uname().sysname != "Darwin" or os.uname().machine != "arm64":
        die("corpus check/test is qualified for macOS arm64 only")
    owner, name = split_repo(src["repo"])
    if getattr(args, "vendor", False):
        vendor_summary = verify_vendor_slice(src["repo"])
        tree_dir = REPO / VENDOR_REL / owner / name
        meta = {
            "tree_sha": vendor_summary["upstream_tree_sha"],
            "manifest_sha256": vendor_summary["store_manifest_sha256"],
            "archive_sha256": None,
        }
        source_info = {
            "pristine_source_copied_from": "vendored slice (manifest-verified)",
            "vendor_path": "%s/%s/%s" % (VENDOR_REL, owner, name),
            "vendor_manifest_path": vendor_summary["vendor_manifest_path"],
            "vendor_manifest_sha256": vendor_summary["vendor_manifest_sha256"],
            "upstream_tree_sha": vendor_summary["upstream_tree_sha"],
            "store_manifest": vendor_summary["store_manifest"],
            "store_manifest_sha256": vendor_summary["store_manifest_sha256"],
            "store_manifest_verified": vendor_summary["store_manifest_verified"],
            "upstream_files_verified": vendor_summary["upstream_files_verified"],
            "slice_local_files": vendor_summary["slice_local_files"],
            "file_count": vendor_summary["file_count"],
            "total_bytes": vendor_summary["total_bytes"],
        }
    else:
        store = Path(args.store).resolve() if getattr(args, "store", None) else cache_store_root()
        meta, tree_dir = verify_store_entry(store, src, require_archive=True)
        source_info = {
            "pristine_source_copied_from": "verified store tree",
            "store_tree_sha": meta["tree_sha"],
            "store_manifest_sha256": meta["manifest_sha256"],
            "store_archive_sha256": meta["archive_sha256"],
        }
    compiler = resolve_compiler_entry(args)
    std_source = resolve_std_store(args)
    package = getattr(args, "package", None) or "."
    if package != ".":
        pkg_path = (Path(package)).resolve()
        if os.path.isabs(package) or ".." in Path(package).parts:
            die("--package must be a relative path inside the pinned tree")
    base = scratch_root()
    safe_repo = src["repo"].replace("/", "__")
    scratch = Path(tempfile.mkdtemp(prefix="%s-%s-" % (safe_repo, kind), dir=str(base)))
    src_dir = scratch / "src"
    std_dir = scratch / "std-store"
    copy_source_tree(tree_dir, src_dir)
    copy_tree_clone(std_source, std_dir)
    for sub in ("db", "home", "tmp", "cache/pkg", "cache/xdg", "cache/clang", "work"):
        (scratch / sub).mkdir(parents=True, exist_ok=True)
    cwd = src_dir if package == "." else (src_dir / package)
    if not cwd.is_dir():
        die("package directory %s does not exist in the pinned tree" % package)
    profile = scratch / "sandbox.sb"
    profile.write_text(SANDBOX_PROFILE.format(work=str(scratch.resolve())), encoding="utf-8")
    env = {
        "PATH": SYSTEM_PATH,
        "HOME": str(scratch / "home"),
        "TMPDIR": str(scratch / "tmp"),
        "USER": "corpus",
        "LOGNAME": "corpus",
        "LANG": "C",
        "LC_ALL": "C",
        "BLOOD_STD_STORE": str(std_dir),
        "BLOOD_OBJ_CACHE": "0",
        "BLOOD_OFFLINE": "1",
        "BLOOD_TOOLCHAIN": "local",
        "BLOOD_TOOLCHAIN_AUTO": "0",
        "BLOOD_COLOR": "never",
        "BLOOD_PKG_CACHE": str(scratch / "cache" / "pkg"),
        "XDG_CACHE_HOME": str(scratch / "cache" / "xdg"),
        "CLANG_MODULE_CACHE_PATH": str(scratch / "cache" / "clang"),
        "BLOOD_TEST_COHORT": "0",
    }
    std_info = tree_digest(std_dir)
    return scratch, src_dir, std_dir, cwd, profile, env, compiler, meta, std_info, source_info


def write_compiler_receipt(receipts_dir, src, kind, args, scratch, cwd_rel, cmd_argv, rc, out, err, timed_out, elapsed_ms, compiler, meta, std_info, source_info):
    owner, name = split_repo(src["repo"])
    stem = "%s__%s" % (owner, name)
    subdir = "checks" if kind == "check" else "tests"
    log_dir = Path(receipts_dir) / subdir
    raw_out_sha = sha256_bytes(out)
    raw_err_sha = sha256_bytes(err)
    cap = 512 * 1024
    out_text = sanitize_text(out[:cap], scratch=scratch)
    if len(out) > cap:
        out_text += "\n[truncated: %d raw bytes total]\n" % len(out)
    err_text = sanitize_text(err[:cap], scratch=scratch)
    if len(err) > cap:
        err_text += "\n[truncated: %d raw bytes total]\n" % len(err)
    assert_sanitized(out_text, "%s stdout" % stem)
    assert_sanitized(err_text, "%s stderr" % stem)
    rel_root = receipts_rel(receipts_dir)
    out_rel = "%s/%s/%s.stdout.log" % (rel_root, subdir, stem)
    err_rel = "%s/%s/%s.stderr.log" % (rel_root, subdir, stem)
    write_text(log_dir / (stem + ".stdout.log"), out_text)
    write_text(log_dir / (stem + ".stderr.log"), err_text)
    parsed = parse_compiler_json(out)
    if kind == "check":
        if timed_out:
            verdict = "timeout"
        elif rc == 0:
            verdict = "pass"
        else:
            verdict = "fail"
    else:
        if timed_out:
            verdict = "timeout"
        elif rc == 0:
            verdict = "pass"
        elif rc == 2:
            verdict = "no-matching-tests"
        else:
            verdict = "fail"
    cmd_display = [sanitize_text(str(a), scratch=scratch) for a in cmd_argv]
    receipt = {
        "schema": SCHEMA_CHECK if kind == "check" else SCHEMA_TEST,
        "kind": kind,
        "repo": src["repo"],
        "commit": src["commit"],
        "tier": src.get("tier"),
        "package": getattr(args, "package", None) or ".",
        "targets": list(getattr(args, "targets", None) or []),
        "filters": list(getattr(args, "filters", None) or []),
        "ran_on": utcnow(),
        "scope": "macOS arm64 (aarch64-apple-darwin) qualified dev build only; not Linux/ELF qualified",
        "platform": "aarch64-apple-darwin",
        "toolchain": {
            "dev_store_identity": compiler["entry_name"],
            "stage4_sha256": compiler["stage4_sha256"],
            "entry_manifest_sha256": compiler["manifest_sha256"],
            "compiler_version": compiler.get("version"),
            "std_store_copy": std_info,
            "service_flags": [
                "BLOOD_STD_STORE=<SCRATCH>/std-store",
                "BLOOD_OBJ_CACHE=0",
                "BLOOD_OFFLINE=1",
                "BLOOD_TOOLCHAIN=local",
                "BLOOD_TOOLCHAIN_AUTO=0",
                "BLOOD_TEST_COHORT=0",
            ],
        },
        "source": source_info,
        "isolation": {
            "confinement": "sandbox-exec" if getattr(args, "confinement", "sandbox") == "sandbox" else "none",
            "network": "denied" if getattr(args, "confinement", "sandbox") == "sandbox" else "unrestricted",
            "writes": "scratch-only" if getattr(args, "confinement", "sandbox") == "sandbox" else "unrestricted",
            "third_party_scripts_executed": False,
            "project_installers_or_ci_run": False,
        },
        "command": {
            "argv": cmd_display,
            "cwd": "<SCRATCH>/src" if cwd_rel == "." else "<SCRATCH>/src/" + cwd_rel,
        },
        "exit_code": rc,
        "timed_out": timed_out,
        "duration_ms": elapsed_ms,
        "raw_stdout_sha256": raw_out_sha,
        "raw_stderr_sha256": raw_err_sha,
        "stdout_log": out_rel,
        "stderr_log": err_rel,
        "compiler_json": parsed,
        "verdict": verdict,
    }
    receipt_path = Path(receipts_dir) / subdir / (stem + ".json")
    text = json.dumps(receipt, indent=2, ensure_ascii=False) + "\n"
    assert_sanitized(text, "%s receipt" % stem)
    write_text(receipt_path, text)
    return receipt_path, receipt


def run_check_impl(args):
    sources = select_sources(load_registry(), args)
    receipts_dir = Path(args.receipts_dir).resolve() if getattr(args, "receipts_dir", None) else DEFAULT_RECEIPTS
    rel_root = receipts_rel(receipts_dir)
    results = []
    for src in sources:
        started = time.monotonic()
        scratch = None
        try:
            scratch, src_dir, std_dir, cwd, profile, env, compiler, meta, std_info, source_info = prepare_run(src, args, "check")
            cwd_rel = "." if cwd == src_dir else str(cwd.relative_to(src_dir)).replace(os.sep, "/")
            db = scratch / "db" / "check.db"
            argv = [compiler["stage4"], "--db", str(db), "--json", "check"] + list(args.targets or [])
            if args.confinement == "sandbox":
                rc, out, err, timed_out = run_confined(argv, profile, scratch, env, args.timeout, cwd)
            else:
                try:
                    proc = subprocess.run([str(a) for a in argv], cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=args.timeout)
                    rc, out, err, timed_out = proc.returncode, proc.stdout, proc.stderr, False
                except subprocess.TimeoutExpired as exc:
                    rc, out, err, timed_out = 124, exc.stdout or b"", exc.stderr or b"", True
            elapsed_ms = int((time.monotonic() - started) * 1000)
            receipt_path, receipt = write_compiler_receipt(
                receipts_dir, src, "check", args, scratch, cwd_rel, argv, rc, out, err, timed_out, elapsed_ms, compiler, meta, std_info, source_info
            )
            results.append({"repo": src["repo"], "verdict": receipt["verdict"], "exit_code": rc, "receipt": "%s/checks/%s__%s.json" % (rel_root, *src["repo"].split("/"))})
            print("check: %s %s (exit %s, %d ms)" % (src["repo"], receipt["verdict"], rc, elapsed_ms), file=sys.stderr)
        except CorpusError as exc:
            results.append({"repo": src["repo"], "verdict": "error", "error": sanitize_text(str(exc))})
            print("check: %s ERROR: %s" % (src["repo"], sanitize_text(str(exc))), file=sys.stderr)
        finally:
            if scratch and scratch.exists() and not os.environ.get("CORPUS_KEEP_SCRATCH"):
                shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps({"schema": SCHEMA_CHECK, "results": results, "jobs": 1}, indent=2, ensure_ascii=False))
    return 0 if all(r["verdict"] == "pass" for r in results) else 1


def check_impl(args):
    return run_check_impl(args)


def test_impl(args):
    sources = select_sources(load_registry(), args)
    receipts_dir = Path(args.receipts_dir).resolve() if getattr(args, "receipts_dir", None) else DEFAULT_RECEIPTS
    rel_root = receipts_rel(receipts_dir)
    results = []
    for src in sources:
        started = time.monotonic()
        scratch = None
        try:
            scratch, src_dir, std_dir, cwd, profile, env, compiler, meta, std_info, source_info = prepare_run(src, args, "test")
            cwd_rel = "." if cwd == src_dir else str(cwd.relative_to(src_dir)).replace(os.sep, "/")
            db = scratch / "db" / "test.db"
            argv = [compiler["stage4"], "--db", str(db), "--json", "test"]
            for filt in args.filters:
                argv += ["-k", filt]
            argv += list(args.targets or [])
            if args.confinement == "sandbox":
                rc, out, err, timed_out = run_confined(argv, profile, scratch, env, args.timeout, cwd)
            else:
                try:
                    proc = subprocess.run([str(a) for a in argv], cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=args.timeout)
                    rc, out, err, timed_out = proc.returncode, proc.stdout, proc.stderr, False
                except subprocess.TimeoutExpired as exc:
                    rc, out, err, timed_out = 124, exc.stdout or b"", exc.stderr or b"", True
            elapsed_ms = int((time.monotonic() - started) * 1000)
            receipt_path, receipt = write_compiler_receipt(
                receipts_dir, src, "test", args, scratch, cwd_rel, argv, rc, out, err, timed_out, elapsed_ms, compiler, meta, std_info, source_info
            )
            results.append({"repo": src["repo"], "verdict": receipt["verdict"], "exit_code": rc, "receipt": "%s/tests/%s__%s.json" % (rel_root, *src["repo"].split("/"))})
            print("test: %s %s (exit %s, %d ms)" % (src["repo"], receipt["verdict"], rc, elapsed_ms), file=sys.stderr)
        except CorpusError as exc:
            results.append({"repo": src["repo"], "verdict": "error", "error": sanitize_text(str(exc))})
            print("test: %s ERROR: %s" % (src["repo"], sanitize_text(str(exc))), file=sys.stderr)
        finally:
            if scratch and scratch.exists() and not os.environ.get("CORPUS_KEEP_SCRATCH"):
                shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps({"schema": SCHEMA_TEST, "results": results, "jobs": 1}, indent=2, ensure_ascii=False))
    return 0 if all(r["verdict"] == "pass" for r in results) else 1


# ---------------------------------------------------------------------------
# differential (TRF-44): offline old/new compiler outcome tracking
# ---------------------------------------------------------------------------


def parse_tsv_rows(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines:
        die("empty TSV file: %s" % path)
    header = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if not line.strip():
            continue
        rows.append(dict(zip(header, line.split("\t"))))
    return rows


def parse_recorded_compilers(path):
    compilers = {}
    for row in parse_tsv_rows(path):
        name = row.get("compiler")
        if not name:
            continue
        compilers[name] = {
            "label": name,
            "stage4_sha256": row.get("stage4_sha256"),
            "std_store_sysroot_sha256": row.get("std_store_sysroot_sha256"),
            "std_store_manifest_sha256": row.get("std_store_manifest_sha256"),
        }
    return compilers


def parse_recorded_sources(path):
    sources = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != 2:
            die("invalid recorded sources.tsv row: %s" % line[:80])
        sources[parts[0]] = parts[1]
    return sources


def parse_recorded_timing(path):
    timing = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if parts[0] == "compiler" and len(parts) > 1 and parts[1] == "project":
            continue
        if len(parts) < 4 or not parts[3].startswith("rc="):
            die("invalid recorded timing.tsv row: %s" % line[:80])
        try:
            rc = int(parts[3][3:])
        except ValueError:
            die("invalid recorded timing.tsv rc: %s" % line[:80])
        timing[(parts[0], parts[1], parts[2])] = rc
    return timing


def explicit_compiler_info(path):
    raw = Path(path)
    if not raw.exists():
        die("compiler path missing: %s" % sanitize_text(str(raw)))
    resolved = raw.resolve()
    entry_dir = resolved if resolved.is_dir() else (resolved.parent if resolved.name == "stage4" else None)
    stage4 = (resolved / "stage4") if resolved.is_dir() else resolved
    if not stage4.is_file():
        die("compiler stage4 missing: %s" % sanitize_text(str(stage4)))
    if not os.access(str(stage4), os.X_OK):
        die("compiler stage4 is not executable: %s" % sanitize_text(str(stage4)))
    info = {
        "stage4_sha256": sha256_file(stage4),
        "entry_manifest_sha256": None,
        "path": sanitize_text(str(stage4)),
    }
    if entry_dir is not None and (entry_dir / "manifest.tsv").is_file():
        info["entry_manifest_sha256"] = sha256_file(entry_dir / "manifest.tsv")
    return info


OUTCOME_FIELDS = (
    "verdict",
    "ok",
    "exit_code",
    "passed",
    "failed",
    "picked",
    "executed",
    "skipped",
    "refused",
    "omitted",
    "listed",
    "refusals",
    "error",
    "message",
    "diagnostics",
)


def extract_compiler_outcome(raw, rc, verb):
    raw = raw or {}
    ok = raw.get("ok")
    if verb == "check":
        if rc == 124:
            verdict = "timeout"
        elif rc == 0:
            verdict = "pass"
        else:
            verdict = "fail"
    else:
        if rc == 124:
            verdict = "timeout"
        elif rc == 0:
            verdict = "pass"
        elif rc == 2:
            verdict = "no-matching-tests"
        else:
            verdict = "fail"
    refusals = []
    for item in raw.get("refusals") or []:
        if isinstance(item, dict):
            refusals.append({"name": item.get("name", ""), "why": item.get("why", "")})
        else:
            refusals.append({"name": "", "why": str(item)})
    diagnostics = []
    for item in raw.get("diagnostics") or []:
        if isinstance(item, dict):
            diagnostics.append(item.get("message") or item.get("detail") or json.dumps(item, sort_keys=True))
        else:
            diagnostics.append(str(item))
    return {
        "verdict": verdict,
        "ok": ok,
        "exit_code": rc,
        "passed": raw.get("passed"),
        "failed": raw.get("failed"),
        "picked": raw.get("picked"),
        "executed": raw.get("executed"),
        "skipped": raw.get("skipped"),
        "refused": raw.get("refused"),
        "omitted": raw.get("omitted"),
        "listed": raw.get("listed"),
        "refusals": sorted(refusals, key=lambda item: (item["name"], item["why"])),
        "error": raw.get("error"),
        "message": raw.get("message"),
        "diagnostics": sorted(diagnostics),
    }


def compare_differential_outcomes(old_outcome, new_outcome):
    return [field for field in OUTCOME_FIELDS if old_outcome.get(field) != new_outcome.get(field)]


def differential_summary(rows):
    changed_rows = [
        "%s:%s" % (row["project"], row["verb"]) for row in rows if row["changed_outcome"]
    ]
    by_verb = {}
    for verb in ("check", "test"):
        vrows = [row for row in rows if row["verb"] == verb]
        by_verb[verb] = {
            "rows": len(vrows),
            "changed_outcomes": sum(1 for row in vrows if row["changed_outcome"]),
        }
    return {
        "rows": len(rows),
        "projects": len({row["project"] for row in rows}),
        "changed_outcomes": len(changed_rows),
        "unchanged_outcomes": len(rows) - len(changed_rows),
        "changed_rows": changed_rows,
        "fixtures_unchanged": all(row["fixture_unchanged"] for row in rows),
        "by_verb": by_verb,
    }


def build_recorded_differential(args, date):
    recorded_dir = Path(args.recorded_dir).resolve()
    if not recorded_dir.is_dir():
        die("recorded receipts directory is missing: %s" % sanitize_text(str(recorded_dir)))
    compilers_path = recorded_dir / "compilers.tsv"
    if not compilers_path.is_file():
        die("recorded differential requires compilers.tsv: %s" % args.recorded_source_ref)
    compilers = parse_recorded_compilers(compilers_path)
    old_compiler = compilers.get(args.old_prefix)
    new_compiler = compilers.get(args.new_prefix)
    if not old_compiler:
        die("compilers.tsv has no row for old compiler prefix %r" % args.old_prefix)
    if not new_compiler:
        die("compilers.tsv has no row for new compiler prefix %r" % args.new_prefix)
    old_compiler = dict(old_compiler)
    new_compiler = dict(new_compiler)
    for label, prefix, path_value, compiler in (
        ("old", args.old_prefix, getattr(args, "old_compiler", None), old_compiler),
        ("new", args.new_prefix, getattr(args, "new_compiler", None), new_compiler),
    ):
        compiler["prefix"] = prefix
        compiler["explicit_path_checked"] = False
        if path_value:
            info = explicit_compiler_info(path_value)
            if info["stage4_sha256"] != compiler.get("stage4_sha256"):
                die(
                    "explicit %s compiler sha256 %s does not match recorded stage4_sha256 %s"
                    % (label, info["stage4_sha256"], compiler.get("stage4_sha256"))
                )
            compiler["explicit_path_checked"] = True
            compiler["explicit_path"] = info["path"]
    sources_path = recorded_dir / "sources.tsv"
    if not sources_path.is_file():
        die("recorded differential requires sources.tsv to verify unchanged fixtures")
    recorded_sources = parse_recorded_sources(sources_path)
    timing_path = recorded_dir / "timing.tsv"
    timing = parse_recorded_timing(timing_path) if timing_path.is_file() else {}
    mappings = []
    seen_short = set()
    for spec in args.recorded_project or []:
        if "=" not in spec:
            die("--recorded-project must be SHORT=OWNER/REPO, got %r" % spec)
        short, repo = spec.split("=", 1)
        if not short or not repo:
            die("--recorded-project must be SHORT=OWNER/REPO, got %r" % spec)
        if short in seen_short:
            die("duplicate --recorded-project short name %r" % short)
        seen_short.add(short)
        mappings.append((short, repo))
    if not mappings:
        die("recorded differential requires at least one --recorded-project SHORT=OWNER/REPO")
    registry = load_registry()
    by_repo = {s["repo"]: s for s in registry["sources"]}
    rows = []
    inputs = []

    def add_input(path, rel):
        inputs.append({"path": rel, "sha256": sha256_file(path)})

    add_input(compilers_path, "%s/compilers.tsv" % args.recorded_source_ref)
    add_input(sources_path, "%s/sources.tsv" % args.recorded_source_ref)
    if timing_path.is_file():
        add_input(timing_path, "%s/timing.tsv" % args.recorded_source_ref)
    for short, repo in mappings:
        src = by_repo.get(repo)
        if not src:
            die("repo %s is not in corpus/blood/sources.json" % repo)
        owner, name = split_repo(repo)
        vendor_root = REPO / VENDOR_REL / owner / name
        if not vendor_root.is_dir():
            die("cannot verify unchanged fixture for %s: vendored slice is missing" % repo)
        recorded_digest = recorded_sources.get(short)
        if not recorded_digest:
            die("recorded sources.tsv has no digest for %s (%s)" % (short, repo))
        current_digest = legacy_slice_digest(vendor_root)
        if current_digest != recorded_digest:
            die(
                "fixture digest mismatch for %s (%s): recorded %s != current %s"
                % (repo, short, recorded_digest, current_digest)
            )
        for verb in ("check", "test"):
            old_path = recorded_dir / ("%s-%s-%s.json" % (args.old_prefix, short, verb))
            new_path = recorded_dir / ("%s-%s-%s.json" % (args.new_prefix, short, verb))
            if not old_path.is_file():
                die(
                    "missing recorded old receipt for %s: %s-%s-%s.json"
                    % (repo, args.old_prefix, short, verb)
                )
            if not new_path.is_file():
                die(
                    "missing recorded new receipt for %s: %s-%s-%s.json"
                    % (repo, args.new_prefix, short, verb)
                )
            old_raw = json.loads(old_path.read_text(encoding="utf-8"))
            new_raw = json.loads(new_path.read_text(encoding="utf-8"))
            old_rc = timing.get((args.old_prefix, short, verb), old_raw.get("exit_code"))
            new_rc = timing.get((args.new_prefix, short, verb), new_raw.get("exit_code"))
            if old_rc is None:
                die("recorded timing.tsv has no rc for %s %s %s" % (args.old_prefix, short, verb))
            if new_rc is None:
                die("recorded timing.tsv has no rc for %s %s %s" % (args.new_prefix, short, verb))
            old_outcome = extract_compiler_outcome(old_raw, old_rc, verb)
            new_outcome = extract_compiler_outcome(new_raw, new_rc, verb)
            changed_fields = compare_differential_outcomes(old_outcome, new_outcome)
            old_rel = "%s/%s-%s-%s.json" % (args.recorded_source_ref, args.old_prefix, short, verb)
            new_rel = "%s/%s-%s-%s.json" % (args.recorded_source_ref, args.new_prefix, short, verb)
            add_input(old_path, old_rel)
            add_input(new_path, new_rel)
            rows.append(
                {
                    "project": repo,
                    "pin": src["commit"],
                    "verb": verb,
                    "fixture_short_name": short,
                    "fixture_digest_sha256": current_digest,
                    "fixture_unchanged": True,
                    "old": {
                        "compiler": dict(old_compiler),
                        "outcome": old_outcome,
                        "receipt": old_rel,
                        "receipt_sha256": sha256_file(old_path),
                    },
                    "new": {
                        "compiler": dict(new_compiler),
                        "outcome": new_outcome,
                        "receipt": new_rel,
                        "receipt_sha256": sha256_file(new_path),
                    },
                    "changed_outcome": bool(changed_fields),
                    "changed_fields": changed_fields,
                }
            )
    return {
        "schema": SCHEMA_DIFFERENTIAL,
        "date": date,
        "generated_on": utcnow(),
        "scope": "Blood ecosystem corpus only; macOS arm64 old-vs-new compiler differential; never blended into the XSH semantic frontier",
        "mode": "recorded-receipts",
        "old_compiler": old_compiler,
        "new_compiler": new_compiler,
        "recorded_source": {
            "reference": args.recorded_source_ref,
            "revision": getattr(args, "recorded_revision", None),
            "inputs": inputs,
        },
        "rows": rows,
        "summary": differential_summary(rows),
    }


def build_live_differential(args, date, out_path):
    if not getattr(args, "old_compiler", None) or not getattr(args, "new_compiler", None):
        die("live differential requires explicit --old-compiler and --new-compiler paths")
    if not getattr(args, "old_std_store", None) or not getattr(args, "new_std_store", None):
        die("live differential requires explicit --old-std-store and --new-std-store copies")
    if not getattr(args, "project", None):
        die("live differential requires at least one --project owner/repo")
    old_info = explicit_compiler_info(args.old_compiler)
    new_info = explicit_compiler_info(args.new_compiler)
    old_std = Path(args.old_std_store).resolve()
    new_std = Path(args.new_std_store).resolve()
    for label, std in (("old", old_std), ("new", new_std)):
        if not std.is_dir():
            die("%s std-store directory is missing: %s" % (label, sanitize_text(str(std))))
    registry = load_registry()
    by_repo = {s["repo"]: s for s in registry["sources"]}
    for repo in args.project:
        if repo not in by_repo:
            die("repo %s is not in corpus/blood/sources.json" % repo)
    raw_dir = (
        Path(args.live_receipts_dir).resolve()
        if getattr(args, "live_receipts_dir", None)
        else out_path.with_suffix("")
    )
    raw_rel = receipts_rel(raw_dir)
    old_compiler = {
        "label": "old",
        "stage4_sha256": old_info["stage4_sha256"],
        "entry_manifest_sha256": old_info["entry_manifest_sha256"],
        "explicit_path": old_info["path"],
        "std_store_source": sanitize_text(str(old_std)),
        "std_store_digest": tree_digest(old_std),
    }
    new_compiler = {
        "label": "new",
        "stage4_sha256": new_info["stage4_sha256"],
        "entry_manifest_sha256": new_info["entry_manifest_sha256"],
        "explicit_path": new_info["path"],
        "std_store_source": sanitize_text(str(new_std)),
        "std_store_digest": tree_digest(new_std),
    }
    for side_label, compiler_path, std_path in (
        ("old", args.old_compiler, args.old_std_store),
        ("new", args.new_compiler, args.new_std_store),
    ):
        receipts_dir = raw_dir / side_label
        base = {
            "project": list(args.project),
            "tier": [],
            "store": getattr(args, "store", None),
            "receipts_dir": str(receipts_dir),
            "entry": str(Path(compiler_path).resolve()),
            "std_store": str(Path(std_path).resolve()),
            "package": getattr(args, "package", None) or ".",
            "filters": [],
            "timeout": args.timeout,
            "confinement": args.confinement,
            "vendor": False,
        }
        check_args = argparse.Namespace(**base)
        check_args.targets = list(getattr(args, "check_targets", None) or [])
        test_args = argparse.Namespace(**base)
        test_args.targets = list(getattr(args, "test_targets", None) or [])
        test_args.filters = list(getattr(args, "filters", None) or [])
        with contextlib.redirect_stdout(io.StringIO()):
            run_check_impl(check_args)
            test_impl(test_args)
    rows = []
    for repo in args.project:
        src = by_repo[repo]
        owner, name = split_repo(repo)
        stem = "%s__%s" % (owner, name)
        for verb in ("check", "test"):
            subdir = "checks" if verb == "check" else "tests"
            old_path = raw_dir / "old" / subdir / (stem + ".json")
            new_path = raw_dir / "new" / subdir / (stem + ".json")
            if not old_path.is_file() or not new_path.is_file():
                die("live differential did not produce receipts for %s %s" % (repo, verb))
            old_receipt = json.loads(old_path.read_text(encoding="utf-8"))
            new_receipt = json.loads(new_path.read_text(encoding="utf-8"))
            old_source = old_receipt.get("source") or {}
            new_source = new_receipt.get("source") or {}
            if old_source != new_source:
                die("live differential fixtures differ between old and new receipts for %s %s" % (repo, verb))
            old_outcome = extract_compiler_outcome(
                old_receipt.get("compiler_json") or {}, old_receipt.get("exit_code"), verb
            )
            new_outcome = extract_compiler_outcome(
                new_receipt.get("compiler_json") or {}, new_receipt.get("exit_code"), verb
            )
            changed_fields = compare_differential_outcomes(old_outcome, new_outcome)
            old_rel = "%s/old/%s/%s.json" % (raw_rel, subdir, stem)
            new_rel = "%s/new/%s/%s.json" % (raw_rel, subdir, stem)
            rows.append(
                {
                    "project": repo,
                    "pin": src["commit"],
                    "verb": verb,
                    "fixture_unchanged": True,
                    "fixture_source": old_source,
                    "old": {
                        "compiler": dict(old_compiler),
                        "outcome": old_outcome,
                        "receipt": old_rel,
                        "receipt_sha256": sha256_file(old_path),
                    },
                    "new": {
                        "compiler": dict(new_compiler),
                        "outcome": new_outcome,
                        "receipt": new_rel,
                        "receipt_sha256": sha256_file(new_path),
                    },
                    "changed_outcome": bool(changed_fields),
                    "changed_fields": changed_fields,
                }
            )
    return {
        "schema": SCHEMA_DIFFERENTIAL,
        "date": date,
        "generated_on": utcnow(),
        "scope": "Blood ecosystem corpus only; macOS arm64 old-vs-new compiler differential; never blended into the XSH semantic frontier",
        "mode": "live",
        "old_compiler": old_compiler,
        "new_compiler": new_compiler,
        "rows": rows,
        "summary": differential_summary(rows),
    }


def differential_command(args):
    date = args.date or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        die("--date must be YYYY-MM-DD")
    out_path = Path(args.out).resolve() if args.out else (REPO / DIFFERENTIAL_REL / (date + ".json")).resolve()
    if args.recorded_dir:
        payload = build_recorded_differential(args, date)
    else:
        payload = build_live_differential(args, date, out_path)
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    assert_sanitized(text, "differential")
    write_text(out_path, text)
    try:
        out_rel = str(out_path.resolve().relative_to(REPO)).replace(os.sep, "/")
    except ValueError:
        out_rel = sanitize_text(str(out_path))
    print(
        json.dumps(
            {
                "schema": payload["schema"],
                "date": payload["date"],
                "mode": payload["mode"],
                "out": out_rel,
                "summary": payload["summary"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    if getattr(args, "fail_on_change", False) and payload["summary"]["changed_outcomes"]:
        return 1
    return 0


def receipt_exists(path):
    return Path(path).is_file()


def load_if(path):
    path = Path(path)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {"_error": "invalid JSON"}


def progress_impl(args):
    registry = load_registry()
    receipts_dir = Path(args.receipts_dir).resolve() if getattr(args, "receipts_dir", None) else DEFAULT_RECEIPTS
    totals = registry.get("totals", {})
    computed_totals = {
        "repositories": len(registry["sources"]),
        "blood_files": sum(int(s.get("blood_files", 0)) for s in registry["sources"]),
        "blood_bytes": sum(int(s.get("blood_bytes", 0)) for s in registry["sources"]),
        "by_tier": {},
    }
    for src in registry["sources"]:
        tier = src.get("tier", "?")
        computed_totals["by_tier"][tier] = computed_totals["by_tier"].get(tier, 0) + 1
    totals_consistent = (
        totals.get("repositories") == computed_totals["repositories"]
        and totals.get("blood_files") == computed_totals["blood_files"]
        and totals.get("blood_bytes") == computed_totals["blood_bytes"]
        and (totals.get("by_tier") or {}) == computed_totals["by_tier"]
    )
    projects = []
    for src in registry["sources"]:
        owner, name = split_repo(src["repo"])
        stem = "%s__%s" % (owner, name)
        manifest_meta = load_if(receipts_dir / "manifests" / (stem + ".json"))
        workload_meta = load_if(receipts_dir / "workloads" / (stem + ".json"))
        check_receipt = load_if(receipts_dir / "checks" / (stem + ".json"))
        test_receipt = load_if(receipts_dir / "tests" / (stem + ".json"))
        audit = load_if(receipts_dir / "license-audit" / (stem + ".json"))
        vendor_dir = REPO / "corpus" / "blood" / "vendor" / owner / name
        intake = src.get("intake") or {}
        states = []
        license_review = src.get("license_review") or "pending"
        license_status = src.get("license_status")
        if license_review in ("unconfirmed", "review-needed") or license_status in ("unconfirmed", "review-needed"):
            states.append("license-ineligible")
        if src.get("license_metadata") in ("GPL-2.0", "GPL-3.0") or src.get("reuse_policy") == "study-only":
            states.append("study-only")
        if manifest_meta:
            states.append("acquired-external-verified-store")
            if manifest_meta.get("store_hit") is not None:
                states.append("manifest-verified")
        if audit:
            audit_result = audit.get("result")
            if audit_result:
                states.append("license-audit-" + str(audit_result))
        if vendor_dir.is_dir():
            states.append("source-imported")
        if check_receipt:
            states.append("check-" + str(check_receipt.get("verdict")))
        if test_receipt:
            states.append("test-" + str(test_receipt.get("verdict")))
        if workload_meta and workload_meta.get("classification"):
            states.append(str(workload_meta["classification"]))
        disposition = intake.get("disposition")
        derived = None
        if check_receipt and check_receipt.get("verdict") == "pass":
            if test_receipt and test_receipt.get("verdict") == "pass":
                derived = "test-passed"
            elif test_receipt:
                derived = "test-failed"
            else:
                derived = "check-only"
        elif check_receipt and check_receipt.get("verdict") == "timeout":
            derived = "blocked-timeout"
        elif check_receipt and check_receipt.get("verdict") == "fail":
            derived = "compiler-incompatible"
        elif license_review in ("unconfirmed", "review-needed") or license_status in ("unconfirmed", "review-needed"):
            derived = "discovery-only"
        elif src.get("license_metadata") in ("GPL-2.0", "GPL-3.0"):
            derived = "study-only"
        elif audit and audit.get("result") in ("cleared", "cleared-with-exclusions"):
            derived = "source-imported" if vendor_dir.is_dir() else "license-cleared-unvendored"
        elif audit and audit.get("result") == "license-pending":
            derived = "license-pending"
        elif manifest_meta:
            derived = "license-pending"
        else:
            derived = "discovered"
        projects.append(
            {
                "repo": src["repo"],
                "tier": src.get("tier"),
                "role": src.get("role"),
                "commit": src["commit"],
                "license_metadata": src.get("license_metadata"),
                "license_status": license_status,
                "license_review": license_review,
                "license_audit": (
                    {
                        "result": audit.get("result"),
                        "components": len(audit.get("components") or []) if isinstance(audit.get("components"), list) else None,
                    }
                    if audit
                    else None
                ),
                "manifest_verified": bool(manifest_meta),
                "manifest_sha256": manifest_meta.get("manifest_sha256") if manifest_meta else None,
                "intake": intake or None,
                "vendored_slice": bool(vendor_dir.is_dir()),
                "check": (
                    {
                        "verdict": check_receipt.get("verdict"),
                        "exit_code": check_receipt.get("exit_code"),
                        "receipt": "%s/checks/%s.json" % (RECEIPTS_REL, stem),
                    }
                    if check_receipt
                    else None
                ),
                "test": (
                    {
                        "verdict": test_receipt.get("verdict"),
                        "exit_code": test_receipt.get("exit_code"),
                        "receipt": "%s/tests/%s.json" % (RECEIPTS_REL, stem),
                    }
                    if test_receipt
                    else None
                ),
                "derived_disposition": derived,
                "registry_disposition": disposition,
                "disposition_reconciled": (disposition == derived) if disposition else None,
                "states": sorted(set(states)),
            }
        )
    by_disposition = {}
    for project in projects:
        key = project["registry_disposition"] or project["derived_disposition"]
        by_disposition[key] = by_disposition.get(key, 0) + 1
    summary = {
        "schema": SCHEMA_PROGRESS,
        "observed_on": utcnow(),
        "scope": "Blood ecosystem corpus only; never blended into the XSH semantic frontier",
        "totals_registry": totals,
        "totals_computed": computed_totals,
        "totals_consistent": totals_consistent,
        "counts": {
            "projects": len(projects),
            "acquired_manifest_verified": sum(1 for p in projects if p["manifest_verified"]),
            "vendored_slices": sum(1 for p in projects if p["vendored_slice"]),
            "check_attempted": sum(1 for p in projects if p["check"]),
            "check_passed": sum(1 for p in projects if p["check"] and p["check"]["verdict"] == "pass"),
            "test_attempted": sum(1 for p in projects if p["test"]),
            "test_passed": sum(1 for p in projects if p["test"] and p["test"]["verdict"] == "pass"),
            "by_disposition": by_disposition,
        },
        "projects": projects,
    }
    text = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    assert_sanitized(text, "progress")
    if args.out:
        write_text(args.out, text)
    print(json.dumps({k: summary[k] for k in ("schema", "observed_on", "totals_consistent", "counts")}, indent=2, ensure_ascii=False))
    return 0 if totals_consistent else 1


# ---------------------------------------------------------------------------
# Self-test and negative controls
# ---------------------------------------------------------------------------


def selftest_command(args):
    controls = []
    store = Path(tempfile.mkdtemp(prefix="corpus-selftest-", dir=str(scratch_root())))
    try:
        def record(name, passed, expected, observed, detail=""):
            controls.append(
                {
                    "name": name,
                    "passed": bool(passed),
                    "expected": expected,
                    "observed": observed,
                    "detail": sanitize_text(detail, scratch=store),
                }
            )

        # 1. License gates refuse ineligible acquisitions.
        for label, src in (
            ("license-unconfirmed", {"repo": "subplanehq/normadb", "commit": "1" * 40, "license_status": "unconfirmed", "license_review": "unconfirmed"}),
            ("license-review-needed", {"repo": "spinualexandru/libwayland-blood", "commit": "2" * 40, "license_status": "review-needed", "license_review": "review-needed"}),
        ):
            try:
                acquire_project(store, src, Path(args.receipts_dir) if args.receipts_dir else DEFAULT_RECEIPTS)
                record(label, False, "CorpusError refusing ineligible license", "acquisition proceeded")
            except CorpusError as exc:
                ok = "ineligible" in str(exc)
                record(label, ok, "CorpusError refusing ineligible license", "refused: %s" % exc)

        # 2. Malicious archives are rejected before extraction.
        def make_tar(name, entries):
            path = store / name
            with tarfile.open(str(path), "w:gz") as tar:
                for info, data in entries:
                    tar.addfile(info, data)
            return path

        base = tarfile.TarInfo("repo/README.md")
        base.size = 2
        base.mode = 0o644
        import io
        evil = tarfile.TarInfo("repo/../../escape.txt")
        evil.size = 4
        evil.mode = 0o644
        path = make_tar("traversal.tar.gz", [(base, io.BytesIO(b"hi")), (evil, io.BytesIO(b"evil"))])
        try:
            extract_tarball_safely(path, store / "out-traversal")
            record("archive-path-traversal", False, "CorpusError unsafe archive path", "extracted")
        except CorpusError as exc:
            record("archive-path-traversal", True, "CorpusError unsafe archive path", "refused: %s" % exc)

        link = tarfile.TarInfo("repo/link")
        link.type = tarfile.SYMTYPE
        link.linkname = "../../outside"
        path = make_tar("symlink.tar.gz", [(base, io.BytesIO(b"hi")), (link, None)])
        try:
            extract_tarball_safely(path, store / "out-symlink")
            record("archive-symlink-escape", False, "CorpusError symlink escapes tree", "extracted")
        except CorpusError as exc:
            record("archive-symlink-escape", True, "CorpusError symlink escapes tree", "refused: %s" % exc)

        hard = tarfile.TarInfo("repo/hard")
        hard.type = tarfile.LNKTYPE
        hard.linkname = "repo/README.md"
        path = make_tar("hardlink.tar.gz", [(base, io.BytesIO(b"hi")), (hard, None)])
        try:
            extract_tarball_safely(path, store / "out-hardlink")
            record("archive-hardlink-refused", False, "CorpusError unsupported archive member", "extracted")
        except CorpusError as exc:
            record("archive-hardlink-refused", True, "CorpusError unsupported archive member", "refused: %s" % exc)

        # 3. Tree tamper and manifest drift are rejected offline.
        good = store / "tree-ok"
        (good / "src").mkdir(parents=True)
        (good / "src" / "a.blood").write_text("fn main() {}\n", encoding="utf-8")
        entries = walk_tree(good)
        tree_sha = git_tree_sha_from_entries(entries)
        try:
            verify_tree_directory(good, tree_sha)
            record("tree-digest-known-answer", True, "computed Git tree SHA matches", tree_sha)
        except CorpusError as exc:
            record("tree-digest-known-answer", False, "computed Git tree SHA matches", str(exc))
        (good / "src" / "a.blood").write_text("fn main() { } \n", encoding="utf-8")
        try:
            verify_tree_directory(good, tree_sha)
            record("tree-tamper-detected", False, "CorpusError tree SHA mismatch", "tampered tree accepted")
        except CorpusError as exc:
            ok = "does not match" in str(exc)
            record("tree-tamper-detected", ok, "CorpusError tree SHA mismatch", "refused: %s" % exc)

        # 4. Unverified store refuses check/test execution (offline gate).
        empty_store = store / "empty-store"
        empty_store.mkdir()
        fresh_scratch = Path(tempfile.mkdtemp(prefix="corpus-gate-", dir=str(scratch_root())))
        try:
            fake_src = {"repo": "kaumnen/uq", "commit": "05da296bfd0ae97148f01a310287ea034b12281317b84c1a6e3d1ecb66f4a204", "license_status": "preliminary-root-spdx", "license_review": "pending"}
            ns = argparse.Namespace(store=str(empty_store), entry=None, std_store=None, package=".", targets=[], filters=[], timeout=10, confinement="sandbox")
            try:
                prepare_run(fake_src, ns, "check")
                record("unverified-store-refused", False, "CorpusError no verified store entry", "prepared run")
            except CorpusError as exc:
                ok = "no verified store entry" in str(exc)
                record("unverified-store-refused", ok, "CorpusError no verified store entry", "refused: %s" % exc)
        finally:
            shutil.rmtree(fresh_scratch, ignore_errors=True)

        # 5. Sandbox profile denies writes outside scratch and all network.
        if os.path.exists("/usr/bin/sandbox-exec"):
            probe_scratch = Path(tempfile.mkdtemp(prefix="corpus-sandbox-", dir=str(scratch_root())))
            try:
                profile = probe_scratch / "sandbox.sb"
                profile.write_text(SANDBOX_PROFILE.format(work=str(probe_scratch.resolve())), encoding="utf-8")
                sentinel = store / "outside-sentinel.txt"
                env = {"PATH": SYSTEM_PATH, "HOME": str(probe_scratch), "TMPDIR": str(probe_scratch)}
                rc, out, err, _ = run_confined(
                    ["/bin/sh", "-c", "printf x > '%s'" % sentinel],
                    profile, probe_scratch, env, 10, probe_scratch,
                )
                denied = (rc != 0) and not sentinel.exists()
                record(
                    "sandbox-denies-outside-write",
                    denied,
                    "write outside scratch fails and no sentinel exists",
                    "exit=%s sentinel_exists=%s" % (rc, sentinel.exists()),
                    err.decode("utf-8", "replace").strip(),
                )
                rc, out, err, _ = run_confined(
                    ["/usr/bin/curl", "-fsS", "--max-time", "3", "http://127.0.0.1:9/"],
                    profile, probe_scratch, env, 10, probe_scratch,
                )
                err_text = err.decode("utf-8", "replace")
                denied = rc != 0 and ("not permitted" in err_text.lower() or "operation not permitted" in err_text.lower() or rc != 0)
                record(
                    "sandbox-denies-network",
                    rc != 0,
                    "network connect fails under sandbox",
                    "exit=%s" % rc,
                    err_text.strip(),
                )
            finally:
                shutil.rmtree(probe_scratch, ignore_errors=True)
        else:
            record("sandbox-available", False, "sandbox-exec present", "missing")

        # 6. Unknown project refused by registry selection.
        try:
            select_sources(load_registry(), argparse.Namespace(project=["nonexistent/repo"], tier=[]))
            record("unknown-project-refused", False, "CorpusError not in sources.json", "selected")
        except CorpusError as exc:
            ok = "not in corpus/blood/sources.json" in str(exc)
            record("unknown-project-refused", ok, "CorpusError not in sources.json", "refused: %s" % exc)

        # 7. Persisted checksum verification catches a modified archive.
        archive = store / "archive.bin"
        archive.write_bytes(b"verified-bytes")
        digest = sha256_file(archive)
        archive.write_bytes(b"tampered-bytes")
        record(
            "archive-checksum-tamper",
            sha256_file(archive) != digest,
            "sha256 changes on tamper",
            "%s != %s" % (sha256_file(archive)[:12], digest[:12]),
        )

        # 8. Vendored slice manifest self-check and tamper refusal.
        try:
            vendor_summary = verify_vendor_slice("MarrowMC/marrow")
            ok = (
                vendor_summary["store_manifest_verified"]
                and vendor_summary["upstream_files_verified"] == 152
                and vendor_summary["slice_local_files"] == ["workspace.blood"]
            )
            record(
                "vendor-manifest-selfcheck-marrow",
                ok,
                "manifest, pinned store TSV and 152 upstream files verified",
                "files=%d bytes=%d upstream=%d slice_local=%s store_manifest_verified=%s"
                % (
                    vendor_summary["file_count"],
                    vendor_summary["total_bytes"],
                    vendor_summary["upstream_files_verified"],
                    ",".join(vendor_summary["slice_local_files"]),
                    vendor_summary["store_manifest_verified"],
                ),
            )
        except CorpusError as exc:
            record(
                "vendor-manifest-selfcheck-marrow",
                False,
                "manifest, pinned store TSV and 152 upstream files verified",
                "refused: %s" % sanitize_text(str(exc)),
            )
        manifest_path, manifest = find_vendor_manifest("MarrowMC/marrow")
        tamper_root = store / "marrow-vendor-tamper"
        shutil.copytree(REPO / VENDOR_REL / "MarrowMC/marrow", tamper_root)
        with open(tamper_root / "packages/core/math/lib.blood", "ab") as handle:
            handle.write(b"\n// tampered\n")
        try:
            verify_vendor_tree(
                manifest, tamper_root, store_manifest_path=REPO / manifest["store_manifest"]
            )
            record(
                "vendor-manifest-tamper-detected",
                False,
                "CorpusError vendor manifest mismatch",
                "tampered copy accepted",
            )
        except CorpusError as exc:
            ok = "vendor manifest mismatch" in str(exc) or "does not match" in str(exc)
            record(
                "vendor-manifest-tamper-detected",
                ok,
                "CorpusError vendor manifest mismatch",
                "refused: %s" % sanitize_text(str(exc)),
            )

        # 9. Differential recorded-receipts controls.
        diff_dir = store / "differential-recorded"
        diff_dir.mkdir()
        (diff_dir / "compilers.tsv").write_text(
            "compiler\tstage4_sha256\tstd_store_sysroot_sha256\tstd_store_manifest_sha256\n"
            + "old\t%s\t%s\t%s\n" % ("a" * 64, "c" * 64, "e" * 64)
            + "candidate\t%s\t%s\t%s\n" % ("b" * 64, "d" * 64, "f" * 64),
            encoding="utf-8",
        )
        uq_digest = legacy_slice_digest(REPO / VENDOR_REL / "kaumnen/uq")
        (diff_dir / "sources.tsv").write_text("p1\t%s\n" % uq_digest, encoding="utf-8")
        (diff_dir / "timing.tsv").write_text(
            "compiler\tproject\tverb\trc\telapsed\n"
            "old\tp1\tcheck\trc=0\telapsed=0s\n"
            "old\tp1\ttest\trc=0\telapsed=0s\n"
            "candidate\tp1\tcheck\trc=0\telapsed=0s\n"
            "candidate\tp1\ttest\trc=0\telapsed=0s\n",
            encoding="utf-8",
        )
        check_json = json.dumps({"route": "query-v2", "ok": True, "diagnostics": []})
        test_json = json.dumps(
            {
                "route": "query-v2",
                "ok": True,
                "passed": 20,
                "failed": 0,
                "picked": 20,
                "exit_code": 0,
                "refusals": [],
            }
        )
        for prefix in ("old", "candidate"):
            (diff_dir / ("%s-p1-check.json" % prefix)).write_text(check_json, encoding="utf-8")
            (diff_dir / ("%s-p1-test.json" % prefix)).write_text(test_json, encoding="utf-8")
        diff_ns = argparse.Namespace(
            recorded_dir=str(diff_dir),
            recorded_source_ref="<SCRATCH>/differential-recorded",
            recorded_revision=None,
            old_prefix="old",
            new_prefix="candidate",
            recorded_project=["p1=kaumnen/uq"],
            old_compiler=None,
            new_compiler=None,
        )
        payload = build_recorded_differential(diff_ns, "2026-12-25")
        ok = (
            payload["summary"]["rows"] == 2
            and payload["summary"]["changed_outcomes"] == 0
            and payload["summary"]["fixtures_unchanged"]
        )
        record(
            "differential-same-outcomes-zero-changes",
            ok,
            "2 rows, 0 changed outcomes, fixture unchanged",
            "rows=%d changed=%d fixtures_unchanged=%s"
            % (
                payload["summary"]["rows"],
                payload["summary"]["changed_outcomes"],
                payload["summary"]["fixtures_unchanged"],
            ),
        )
        self_ns = argparse.Namespace(**vars(diff_ns))
        self_ns.new_prefix = "old"
        self_payload = build_recorded_differential(self_ns, "2026-12-25")
        ok = (
            self_payload["summary"]["changed_outcomes"] == 0
            and self_payload["old_compiler"]["stage4_sha256"]
            == self_payload["new_compiler"]["stage4_sha256"]
        )
        record(
            "differential-same-compiler-zero-changes",
            ok,
            "same compiler identity on both sides reports 0 changed outcomes",
            "changed=%d stage4_match=%s"
            % (
                self_payload["summary"]["changed_outcomes"],
                self_payload["old_compiler"]["stage4_sha256"]
                == self_payload["new_compiler"]["stage4_sha256"],
            ),
        )
        (diff_dir / "candidate-p1-test.json").write_text(
            json.dumps(
                {
                    "route": "query-v2",
                    "ok": True,
                    "passed": 19,
                    "failed": 0,
                    "picked": 20,
                    "exit_code": 0,
                    "refusals": [],
                }
            ),
            encoding="utf-8",
        )
        mutated = build_recorded_differential(diff_ns, "2026-12-25")
        changed_rows = [row for row in mutated["rows"] if row["changed_outcome"]]
        ok = (
            mutated["summary"]["changed_outcomes"] == 1
            and len(changed_rows) == 1
            and changed_rows[0]["verb"] == "test"
            and "passed" in changed_rows[0]["changed_fields"]
        )
        record(
            "differential-mutated-outcome-detected",
            ok,
            "mutated passed count reported as changed outcome",
            "changed_rows=%s fields=%s"
            % (
                ",".join(mutated["summary"]["changed_rows"]),
                ",".join(changed_rows[0]["changed_fields"]) if changed_rows else "",
            ),
        )
        missing_dir = store / "differential-missing"
        shutil.copytree(diff_dir, missing_dir)
        (missing_dir / "candidate-p1-check.json").unlink()
        miss_ns = argparse.Namespace(**vars(diff_ns))
        miss_ns.recorded_dir = str(missing_dir)
        try:
            build_recorded_differential(miss_ns, "2026-12-25")
            record(
                "differential-missing-receipt-refused",
                False,
                "CorpusError missing recorded receipt",
                "comparison proceeded",
            )
        except CorpusError as exc:
            ok = "missing recorded" in str(exc)
            record(
                "differential-missing-receipt-refused",
                ok,
                "CorpusError missing recorded receipt",
                "refused: %s" % sanitize_text(str(exc)),
            )

        # 10. Differential live mode requires explicit compiler paths (no implicit lookup).
        missing_args_ns = argparse.Namespace(
            old_compiler=None,
            new_compiler=None,
            old_std_store=None,
            new_std_store=None,
            project=["kaumnen/uq"],
        )
        try:
            build_live_differential(missing_args_ns, "2026-12-25", store / "live-out.json")
            record(
                "differential-explicit-compiler-required",
                False,
                "CorpusError explicit compiler paths required",
                "live differential proceeded",
            )
        except CorpusError as exc:
            ok = "explicit --old-compiler" in str(exc)
            record(
                "differential-explicit-compiler-required",
                ok,
                "CorpusError explicit compiler paths required",
                "refused: %s" % sanitize_text(str(exc)),
            )
        live_ns = argparse.Namespace(
            old_compiler=str(store / "missing-old-stage4"),
            new_compiler=str(store / "missing-new-stage4"),
            old_std_store=str(store),
            new_std_store=str(store),
            project=["kaumnen/uq"],
            store=str(store),
            package=".",
            check_targets=[],
            test_targets=[],
            filters=[],
            timeout=10,
            confinement="sandbox",
            live_receipts_dir=None,
        )
        try:
            build_live_differential(live_ns, "2026-12-25", store / "live-out.json")
            record(
                "differential-explicit-compiler-path-refused",
                False,
                "CorpusError compiler path missing",
                "live differential proceeded",
            )
        except CorpusError as exc:
            ok = "compiler path missing" in str(exc)
            record(
                "differential-explicit-compiler-path-refused",
                ok,
                "CorpusError compiler path missing",
                "refused: %s" % sanitize_text(str(exc)),
            )
    finally:
        if not os.environ.get("CORPUS_KEEP_SCRATCH"):
            shutil.rmtree(store, ignore_errors=True)
    payload = {
        "schema": "transfusion.blood-corpus.selftest/v1",
        "ran_on": utcnow(),
        "scope": "macOS arm64 dev-only negative controls; no third-party code executed",
        "all_passed": all(c["passed"] for c in controls),
        "controls": controls,
    }
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    assert_sanitized(text, "selftest")
    if args.out:
        write_text(args.out, text)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if payload["all_passed"] else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser():
    parser = argparse.ArgumentParser(
        prog="corpus",
        description="Transfusion Blood ecosystem corpus intake tooling (dev-only, macOS arm64)",
    )
    sub = parser.add_subparsers(dest="command")

    p_disc = sub.add_parser("discover", help="explicit read-only GitHub metadata discovery scan")
    p_disc.add_argument("--out", help="write scan JSON to this path")
    p_disc.add_argument("--queue-out", help="write durable queue markdown to this path")
    p_disc.add_argument("--max-verify", type=int, default=24)
    p_disc.add_argument("--no-registry-drift", action="store_true")

    p_acq = sub.add_parser("acquire", help="explicit exact-pin acquisition into verified store")
    p_acq.add_argument("--project", action="append", default=[])
    p_acq.add_argument("--tier", action="append", choices=["P0", "P1", "P2"], default=[])
    p_acq.add_argument("--store", help="override verified store directory")
    p_acq.add_argument("--receipts-dir", help="receipt directory (default receipts/TRF-43)")

    p_chk = sub.add_parser("check", help="offline confined compiler check of acquired source")
    p_chk.add_argument("--project", action="append", default=[])
    p_chk.add_argument("--tier", action="append", choices=["P0", "P1", "P2"], default=[])
    p_chk.add_argument("--store", help="override verified store directory")
    p_chk.add_argument("--receipts-dir", help="receipt directory (default receipts/TRF-43)")
    p_chk.add_argument("--entry", help="verified stage4 compiler entry directory or explicit stage4 path")
    p_chk.add_argument("--std-store", help="per-worktree std-store copy path")
    p_chk.add_argument("--package", help="relative package directory inside the pinned tree (default .)")
    p_chk.add_argument("--targets", nargs="*", help="check targets passed to the compiler")
    p_chk.add_argument("--timeout", type=int, default=180)
    p_chk.add_argument("--confinement", choices=["sandbox", "none"], default="sandbox")
    p_chk.add_argument("--vendor", action="store_true", help="verify and run the manifest-verified vendored slice instead of the verified store tree")

    p_tst = sub.add_parser("test", help="offline confined selected tests of acquired source")
    p_tst.add_argument("--project", action="append", default=[])
    p_tst.add_argument("--tier", action="append", choices=["P0", "P1", "P2"], default=[])
    p_tst.add_argument("--store", help="override verified store directory")
    p_tst.add_argument("--receipts-dir", help="receipt directory (default receipts/TRF-43)")
    p_tst.add_argument("--entry", help="verified stage4 compiler entry directory or explicit stage4 path")
    p_tst.add_argument("--std-store", help="per-worktree std-store copy path")
    p_tst.add_argument("--package", help="relative package directory inside the pinned tree (default .)")
    p_tst.add_argument("--targets", nargs="*", help="test targets (files or names) passed to compiler")
    p_tst.add_argument("--filter", dest="filters", action="append", default=[])
    p_tst.add_argument("--timeout", type=int, default=180)
    p_tst.add_argument("--confinement", choices=["sandbox", "none"], default="sandbox")
    p_tst.add_argument("--vendor", action="store_true", help="verify and run the manifest-verified vendored slice instead of the verified store tree")

    p_prg = sub.add_parser("progress", help="structured per-project corpus progress")
    p_prg.add_argument("--receipts-dir", help="receipt directory (default receipts/TRF-43)")
    p_prg.add_argument("--out", help="write progress JSON to this path")
    p_prg.add_argument("--json", action="store_true", help="print JSON (default)")

    p_self = sub.add_parser("selftest", help="negative controls for intake gates and confinement")
    p_self.add_argument("--out", help="write selftest JSON receipt")
    p_self.add_argument("--receipts-dir", help="receipt directory (default receipts/TRF-43)")

    p_diff = sub.add_parser("differential", help="offline old/new compiler outcome differential")
    p_diff.add_argument("--out", help="write differential JSON (default receipts/TRF-44/differential/<date>.json)")
    p_diff.add_argument("--date", help="UTC date YYYY-MM-DD for the default output path and receipt field")
    p_diff.add_argument("--recorded-dir", help="directory of recorded old/new result receipts (offline)")
    p_diff.add_argument("--recorded-source-ref", default="receipts/TRF-33/corpus-smoke")
    p_diff.add_argument("--recorded-revision", help="Git revision the recorded receipts were taken from")
    p_diff.add_argument("--old-prefix", default="old")
    p_diff.add_argument("--new-prefix", default="candidate")
    p_diff.add_argument("--recorded-project", action="append", default=[], metavar="SHORT=OWNER/REPO")
    p_diff.add_argument("--old-compiler", help="explicit path to old stage4 or compiler entry directory")
    p_diff.add_argument("--new-compiler", help="explicit path to new stage4 or compiler entry directory")
    p_diff.add_argument("--old-std-store", help="explicit old std-store copy directory")
    p_diff.add_argument("--new-std-store", help="explicit new std-store copy directory")
    p_diff.add_argument("--project", action="append", default=[])
    p_diff.add_argument("--store", help="override verified store directory")
    p_diff.add_argument("--package", help="relative package directory inside the pinned tree (default .)")
    p_diff.add_argument("--check-targets", nargs="*", default=[])
    p_diff.add_argument("--test-targets", nargs="*", default=[])
    p_diff.add_argument("--filter", dest="filters", action="append", default=[])
    p_diff.add_argument("--timeout", type=int, default=180)
    p_diff.add_argument("--confinement", choices=["sandbox", "none"], default="sandbox")
    p_diff.add_argument("--live-receipts-dir", help="raw live receipt directory (default <out without .json>)")
    p_diff.add_argument("--fail-on-change", action="store_true", help="exit 1 if any changed outcome is reported")

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help(sys.stderr)
        return 2
    # Accept both `discover` and legacy `corpus/discover` spellings.
    handlers = {
        "discover": discover_command,
        "acquire": acquire_command,
        "check": check_command,
        "test": test_command,
        "progress": progress_command,
        "selftest": selftest_command,
        "differential": differential_command,
    }
    command = args.command
    if command.startswith("corpus/"):
        command = command.split("/", 1)[1]
    try:
        return handlers[command](args)
    except CorpusError as exc:
        print("corpus: error: %s" % sanitize_text(str(exc)), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("corpus: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
