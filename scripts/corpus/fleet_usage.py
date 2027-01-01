#!/usr/bin/env python3
"""Measure which XSH modules, methods and constructs the fleet calls.

Writes corpus/blood/fleet-usage.json from read-only fleet checkouts. The Rust
frontend (`xsht surface`) is the extractor. Two gaps in it are corrected here:

* constructors it never reports (set.from, error.failure, error.fail and
  json.schema) are counted by a lexical scan, which is compared with the
  frontend on every cleanly checked file;
* a method called on a propagated value (`read_text()?.trim()`) is dropped
  when its name belongs to several receivers. A scratch copy is rewritten to
  `(read_text()?).trim()` and extracted again, so the checker still names the
  receiver.

Standard library only; no network, no build, and nothing is written in a
checkout. Run one at a time: it takes several minutes of one CPU.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "transfusion.fleet-usage/v1"
CONSUMERS = {
    "stuff": "laputa-systems/stuff",
    "usr": "joshuarli/usr",
    "xsh": "laputa-systems/xsh",
    "buildlib": "laputa-systems/buildlib",
    "big-pile-of-xsh": "laputa-systems/big-pile-of-xsh",
    "xmcp": "laputa-systems/xmcp",
    "aincrad2": "joshuarli/aincrad2",
}
XSH_KEEP = re.compile(r"^(core|dev|stdlib)/")
XSH_DROP = re.compile(r"^(core/tests|dev/tests|dev/fixtures|dev/performance/(fixtures|corpus|oracle_mutants))/")
SUPPORT = re.compile(
    r"(^|/)(tests?|test_support|fixtures|goldens|probes|reference|bench|benchmarks|perf|performance)/"
    r"|(^|/)tests?[_-][^/]*$|[_-](tests?|checks|bench)\.xsh$|(^|/)test\.xsh$")
AUDIT = ROOT / "apps/bxsh/compat/fleet-audit"
USE = re.compile(r"^[ \t]*(?:export[ \t]+)?use[ \t]+([A-Za-z_][\w.]*)(?:[ \t]+as[ \t]+(\w+))?", re.M)
CALL = re.compile(r"(?<![\w.?/$-])([a-z_]\w*)\.([a-z_]\w*)(\s*\(|\s*\[[A-Z])?")
PROPAGATED = re.compile(r"\?\s*\.\s*([a-z_]\w*)")
WORD = re.compile(r"\w")
OPENERS = {")": "(", "]": "[", "}": "{"}
FILL, QUOTE, EDGE = "\x01", "\x02", "\x03"


def mask(source):
    """Blank comments and literal text at the same offsets; keep interpolated code.

    Returns the masked text and a map from each closing quote to the offset
    where that literal, with its prefix, starts.
    """
    out, ends, size = list(source), {}, len(source)

    def literal(i, prefix, quote, begin):
        raw, formatted = "r" in prefix, "f" in prefix
        while i < size:
            if source.startswith(quote, i):
                for k in range(i, i + len(quote)):
                    out[k] = QUOTE
                ends[i + len(quote) - 1] = begin
                return i + len(quote)
            char = source[i]
            if char == "\n" and quote == '"':
                return i
            if (char == "\\" and not raw) or (formatted and source.startswith("{{", i)):
                out[i] = FILL
                if i + 1 < size:
                    out[i + 1] = FILL
                i += 2
                continue
            lead = 1 if formatted and char == "{" else 2 if not raw and not formatted and source.startswith("${", i) else 0
            if lead:
                for k in range(lead):
                    out[i + k] = EDGE
                i = code(i + lead, True)
                continue
            if char != "\n":
                out[i] = FILL
            i += 1
        return i

    def code(i, inner):
        depth = 0
        while i < size:
            char = source[i]
            if char == '"':
                k, prefix = i - 1, ""
                while k >= 0 and source[k].isalpha() and len(prefix) < 4:
                    prefix = source[k] + prefix
                    k -= 1
                if len(prefix) > 3 or (k >= 0 and (source[k].isalnum() or source[k] == "_")):
                    prefix = ""
                quote = '"""' if source.startswith('"""', i) else '"'
                for k in range(i, i + len(quote)):
                    out[k] = QUOTE
                i = literal(i + len(quote), prefix, quote, i - len(prefix))
                continue
            if char == "#" and (i == 0 or source[i - 1] in " \t\n;{}(),"):
                while i < size and source[i] != "\n":
                    out[i] = FILL
                    i += 1
                continue
            if inner:
                if char in "{[(":
                    depth += 1
                elif char in "}])":
                    if depth == 0 and char == "}":
                        out[i] = EDGE
                        return i + 1
                    depth -= 1
            i += 1
        return i

    code(0, False)
    return "".join(out), ends


def chain_start(text, ends, stop):
    """Offset where the postfix chain that ends before `stop` begins, or None."""
    i = stop - 1
    while i >= 0:
        char = text[i]
        if char == "?":
            i -= 1
        elif char == QUOTE and i in ends:
            return ends[i]
        elif char in OPENERS:
            depth = 0
            while i >= 0:
                depth += (text[i] in ")]}") - (text[i] in "([{")
                if depth == 0:
                    break
                i -= 1
            if i < 0:
                return None
            begin, i = i, i - 1
            if char == "}":
                while i >= 0 and text[i] in " \t":
                    i -= 1
                word = i
                while word >= 0 and WORD.match(text[word]):
                    word -= 1
                if i >= 0 and (text[i] == ")" or (word < i and word >= 0 and text[word] == ".")):
                    continue
                return begin
            if not (i >= 0 and (WORD.match(text[i]) or text[i] in ")]?")):
                return begin
        elif WORD.match(char):
            while i >= 0 and WORD.match(text[i]):
                i -= 1
            if i < 0 or text[i] != ".":
                return i + 1
            i -= 1
            while i >= 0 and text[i] in " \t\n":
                i -= 1
            if i < 0 or not (WORD.match(text[i]) or text[i] in ")]}?" or (text[i] == QUOTE and i in ends)):
                return None
        else:
            return None
    return None


def parenthesize(source, sites):
    inserts = sorted([(a, 1, "(") for a, _, _ in sites] + [(b, 0, ")") for _, b, _ in sites])
    out, last = [], 0
    for offset, _, char in inserts:
        out += [source[last:offset], char]
        last = offset
    return "".join(out) + source[last:]


class Tool:
    def __init__(self, xsht, scratch):
        self.xsht, self.env = str(xsht), {"HOME": str(scratch / "home"), "TMPDIR": str(scratch), "PATH": "/usr/bin:/bin", "NO_COLOR": "1"}

    def run(self, cwd, args, module_path="", check=True):
        env = dict(self.env, **({"XSH_MODULE_PATH": module_path} if module_path else {}))
        done = subprocess.run(["nice", "-n", "15", self.xsht, *args], cwd=cwd, env=env, capture_output=True, text=True)
        if check and done.returncode:
            sys.exit("xsht %s failed in %s: %s" % (args[0], cwd, done.stderr[:400]))
        return done.stdout

    def surface(self, cwd, files, module_path=""):
        rows = {}
        for i in range(0, len(files), 300):
            for line in self.run(cwd, ["surface", "--format", "jsonl", *files[i:i + 300]], module_path).splitlines():
                row = json.loads(line)
                rows[row["file"]] = row
        return rows

    def error_lines(self, cwd, name, module_path):
        # An imported file can hold the error; only this file's own lines name its bad sites.
        lines = set()
        for text in self.run(cwd, ["check", "--format", "json", name], module_path, check=False).splitlines():
            item = json.loads(text) if text.startswith("{") else {}
            if item.get("severity") == "error" and item.get("file", "").endswith(name):
                lines.add(item["start_line"])
        return lines


def module_roots(base, repo, name):
    """Module path for a file that needs its launcher's: its ancestors, then shared roots."""
    here = base / repo
    parts = name.split("/")[:-1]
    found = []
    for i in range(len(parts), 0, -1):
        near = here / "/".join(parts[:i])
        found += [near, near / "src", near / "lib", near / "scripts"]
    shared = {
        "usr": ["tools/policy", "tools/api-launchers", "dotfiles", "tools/sync", "tools/checks", "tools/hook-fastpath",
                "tools/session", "tools/session/src", "tools/agent-run/src", "tools/ci-campaign/src",
                "tools/code-mode/src", "tools/subagent-bridge/src", "tools/experiment", "tools/xfx-adoption-d6",
                "tools/xfx-adoption", "tools"],
        "stuff": ["xsh/fleet", "xsh/repomod", "xsh"],
    }
    found += [here / p for p in shared.get(repo, [])] + [here]
    found += [base / p for p in ("buildlib/src", "buildlib/src/buildlib/xsh", "xmcp", "xmcp/mcp", "buildlib")]
    return ":".join(dict.fromkeys(str(p) for p in found if p.is_dir()))


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, check=True).stdout.strip()


def lexical(text, modules):
    """Count MODULE.FUNCTION uses, and calls into embedded stdlib.* modules."""
    calls, embedded, user, alias, std = collections.Counter(), collections.Counter(), set(), {}, {}
    for match in USE.finditer(text):
        full, short = match.groups()
        name = short or full.split(".")[-1]
        if full.startswith("stdlib."):
            std[name] = full
        elif full in modules:
            alias[name] = full
        else:
            user.add(name)
    for match in CALL.finditer(text):
        name, member, called = match.groups()
        if name in std:
            embedded[std[name] + "." + member] += 1
        elif called and name not in user and member in modules.get(alias.get(name, name), ()):
            calls[alias.get(name, name) + "." + member] += 1
    return calls, embedded


def recover_methods(tool, base, mirror, repo, rows, names):
    """Re-extract methods with propagated receivers parenthesized; return sites that stay unresolved."""
    work, unresolved = {}, collections.Counter()
    for name, row in rows.items():
        if row["status"] != "ok":
            continue
        source = (base / repo / name).read_text(encoding="utf-8")
        text, ends = mask(source)
        sites = []
        for match in PROPAGATED.finditer(text):
            if match[1] in names:
                begin = chain_start(text, ends, match.start())
                if begin is None:
                    unresolved[match[1]] += 1
                else:
                    sites.append((begin, match.start() + 1, match[1]))
        if sites:
            work[name] = (source, sites)
    recovered = 0

    def extract(jobs):
        """Extract rewritten files, keep the clean results and return the names that failed."""
        nonlocal recovered
        groups, failed = collections.defaultdict(list), []
        for name, sites in jobs.items():
            (mirror / repo / name).write_text(parenthesize(work[name][0], sites), encoding="utf-8")
            groups[mirrored(name)].append(name)
        for path, files in groups.items():
            for name, row in tool.surface(mirror / repo, files, path).items():
                if row["status"] != "ok":
                    failed.append(name)
                    continue
                calls = lambda table: {a["id"]: a["count"] for a in table if a["kind"] == "module_function"}
                if calls(rows[name]["api"]) != calls(row["api"]):
                    sys.exit("rewriting changed module calls in %s/%s" % (repo, name))
                count = lambda table: sum(a["count"] for a in table if a["kind"] == "method")
                recovered += count(row["api"]) - count(rows[name]["api"])
                rows[name]["api"] = [a for a in rows[name]["api"] if a["kind"] != "method"] + [a for a in row["api"] if a["kind"] == "method"]
        for name in jobs:
            (mirror / repo / name).write_text(work[name][0], encoding="utf-8")
        return failed

    mirrored = lambda name: rows[name].get("module_path", "").replace(str(base), str(mirror))
    # A file with a real null-safe `?.` breaks when rewritten, and so do its importers in the
    # same batch. Failures are therefore retried alone, beside unchanged files.
    for name in extract({name: sites for name, (_, sites) in work.items()}):
        source, sites = work[name]
        line = lambda offset: source.count("\n", 0, offset) + 1
        for slack in (0, 0, 0, 1, 2, 4):
            if not extract({name: sites}):
                break
            (mirror / repo / name).write_text(parenthesize(source, sites), encoding="utf-8")
            bad = tool.error_lines(mirror / repo, name, mirrored(name))
            (mirror / repo / name).write_text(source, encoding="utf-8")
            keep = [s for s in sites if not any(line(s[0]) - slack <= n <= line(s[1]) + slack for n in bad)]
            unresolved.update(s[2] for s in sites if s not in keep)
            sites = keep
            if not sites:
                break
        else:
            unresolved.update(s[2] for s in sites)
    return recovered, unresolved


class Table:
    """Per id: sites and files, per consumer, split into production and support files."""

    def __init__(self):
        self.rows = {}

    def add(self, key, repo, support, count):
        entry = self.rows.setdefault(key, {})
        cell = entry.setdefault(repo, {"call_sites": 0, "files": 0, "production_call_sites": 0, "production_files": 0})
        cell["call_sites"] += count
        cell["files"] += 1
        if not support:
            cell["production_call_sites"] += count
            cell["production_files"] += 1

    def export(self, pinned=None):
        out = []
        for key in set(self.rows) | set(pinned or {}):
            by = self.rows.get(key, {})
            total = lambda field: sum(cell[field] for cell in by.values())
            row = {"id": key, "consumers": len(by), "call_sites": total("call_sites"), "files": total("files"),
                   "production_consumers": sum(1 for c in by.values() if c["production_files"]),
                   "production_call_sites": total("production_call_sites"),
                   "by_consumer": {r: [by[r]["call_sites"], by[r]["files"], by[r]["production_call_sites"]] for r in sorted(by)}}
            if pinned is not None:
                row["older_audit"] = {"consumers": len(pinned.get(key, {})), "call_sites": sum(pinned.get(key, {}).values()),
                                      "by_consumer": dict(sorted(pinned.get(key, {}).items()))}
            out.append(row)
        rank = lambda r: (-r["consumers"], -r["call_sites"], -r.get("older_audit", {}).get("consumers", 0), r["id"])
        return [dict(rank=i, **row) for i, row in enumerate(sorted(out, key=rank), 1)]


def older_audit(tiers, measured):
    """Usage in tier 1/2 repositories this host cannot read, from the 2026-12 Rust audit."""
    pins = {r["name"]: r for r in json.loads((AUDIT / "fleet-manifest.json").read_text())["repositories"]}
    usage, repos = collections.defaultdict(lambda: collections.defaultdict(int)), {}
    with gzip.open(AUDIT / "results-rust/rust-surface-files.jsonl.gz", "rt") as handle:
        for line in handle:
            row = json.loads(line)
            full = pins[row["repo"]]["origin"].removeprefix("github.com/")
            if full in measured or tiers.get(full) not in (1, 2):
                continue
            seen = repos.setdefault(full, {"revision": pins[row["repo"]]["revision"], "tier": tiers[full], "files": 0, "files_checked_clean": 0})
            seen["files"] += 1
            seen["files_checked_clean"] += row["status"] == "ok"
            for item in row["api"]:
                if item["kind"] in ("module_function", "method"):
                    usage[item["id"].removeprefix("module.").removeprefix("method.")][full] += item["count"]
    return usage, dict(sorted(repos.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--checkouts", required=True, type=Path, help="directory that holds the fleet checkouts")
    parser.add_argument("--xsht", required=True, type=Path, help="Rust xsht binary with the `surface` command")
    parser.add_argument("--xsht-revision", required=True, help="XSH commit that binary was built from")
    parser.add_argument("--scratch", required=True, type=Path, help="new empty directory for the rewritten copies")
    parser.add_argument("--out", type=Path, default=ROOT / "corpus/blood/fleet-usage.json")
    args = parser.parse_args()
    base, mirror = args.checkouts.resolve(), args.scratch.resolve() / "mirror"
    mirror.mkdir(parents=True)
    (args.scratch / "home").mkdir()
    tool = Tool(args.xsht.resolve(), args.scratch.resolve())
    api = json.loads(tool.run(args.scratch, ["api", "summary", "--format", "jsonl"]))
    modules = {m["name"]: {f["name"] for f in m["functions"]} for m in api["modules"]}
    method_names = {m["name"] for r in api["method_receivers"] for m in r["methods"]}
    policy = tomllib.loads((base / "stuff/fleet/catalog.toml").read_text())["policy"]
    tiers = {name: entry.get("tier") for name, entry in policy.items()}

    functions, methods, constructs, embedded = Table(), Table(), Table(), Table()
    consumers, unresolved = [], collections.Counter()
    audit = collections.Counter()
    gap_sites, only_frontend, recovered = collections.Counter(), collections.Counter(), 0
    # Copy every repository first: launchers point some files at modules of another one.
    for repo in CONSUMERS:
        for name in git(base / repo, "ls-files", "*.xsh", "*xsht-config.ini").splitlines():
            (mirror / repo / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(base / repo / name, mirror / repo / name)
    for repo, full in CONSUMERS.items():
        path = base / repo
        if git(path, "status", "--porcelain"):
            sys.exit("%s has local changes; counts must name a commit" % repo)
        files = git(path, "ls-files", "*.xsh").splitlines()
        tracked = len(files)
        if repo == "xsh":
            files = [f for f in files if XSH_KEEP.match(f) and not XSH_DROP.match(f)]
        else:
            listing = subprocess.run(["git", "-C", str(path), "grep", "-IlE", r"^#!.*\bxsh\b", "--", ":!*.xsh", ":!*.md"],
                                     capture_output=True, text=True).stdout.splitlines()
            files += [f for f in listing if (path / f).read_text().startswith("#!")]
        rows = tool.surface(path, files) if files else {}
        groups = collections.defaultdict(list)
        for name, row in rows.items():
            if row["status"] != "ok":
                groups[module_roots(base, repo, name)].append(name)
        for roots, names in groups.items():
            for name, row in tool.surface(path, names, roots).items():
                rows[name] = dict(row, module_path=roots)
        for name in files:
            (mirror / repo / name).parent.mkdir(parents=True, exist_ok=True)
        gained, left = recover_methods(tool, base, mirror, repo, rows, method_names)
        recovered += gained
        unresolved.update(left)
        for name in files:
            row, support = rows[name], bool(SUPPORT.search(name))
            frontend = {a["id"].removeprefix("module."): a["count"] for a in row["api"] if a["kind"] == "module_function"}
            scanned, std = lexical(mask((path / name).read_text(encoding="utf-8"))[0], modules)
            if row["status"] == "ok":
                audit["files"] += 1
                audit["frontend_calls"] += sum(frontend.values())
                audit["agreed_calls"] += sum(min(frontend[k], scanned.get(k, 0)) for k in frontend)
                for key in set(frontend) | set(scanned):
                    delta = scanned.get(key, 0) - frontend.get(key, 0)
                    if delta > 0:
                        gap_sites[key] += delta
                    elif delta < 0:
                        only_frontend[key] -= delta
            for key in set(frontend) | set(scanned):
                functions.add(key, repo, support, max(frontend.get(key, 0), scanned.get(key, 0)))
            for item in row["api"]:
                if item["kind"] == "method":
                    methods.add(item["id"].removeprefix("method."), repo, support, item["count"])
                elif item["kind"] == "language":
                    constructs.add(item["id"], repo, support, item["count"])
            counted = {a["id"] for a in row["api"]}
            for item in row["language"]:
                if item["id"] not in counted:
                    constructs.add(item["id"], repo, support, 1)
            for key, count in std.items():
                embedded.add(key, repo, support, count)
        states = collections.Counter(r["status"] for r in rows.values())
        consumers.append({
            "repo": full, "tier": tiers.get(full), "ranked": bool(files), "revision": git(path, "rev-parse", "HEAD"),
            "tracked_xsh_files": tracked, "files_counted": len(files),
            "production_files": sum(1 for f in files if not SUPPORT.search(f)),
            "files_checked_clean": states["ok"],
            "files_not_checked_clean": sorted(n for n, r in rows.items() if r["status"] != "ok"),
        })
        print("%s: %d files, %s" % (repo, len(files), dict(states)), file=sys.stderr)

    pinned, pinned_repos = older_audit(tiers, set(CONSUMERS.values()))
    module_ids = {m + "." + f for m, fs in modules.items() for f in fs}
    called = functions.export({k: v for k, v in pinned.items() if k in module_ids})
    method_rows = methods.export({k: v for k, v in pinned.items() if k not in module_ids})
    by_module = collections.defaultdict(lambda: [set(), 0, 0])
    for row in called:
        cell = by_module[row["id"].split(".")[0]]
        cell[0].update(row["by_consumer"])
        cell[1] += row["call_sites"]
        cell[2] += bool(row["consumers"])
    document = {
        "schema": SCHEMA,
        "generated_on": date.today().isoformat(),
        "generated_by": "corpus/blood/fleet_usage.py",
        "method": {
            "extractor": "xsht surface --format jsonl, run in each checkout",
            "extractor_revision": args.xsht_revision,
            "extractor_sha256": hashlib.sha256(args.xsht.read_bytes()).hexdigest(),
            "catalog": {"modules": api["standard_modules"], "module_functions": api["module_functions"], "methods": api["methods"]},
            "ranking": "consumers, then call sites; older_audit is shown beside each row and only breaks ties",
            "by_consumer_fields": ["call_sites", "files", "production_call_sites"],
            "production": "files outside test, fixture, probe, reference and benchmark paths; the rest count in call_sites only",
            "call_site": "one written call; loops and runs are not weighed",
            "xsh_scope": "core/, dev/ and stdlib/ of the XSH repository as one consumer, without core/tests, dev/tests, dev/fixtures and dev/performance/{fixtures,corpus,oracle_mutants}",
            "module_path": "files that fail with their own config are checked again with the directories their launchers add",
            "function_check": {
                "clean_files": audit["files"], "frontend_calls": audit["frontend_calls"],
                "calls_the_lexical_scan_agrees_on": audit["agreed_calls"],
                "counted_from_the_lexical_scan_only": dict(gap_sites.most_common()),
                "seen_by_the_frontend_only": dict(only_frontend.most_common()),
            },
            "method_check": {
                "calls_recovered_after_propagation": recovered,
                "call_or_field_sites_without_a_receiver": sum(unresolved.values()),
                "names_without_a_receiver": dict(unresolved.most_common()),
                "limit": "in files that do not check cleanly only methods whose receiver is known are counted",
            },
            "constructs": "language.core and language.effect ids count uses; other construct tags count files, one per file",
            "older_audit": "tier 1/2 repositories not readable on this host, at the revisions of apps/bxsh/compat/fleet-audit (2026-12-26). Lower bounds: that run has both extractor gaps, so it shows none of set.from, error.failure, error.fail or json.schema",
        },
        "consumers": consumers,
        "older_audit_consumers": pinned_repos,
        "totals": {
            "module_functions_called": sum(1 for r in called if r["consumers"]),
            "module_functions_called_only_in_older_audit": sum(1 for r in called if not r["consumers"]),
            "module_functions_never_called": len(module_ids - {r["id"] for r in called}),
            "methods_called": sum(1 for r in method_rows if r["consumers"]),
            "module_call_sites": sum(r["call_sites"] for r in called),
            "method_call_sites": sum(r["call_sites"] for r in method_rows),
        },
        "modules": [{"module": m, "consumers": len(c[0]), "call_sites": c[1], "functions_called": c[2], "functions_in_catalog": len(modules[m])}
                    for m, c in sorted(by_module.items(), key=lambda kv: (-len(kv[1][0]), -kv[1][1], kv[0]))],
        "module_functions": called,
        "methods": method_rows,
        "embedded_stdlib": embedded.export(),
        "language": constructs.export(),
        "module_functions_never_called": sorted(module_ids - {r["id"] for r in called}),
    }
    text = json.dumps(document, indent=1, ensure_ascii=False)
    # Keep each count triple on one line; the file is read by people too.
    text = re.sub(r"\[\s+(\d+),\s+(\d+),\s+(\d+)\s+\]", r"[\1, \2, \3]", text) + "\n"
    temporary = args.out.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, args.out)
    print("wrote %s (%d bytes)" % (args.out, len(text.encode())), file=sys.stderr)


if __name__ == "__main__":
    main()
