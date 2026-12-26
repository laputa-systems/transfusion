#!/usr/bin/env python3
"""Run the Rust XSH frontend as the authoritative fleet surface extractor.

The driver verifies the pinned fleet manifest, stages read-only snapshots in
disposable scratch, and extracts one row per non-reference fleet `.xsh` file.
When the configured Rust `xsht` has `surface --format jsonl`, the driver runs
that command per repository and aggregates its rows. Otherwise it falls back
to per-file `xsht check --format json` acceptance and diagnostic codes plus the
`xsht api summary --format jsonl` inventory, recording every surface field as
awaiting the extractor.

Usage:
  rust_surface_inventory.py run --scratch .work/tmp/fleet-audit-rust \\
      --xsht <XSH>/target/release/xsht --out apps/bxsh/compat/fleet-audit/results-rust
"""

import argparse
import concurrent.futures
import gzip
import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import static_inventory

DEFAULT_MANIFEST = HERE / "fleet-manifest.json"
DEFAULT_OUT = HERE / "results-rust"
DEFAULT_BXSH_FILES = HERE / "results" / "static-files.tsv.gz"
DEFAULT_PINNED_SUMMARY = HERE / "results" / "api-summary-pinned.json"
DEFAULT_XSHT = Path(
    os.environ.get(
        "XSH_XSHT",
        str(Path.home() / "repos" / "laputa-systems" / "xsh" / "target" / "release" / "xsht"),
    )
)
SURFACE_ROW_KEYS = ("file", "status")
AWAITING_FALLBACK = [
    "api usage (canonical ids per file)",
    "imports (direct resolved paths)",
    "deps (transitive import closure)",
    "language constructs",
    "effects",
    "type_forms",
]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\t".join(header) + "\n")
        for row in rows:
            handle.write(
                "\t".join("" if value is None else str(value) for value in [row.get(col, "") for col in header])
                + "\n"
            )


def sanitize_text(text, replacements):
    return static_inventory.sanitize(text or "", replacements)


def replacements_for(source, scratch, home):
    return [
        (str(source), "<REPO>"),
        (str(scratch), "<SCRATCH>"),
        (str(home), "<HOME>"),
    ]


def resolve_manifest_path(raw, home):
    if raw.startswith("$HOME/"):
        return home / raw[len("$HOME/"):]
    if raw.startswith("~/"):
        return home / raw[2:]
    path = Path(raw)
    return path if path.is_absolute() else home / path


def extractor_env(scratch):
    return {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(scratch / "home"),
        "TMPDIR": str(scratch / "tmp"),
        "LC_ALL": "C.UTF-8",
        "NO_COLOR": "1",
    }


def git_ok(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def git_head(repo):
    proc = git_ok(repo, "rev-parse", "HEAD")
    if proc.returncode != 0:
        return ""
    return proc.stdout.decode("utf-8", "replace").strip()


def git_pin_present(repo, revision):
    return git_ok(repo, "cat-file", "-e", revision + "^{commit}").returncode == 0


def stage_manifest(manifest, scratch, skip_roles):
    sources = scratch / "sources"
    sources.mkdir(parents=True, exist_ok=True)
    (scratch / "home").mkdir(parents=True, exist_ok=True)
    (scratch / "tmp").mkdir(parents=True, exist_ok=True)
    home = Path.home()
    rows = []
    for repo in manifest["repositories"]:
        name = repo["name"]
        role = repo["role"]
        expected_revision = repo["revision"]
        expected_tree = repo.get("tree", "")
        expected_files = int(repo["xsh_files"])
        row = {
            "name": name,
            "role": role,
            "origin": repo.get("origin", ""),
            "path_placeholder": repo.get("path", ""),
            "status": "",
            "expected_revision": expected_revision,
            "observed_revision": "",
            "expected_tree": expected_tree,
            "observed_tree": "",
            "current_head": "",
            "xsh_files_expected": expected_files,
            "xsh_files_staged": 0,
            "pin_match": False,
            "snapshot_sha256": "",
            "stage_kind": "",
            "note": repo.get("note", ""),
        }
        if role in skip_roles:
            row["status"] = "skipped_role"
            row["stage_kind"] = "skipped"
            repo_path = resolve_manifest_path(repo.get("path", ""), home)
            if repo_path.exists() and (repo_path / ".git").exists():
                row["current_head"] = git_head(repo_path)
                row["observed_revision"] = expected_revision if git_pin_present(repo_path, expected_revision) else ""
            rows.append(row)
            print("skipped %-16s role=%s" % (name, role), flush=True)
            continue
        repo_path = resolve_manifest_path(repo.get("path", ""), home)
        if not repo_path.exists():
            row["status"] = "missing_repo"
            print("missing %-16s %s" % (name, repo.get("path", "")), flush=True)
            rows.append(row)
            continue
        destination = sources / name
        try:
            if expected_revision.startswith("worktree:"):
                observed_revision, tracked_files, staged_files, full_digest = static_inventory.stage_worktree(repo_path, destination)
                files = staged_files
                row["stage_kind"] = "worktree-snapshot"
                row["observed_revision"] = observed_revision
                row["observed_tree"] = observed_revision
                row["xsh_files_staged"] = len(files)
                row["snapshot_sha256"] = full_digest
                row["pin_match"] = (
                    observed_revision == expected_revision
                    and staged_files == tracked_files
                    and len(files) == expected_files
                    and (not expected_tree or expected_tree == observed_revision)
                )
                row["status"] = "staged" if row["pin_match"] else "pin_mismatch"
            else:
                if not (repo_path / ".git").exists():
                    row["status"] = "not_git"
                    rows.append(row)
                    print("notgit  %-16s" % name, flush=True)
                    continue
                row["current_head"] = git_head(repo_path)
                if not git_pin_present(repo_path, expected_revision):
                    row["status"] = "missing_pin"
                    rows.append(row)
                    print("nopin   %-16s %s" % (name, expected_revision[:12]), flush=True)
                    continue
                tree, tracked, staged, digest = static_inventory.stage_git(repo_path, expected_revision, destination)
                row["observed_revision"] = expected_revision
                row["observed_tree"] = tree
                row["xsh_files_staged"] = len(staged)
                row["snapshot_sha256"] = digest
                row["pin_match"] = (
                    tree == expected_tree
                    and staged == tracked
                    and len(staged) == expected_files
                )
                row["status"] = "staged" if row["pin_match"] else "pin_mismatch"
        except Exception as error:
            row["status"] = "stage_error"
            row["note"] = sanitize_text(str(error), [(str(repo_path), "<REPO>"), (str(scratch), "<SCRATCH>")])[:200]
            print("error   %-16s %s" % (name, row["note"]), flush=True)
        else:
            print(
                "staged  %-16s %-12s %s (%d xsh)%s"
                % (
                    name,
                    row["status"],
                    row["observed_revision"][:12],
                    row["xsh_files_staged"],
                    "" if row["pin_match"] else " PIN-MISMATCH",
                ),
                flush=True,
            )
        rows.append(row)
    rows.sort(key=lambda item: item["name"])
    (scratch / "rust-staged.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return rows


def binary_metadata(xsht, env):
    digest = static_inventory.sha256_file(xsht) if xsht.exists() else ""
    version = ""
    if xsht.exists():
        proc = subprocess.run(
            [str(xsht), "-V"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            check=False,
        )
        version = (proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")).strip()
    return {
        "path_placeholder": "<XSH>/target/release/xsht",
        "sha256": digest,
        "version": version[:200],
    }


def first_staged_file(staged, scratch):
    for row in staged:
        if row["status"] not in ("staged", "pin_mismatch") or row["xsh_files_staged"] <= 0:
            continue
        source = scratch / "sources" / row["name"]
        files = sorted(str(path.relative_to(source)) for path in source.rglob("*.xsh") if path.is_file())
        if files:
            return row, source, files[0]
    return None, None, None


def probe_surface(xsht, staged, scratch, env):
    row, source, rel = first_staged_file(staged, scratch)
    if row is None:
        return {"available": False, "reason": "no staged files to probe"}
    try:
        proc = subprocess.run(
            [str(xsht), "surface", "--format", "jsonl", rel],
            cwd=str(source),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "surface probe timed out", "exit_code": None}
    valid = False
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and all(key in parsed for key in SURFACE_ROW_KEYS):
            valid = True
            break
    stderr = proc.stderr.decode("utf-8", "replace").strip()
    replacements = replacements_for(source, scratch, Path.home())
    return {
        "available": proc.returncode == 0 and valid,
        "exit_code": proc.returncode,
        "row_valid": valid,
        "reason": sanitize_text(stderr.splitlines()[0] if stderr else "", replacements)[:200],
    }


def probe_check(xsht, staged, scratch, env):
    row, source, rel = first_staged_file(staged, scratch)
    if row is None:
        return {"available": False, "reason": "no staged files to probe"}
    try:
        proc = subprocess.run(
            [str(xsht), "check", "--format", "json", rel],
            cwd=str(source),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": "check probe timed out", "exit_code": None}
    parsed_lines = 0
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        try:
            json.loads(line)
            parsed_lines += 1
        except json.JSONDecodeError:
            parsed_lines += 0
    stderr = proc.stderr.decode("utf-8", "replace").strip()
    replacements = replacements_for(source, scratch, Path.home())
    available = proc.returncode in (0, 2) and (proc.returncode == 0 or parsed_lines > 0)
    return {
        "available": available,
        "exit_code": proc.returncode,
        "rows": parsed_lines,
        "reason": sanitize_text(stderr.splitlines()[0] if stderr else "", replacements)[:200],
    }


def normalize_receiver(raw):
    if raw.endswith(" methods"):
        return raw[: -len(" methods")]
    if raw.endswith(" constructor"):
        return raw[: -len(" constructor")]
    return raw


def build_api_items(summary):
    items = {}
    for module in summary.get("modules", []):
        module_name = module["name"]
        items["module." + module_name] = {
            "kind": "module",
            "group": "",
            "raw": module_name,
            "overloads": "",
        }
        for fn in module.get("functions", []):
            items["module." + module_name + "." + fn["name"]] = {
                "kind": "module-function",
                "group": module_name,
                "raw": module_name + "." + fn["name"],
                "overloads": fn.get("overloads", ""),
            }
    for receiver in summary.get("method_receivers", []):
        base = normalize_receiver(receiver["name"])
        for method in receiver.get("methods", []):
            member = method["name"]
            items["method." + base + "." + member] = {
                "kind": "method",
                "group": base,
                "raw": base + "." + member,
                "overloads": method.get("overloads", ""),
            }
    for record in summary.get("records", []):
        items["record." + record] = {
            "kind": "record",
            "group": "",
            "raw": record,
            "overloads": "",
        }
    for group in summary.get("language_groups", []):
        group_name = group.get("name", "")
        for name in group.get("items", []):
            items["language." + group_name + "." + name] = {
                "kind": "language-item",
                "group": group_name,
                "raw": name,
                "overloads": "",
            }
    return items


def fetch_api_summary(xsht, scratch, env):
    proc = subprocess.run(
        [str(xsht), "api", "summary", "--format", "jsonl"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        timeout=120,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit("xsht api summary failed with exit %d" % proc.returncode)
    for line in proc.stdout.decode("utf-8", "replace").splitlines():
        if line.strip():
            return json.loads(line)
    raise SystemExit("xsht api summary emitted no JSON row")


def query_api_inventory(xsht, items, scratch, env, out_dir, batch=120, timeout=120):
    queries = []
    skipped = {}
    for api_id in sorted(items):
        meta = items[api_id]
        kind = meta["kind"]
        if kind == "module":
            skipped[api_id] = {"status": "not-queried"}
            continue
        if kind == "module-function":
            selector = "api:" + meta["raw"]
        elif kind == "method":
            if " " in meta["raw"] or "->" in meta["raw"]:
                skipped[api_id] = {"status": "unqueryable-selector"}
                continue
            selector = "method:" + meta["raw"]
        elif kind == "record":
            selector = "record:" + meta["raw"]
        elif kind == "language-item":
            selector = "language:" + meta["group"] + "." + meta["raw"]
        else:
            skipped[api_id] = {"status": "unqueryable-selector"}
            continue
        if " " in selector or "->" in selector:
            skipped[api_id] = {"status": "unqueryable-selector"}
            continue
        queries.append((api_id, selector))
    lookup = {}
    query_file = scratch / "tmp" / "rust-api-queries.txt"

    def run_batch(selectors):
        query_file.write_text("\n".join(selectors) + "\n", encoding="utf-8")
        try:
            proc = subprocess.run(
                [str(xsht), "api", "--format", "jsonl", "--query-file", str(query_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return [], None
        rows = []
        for line in proc.stdout.decode("utf-8", "replace").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows, proc.returncode

    for start in range(0, len(queries), batch):
        chunk = queries[start:start + batch]
        rows, returncode = run_batch([selector for _, selector in chunk])
        if returncode != 0:
            for api_id, selector in chunk:
                one_rows, one_code = run_batch([selector])
                if one_code != 0 or not one_rows:
                    lookup[api_id] = {
                        "api_id": api_id,
                        "query": selector,
                        "status": "query-error",
                        "kind": items[api_id]["kind"],
                        "effects": [],
                        "tags": [],
                        "summary": "",
                    }
                    continue
                row = one_rows[0]
                matches = row.get("matches") or []
                match = matches[0] if matches else {}
                lookup[api_id] = {
                    "api_id": api_id,
                    "query": selector,
                    "status": row.get("status", "missing"),
                    "kind": match.get("kind", items[api_id]["kind"]),
                    "effects": match.get("effects", []) or [],
                    "tags": match.get("tags", []) or [],
                    "summary": (match.get("summary") or "")[:240],
                }
            continue
        by_query = {}
        for row in rows:
            if isinstance(row, dict) and row.get("query"):
                by_query[row["query"]] = row
        for api_id, selector in chunk:
            row = by_query.get(selector, {})
            matches = row.get("matches") or []
            match = matches[0] if matches else {}
            lookup[api_id] = {
                "api_id": api_id,
                "query": selector,
                "status": row.get("status", "missing"),
                "kind": match.get("kind", items[api_id]["kind"]),
                "effects": match.get("effects", []) or [],
                "tags": match.get("tags", []) or [],
                "summary": (match.get("summary") or "")[:240],
            }
    for api_id, row in skipped.items():
        lookup[api_id] = {
            "api_id": api_id,
            "query": "",
            "status": row["status"],
            "kind": items[api_id]["kind"],
            "effects": [],
            "tags": [],
            "summary": "",
        }
    query_file.unlink(missing_ok=True)
    replacements = [(str(scratch), "<SCRATCH>"), (str(Path.home()), "<HOME>")]
    with gzip.open(out_dir / "rust-api-inventory.jsonl.gz", "wt", encoding="utf-8") as handle:
        for api_id in sorted(lookup):
            row = dict(lookup[api_id])
            row["summary"] = sanitize_text(row.get("summary", ""), replacements)
            handle.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
    status_counts = Counter(row["status"] for row in lookup.values())
    return lookup, dict(status_counts)


def api_inventory_metadata(summary, items, xsht_meta, query_status, pinned_summary_path):
    by_kind = Counter(meta["kind"] for meta in items.values())
    meta = {
        "schema": "bxsh-fleet-surface/rust-api-inventory/v1",
        "xsht_binary_sha256": xsht_meta["sha256"],
        "xsht_version": xsht_meta["version"],
        "rust_summary": {
            key: summary.get(key)
            for key in (
                "standard_modules",
                "module_functions",
                "module_overloads",
                "method_receiver_count",
                "methods",
                "method_overloads",
                "standard_records",
                "language_reference_items",
                "total_queryable_items",
                "documented_items",
                "schema_version",
            )
        },
        "derived_items": len(items),
        "derived_by_kind": dict(sorted(by_kind.items())),
        "query_status": query_status,
    }
    pinned_summary = None
    if pinned_summary_path.exists():
        pinned_summary = read_json(pinned_summary_path)
        pinned_items = build_api_items(pinned_summary)
        rust_ids = set(items)
        pinned_ids = set(pinned_items)
        added = sorted(rust_ids - pinned_ids)
        removed = sorted(pinned_ids - rust_ids)
        added_by_kind = Counter(items[item]["kind"] for item in added)
        removed_by_kind = Counter(pinned_items[item]["kind"] for item in removed)
        meta["pinned_reference"] = {
            "revision": "6aa5a740ab1fb218bad6ec161c96edbfda9d99c8",
            "summary": {
                key: pinned_summary.get(key)
                for key in (
                    "standard_modules",
                    "module_functions",
                    "module_overloads",
                    "method_receiver_count",
                    "methods",
                    "method_overloads",
                    "standard_records",
                    "language_reference_items",
                    "total_queryable_items",
                    "documented_items",
                )
            },
            "derived_items": len(pinned_items),
            "added_count": len(added),
            "removed_count": len(removed),
            "added_by_kind": dict(sorted(added_by_kind.items())),
            "removed_by_kind": dict(sorted(removed_by_kind.items())),
            "added": added,
            "removed": removed,
        }
    return meta


def parse_check_diagnostics(stdout_bytes):
    codes = []
    messages = []
    for line in stdout_bytes.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        try:
            diag = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(diag, dict):
            continue
        code = diag.get("code", "")
        if code:
            codes.append(str(code))
        message = diag.get("message") or ""
        if message and len(messages) < 1:
            messages.append(str(message))
    return codes, messages


def check_one(xsht, source, rel, env, timeout, replacements):
    started = time.time()
    try:
        proc = subprocess.run(
            [str(xsht), "check", "--format", "json", rel],
            cwd=str(source),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "path": rel,
            "status": "tool_error",
            "exit_code": "",
            "diag_count": 0,
            "first_code": "timeout",
            "codes": ["timeout"],
            "message": "xsht check timed out after %s seconds" % timeout,
            "seconds": round(time.time() - started, 3),
        }
    codes, messages = parse_check_diagnostics(proc.stdout)
    stderr = proc.stderr.decode("utf-8", "replace").strip()
    message = sanitize_text(messages[0] if messages else "", replacements)
    if proc.returncode == 0 and not codes:
        status = "ok"
    elif proc.returncode in (0, 2):
        if any(code.startswith(("parse.", "lex.", "load.")) for code in codes):
            status = "parse_error"
        elif codes:
            status = "check_error"
        else:
            codes = ["stderr.unclassified"]
            status = "check_error"
            message = sanitize_text(stderr.splitlines()[0] if stderr else "", replacements)[:200]
    else:
        status = "tool_error"
        if not codes:
            codes = ["tool.exit"]
        message = sanitize_text(stderr.splitlines()[0] if stderr else "", replacements)[:200]
    if not message and stderr and status != "ok":
        message = sanitize_text(stderr.splitlines()[0], replacements)[:200]
    return {
        "path": rel,
        "status": status,
        "exit_code": proc.returncode,
        "diag_count": len(codes),
        "first_code": codes[0] if codes else "",
        "codes": codes,
        "message": message,
        "seconds": round(time.time() - started, 3),
    }


def extract_fallback(xsht, staged, scratch, env, args, out_dir):
    records = []
    repo_rows = []
    for entry in staged:
        name = entry["name"]
        if entry["status"] not in ("staged", "pin_mismatch") or entry["xsh_files_staged"] <= 0:
            continue
        source = scratch / "sources" / name
        files = sorted(str(path.relative_to(source)) for path in source.rglob("*.xsh") if path.is_file())
        replacements = replacements_for(source, scratch, Path.home())
        started = time.time()
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [
                pool.submit(check_one, xsht, source, rel, env, args.timeout, replacements)
                for rel in files
            ]
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())
        results.sort(key=lambda item: item["path"])
        counts = Counter()
        for result in results:
            counts[result["status"]] += 1
            records.append(
                {
                    "repo": name,
                    "role": entry["role"],
                    "pin_match": "yes" if entry["pin_match"] else "no",
                    "path": result["path"],
                    "status": result["status"],
                    "exit_code": result["exit_code"],
                    "diag_count": result["diag_count"],
                    "first_code": result["first_code"],
                    "codes": result["codes"],
                    "message": result["message"],
                }
            )
        repo_rows.append(
            {
                "name": name,
                "role": entry["role"],
                "stage_status": entry["status"],
                "pin_match": "yes" if entry["pin_match"] else "no",
                "xsh_files_expected": entry["xsh_files_expected"],
                "xsh_files_extracted": len(results),
                "ok": counts.get("ok", 0),
                "parse_error": counts.get("parse_error", 0),
                "check_error": counts.get("check_error", 0),
                "tool_error": counts.get("tool_error", 0),
                "expected_revision": entry["expected_revision"],
                "observed_revision": entry["observed_revision"],
                "snapshot_sha256": entry["snapshot_sha256"],
            }
        )
        print(
            "checked %-16s files=%d ok=%d parse=%d check=%d tool=%d %.1fs"
            % (
                name,
                len(results),
                counts.get("ok", 0),
                counts.get("parse_error", 0),
                counts.get("check_error", 0),
                counts.get("tool_error", 0),
                time.time() - started,
            ),
            flush=True,
        )
    return records, repo_rows


def strip_relative(path_text, source, replacements):
    text = str(path_text)
    if text.startswith("./"):
        text = text[2:]
    path = Path(text)
    if path.is_absolute():
        try:
            text = str(path.resolve().relative_to(source.resolve()))
        except ValueError:
            text = text.replace(str(source), "<REPO>")
    return sanitize_text(text, replacements)


def normalize_surface_tags(value):
    tags = []
    counts = {}
    if isinstance(value, dict):
        for key, item in value.items():
            name = str(key)
            tags.append(name)
            if isinstance(item, (int, float)):
                counts[name] = int(item)
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                tags.append(item)
            elif isinstance(item, dict):
                name = item.get("id") or item.get("name") or item.get("tag") or item.get("kind") or item.get("form")
                if name:
                    tags.append(str(name))
                    count = item.get("count")
                    if isinstance(count, (int, float)):
                        counts[str(name)] = int(count)
    elif isinstance(value, str) and value:
        tags.append(value)
    return sorted(set(tags)), counts


def normalize_surface_api(value):
    entries = []
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, dict):
                entry = {"id": str(item.get("id") or key), "kind": str(item.get("kind", ""))}
                if isinstance(item.get("count"), (int, float)):
                    entry["count"] = int(item["count"])
                entries.append(entry)
            else:
                count = int(item) if isinstance(item, (int, float)) else 1
                entries.append({"id": str(key), "kind": "", "count": count})
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                entries.append({"id": item, "kind": "", "count": 1})
            elif isinstance(item, dict):
                api_id = item.get("id") or item.get("api_id") or item.get("api")
                if api_id:
                    entry = {"id": str(api_id), "kind": str(item.get("kind", ""))}
                    if isinstance(item.get("count"), (int, float)):
                        entry["count"] = int(item["count"])
                    entries.append(entry)
    return entries


def normalize_surface_language(value):
    constructs = []
    counts = {}
    other = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                constructs.append(item)
                counts[item] = 1
            elif isinstance(item, dict):
                name = item.get("id") or item.get("name") or item.get("tag")
                if not name:
                    continue
                name = str(name)
                kind = str(item.get("kind", "construct"))
                if kind == "construct":
                    constructs.append(name)
                    counts[name] = int(item.get("count", 1))
                elif kind == "effect":
                    continue
                else:
                    other.append(name)
    elif isinstance(value, str) and value:
        constructs.append(value)
        counts[value] = 1
    return sorted(set(constructs)), counts, sorted(set(other))


def normalize_surface_diagnostics(value):
    codes = []
    if isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                codes.append(item)
            elif isinstance(item, dict):
                code = item.get("code") or item.get("id")
                if code:
                    codes.append(str(code))
    elif isinstance(value, str) and value:
        codes.append(value)
    return codes


def run_surface_repo(xsht, source, rel_files, env, timeout):
    proc = subprocess.run(
        [str(xsht), "surface", "--format", "jsonl", *rel_files],
        cwd=str(source),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )
    return proc


def extract_surface(xsht, staged, scratch, env, args, out_dir):
    records = []
    repo_rows = []
    aggregate = new_surface_aggregate()
    for entry in staged:
        name = entry["name"]
        if entry["status"] not in ("staged", "pin_mismatch") or entry["xsh_files_staged"] <= 0:
            continue
        source = scratch / "sources" / name
        rel_files = sorted(str(path.relative_to(source)) for path in source.rglob("*.xsh") if path.is_file())
        replacements = replacements_for(source, scratch, Path.home())
        started = time.time()
        workers = max(1, args.surface_workers)
        chunk_size = max(1, args.surface_chunk)
        rows = []
        tool_errors = {}

        def collect_rows(proc, chunk):
            if proc.returncode != 0:
                stderr = sanitize_text(
                    proc.stderr.decode("utf-8", "replace").strip().splitlines()[0] if proc.stderr else "",
                    replacements,
                )[:200]
                raise SystemExit("xsht surface failed for %s with exit %d: %s" % (name, proc.returncode, stderr))
            collected = []
            for line in proc.stdout.decode("utf-8", "replace").splitlines():
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    collected.append(row)
            rows.extend(collected)

        if workers > 1 and len(rel_files) > chunk_size:
            chunks = [rel_files[index:index + chunk_size] for index in range(0, len(rel_files), chunk_size)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                futures = {
                    pool.submit(run_surface_repo, xsht, source, chunk, env, args.repo_timeout): chunk
                    for chunk in chunks
                }
                for future in concurrent.futures.as_completed(futures):
                    chunk = futures[future]
                    try:
                        collect_rows(future.result(), chunk)
                    except subprocess.TimeoutExpired:
                        for rel in chunk:
                            tool_errors[rel] = "xsht surface timed out"
        else:
            try:
                collect_rows(run_surface_repo(xsht, source, rel_files, env, args.repo_timeout), rel_files)
            except subprocess.TimeoutExpired:
                print("surface timeout %-16s files=%d" % (name, len(rel_files)), flush=True)
                for rel in rel_files:
                    tool_errors[rel] = "xsht surface timed out"
        by_file = {}
        for row in rows:
            file_value = row.get("file", "")
            normalized = strip_relative(file_value, source, replacements)
            if normalized.startswith("<REPO>/"):
                normalized = normalized[len("<REPO>/"):]
            by_file[normalized] = row
        counts = Counter()
        for rel in rel_files:
            row = by_file.get(rel)
            if row is None:
                message = tool_errors.get(rel, "xsht surface emitted no row for file")
                first_code = "surface.timeout" if rel in tool_errors else "surface.missing-row"
                record = {
                    "repo": name,
                    "role": entry["role"],
                    "pin_match": "yes" if entry["pin_match"] else "no",
                    "path": rel,
                    "status": "tool_error",
                    "exit_code": "",
                    "diag_count": 1,
                    "first_code": first_code,
                    "codes": [first_code],
                    "message": message,
                    "surface": None,
                }
                counts["tool_error"] += 1
                records.append(record)
                continue
            status = str(row.get("status", ""))
            if status not in ("ok", "parse_error", "check_error"):
                raise SystemExit("%s/%s: unexpected surface status %r" % (name, rel, status))
            codes = normalize_surface_diagnostics(row.get("diagnostics"))
            raw_api = normalize_surface_api(row.get("api"))
            api_ids = sorted({item["id"] for item in raw_api})
            api_counts = {}
            for item in raw_api:
                api_id = item["id"]
                api_counts[api_id] = api_counts.get(api_id, 0) + int(item.get("count", 1))
            constructs, construct_counts, language_other = normalize_surface_language(row.get("language"))
            effects, effect_counts = normalize_surface_tags(row.get("effects"))
            type_forms, type_form_counts = normalize_surface_tags(row.get("type_forms"))
            imports = [
                strip_relative(item, source, replacements)
                for item in (row.get("imports") or [])
                if isinstance(item, str)
            ]
            deps = [
                strip_relative(item, source, replacements)
                for item in (row.get("deps") or [])
                if isinstance(item, str)
            ]
            await_keys = [key for key in ("api", "imports", "deps", "language", "effects", "type_forms") if key not in row]
            surface_record = {
                "file": rel,
                "status": status,
                "diagnostics": codes,
                "imports": imports,
                "deps": deps,
                "api": raw_api,
                "constructs": constructs,
                "construct_counts": construct_counts,
                "language_other": language_other,
                "effects": effects,
                "type_forms": type_forms,
                "awaiting": await_keys,
            }
            record = {
                "repo": name,
                "role": entry["role"],
                "pin_match": "yes" if entry["pin_match"] else "no",
                "path": rel,
                "status": status,
                "exit_code": 0,
                "diag_count": len(codes),
                "first_code": codes[0] if codes else "",
                "codes": codes,
                "message": "",
                "surface": surface_record,
            }
            counts[status] += 1
            records.append(record)
            accumulate_surface(aggregate, name, entry["role"], rel, surface_record, api_ids, api_counts)
        repo_rows.append(
            {
                "name": name,
                "role": entry["role"],
                "stage_status": entry["status"],
                "pin_match": "yes" if entry["pin_match"] else "no",
                "xsh_files_expected": entry["xsh_files_expected"],
                "xsh_files_extracted": len(rel_files),
                "ok": counts.get("ok", 0),
                "parse_error": counts.get("parse_error", 0),
                "check_error": counts.get("check_error", 0),
                "tool_error": counts.get("tool_error", 0),
                "expected_revision": entry["expected_revision"],
                "observed_revision": entry["observed_revision"],
                "snapshot_sha256": entry["snapshot_sha256"],
            }
        )
        print(
            "surface %-16s files=%d ok=%d parse=%d check=%d tool=%d %.1fs"
            % (
                name,
                len(rel_files),
                counts.get("ok", 0),
                counts.get("parse_error", 0),
                counts.get("check_error", 0),
                counts.get("tool_error", 0),
                time.time() - started,
            ),
            flush=True,
        )
    return records, repo_rows, aggregate


def new_surface_aggregate():
    return {
        "api_files": defaultdict(set),
        "api_roles": defaultdict(lambda: defaultdict(set)),
        "api_kinds": {},
        "module_files": defaultdict(set),
        "module_roles": defaultdict(lambda: defaultdict(set)),
        "construct_files": defaultdict(set),
        "construct_occurrences": Counter(),
        "construct_repos": defaultdict(set),
        "effect_files": defaultdict(set),
        "effect_repos": defaultdict(set),
        "type_form_files": defaultdict(set),
        "type_form_repos": defaultdict(set),
        "imports": defaultdict(list),
        "deps": defaultdict(list),
        "dep_files_referenced": defaultdict(set),
        "files_with_imports": 0,
        "files_with_deps": 0,
        "dependency_refs": 0,
    }


def accumulate_surface(aggregate, repo, role, rel, surface_record, api_ids, api_counts):
    role_key = "automation" if role == "automation" else ("software" if role == "software" else "other")
    key = (repo, rel)
    for api_id in api_ids:
        aggregate["api_files"][api_id].add(key)
        aggregate["api_roles"][api_id][role_key].add(key)
    for entry in surface_record.get("api", []):
        if entry.get("kind"):
            aggregate["api_kinds"].setdefault(entry["id"], entry["kind"])
    for api_id, count in api_counts.items():
        aggregate["api_files"].setdefault(api_id, set()).add(key)
        aggregate["api_roles"].setdefault(api_id, defaultdict(set))[role_key].add(key)
    for api_id in api_ids:
        parts = api_id.split(".")
        if api_id.startswith("module.") and len(parts) >= 2:
            module = parts[1]
            aggregate["module_files"][module].add(key)
            aggregate["module_roles"][module][role_key].add(key)
    for tag in surface_record.get("constructs", []):
        aggregate["construct_files"][tag].add(key)
        aggregate["construct_occurrences"][tag] += int(surface_record.get("construct_counts", {}).get(tag, 1))
        aggregate["construct_repos"][tag].add(repo)
    for effect in surface_record.get("effects", []):
        aggregate["effect_files"][effect].add(key)
        aggregate["effect_repos"][effect].add(repo)
    for form in surface_record.get("type_forms", []):
        aggregate["type_form_files"][form].add(key)
        aggregate["type_form_repos"][form].add(repo)
    imports = surface_record.get("imports", [])
    deps = surface_record.get("deps", [])
    if imports:
        aggregate["files_with_imports"] += 1
        aggregate["imports"][key] = imports
    if deps:
        aggregate["files_with_deps"] += 1
        aggregate["dependency_refs"] += len(deps)
        aggregate["deps"][key] = deps
        for dep in deps:
            aggregate["dep_files_referenced"][(repo, dep)].add(key)


SURFACE_KIND_MAP = {
    "module_function": "module-function",
    "language": "language-item",
}


def write_aggregates(aggregate, out_dir):
    api_rows = []
    for api_id in sorted(aggregate["api_files"]):
        roles = aggregate["api_roles"][api_id]
        repos = sorted({repo for group in roles.values() for repo, _ in group})
        raw_kind = aggregate["api_kinds"].get(api_id, "")
        api_rows.append(
            {
                "api_id": api_id,
                "kind": SURFACE_KIND_MAP.get(raw_kind, raw_kind),
                "files": len(aggregate["api_files"][api_id]),
                "automation_files": len(roles.get("automation", set())),
                "software_files": len(roles.get("software", set())),
                "other_files": len(roles.get("other", set())),
                "repos": ",".join(repos),
            }
        )
    write_tsv(
        out_dir / "rust-api-usage.tsv",
        ["api_id", "kind", "files", "automation_files", "software_files", "other_files", "repos"],
        api_rows,
    )
    module_rows = []
    for module in sorted(aggregate["module_files"]):
        roles = aggregate["module_roles"][module]
        repos = sorted({repo for group in roles.values() for repo, _ in group})
        module_rows.append(
            {
                "module": module,
                "automation_files": len(roles.get("automation", set())),
                "software_files": len(roles.get("software", set())),
                "other_files": len(roles.get("other", set())),
                "repos": ",".join(repos),
            }
        )
    write_tsv(
        out_dir / "rust-module-usage.tsv",
        ["module", "automation_files", "software_files", "other_files", "repos"],
        module_rows,
    )
    write_tsv(
        out_dir / "rust-constructs.tsv",
        ["construct", "files", "occurrences", "repos"],
        [
            {
                "construct": tag,
                "files": len(aggregate["construct_files"][tag]),
                "occurrences": aggregate["construct_occurrences"][tag],
                "repos": ",".join(sorted(aggregate["construct_repos"][tag])),
            }
            for tag in sorted(aggregate["construct_files"])
        ],
    )
    write_tsv(
        out_dir / "rust-effects.tsv",
        ["effect", "files", "repos"],
        [
            {
                "effect": effect,
                "files": len(aggregate["effect_files"][effect]),
                "repos": ",".join(sorted(aggregate["effect_repos"][effect])),
            }
            for effect in sorted(aggregate["effect_files"])
        ],
    )
    write_tsv(
        out_dir / "rust-type-forms.tsv",
        ["type_form", "files", "repos"],
        [
            {
                "type_form": form,
                "files": len(aggregate["type_form_files"][form]),
                "repos": ",".join(sorted(aggregate["type_form_repos"][form])),
            }
            for form in sorted(aggregate["type_form_files"])
        ],
    )
    import_rows = [
        {"repo": repo, "path": path, "imports": ",".join(imports)}
        for (repo, path), imports in sorted(aggregate["imports"].items())
    ]
    write_tsv(out_dir / "rust-imports.tsv", ["repo", "path", "imports"], import_rows)
    with gzip.open(out_dir / "rust-dependencies.tsv.gz", "wt", encoding="utf-8") as handle:
        handle.write("repo\tpath\tdep_count\tdeps\n")
        for (repo, path), deps in sorted(aggregate["deps"].items()):
            handle.write("%s\t%s\t%d\t%s\n" % (repo, path, len(deps), ",".join(deps)))
    dependency_files = []
    for (repo, path), users in sorted(aggregate["dep_files_referenced"].items(), key=lambda item: (-len(item[1]), item[0])):
        dependency_files.append(
            {
                "repo": repo,
                "path": path,
                "files": len(users),
            }
        )
    write_tsv(out_dir / "rust-dependency-files.tsv", ["repo", "path", "files"], dependency_files)
    write_json(
        out_dir / "rust-dependency-summary.json",
        {
            "schema": "bxsh-fleet-surface/rust-dependency-summary/v1",
            "files_with_imports": aggregate["files_with_imports"],
            "files_with_deps": aggregate["files_with_deps"],
            "dependency_references": aggregate["dependency_refs"],
            "unique_dependency_files": len(aggregate["dep_files_referenced"]),
            "top_dependencies": dependency_files[:25],
        },
    )
    return {
        "api_ids_referenced": len(aggregate["api_files"]),
        "modules_referenced": len(aggregate["module_files"]),
        "constructs": len(aggregate["construct_files"]),
        "effects": len(aggregate["effect_files"]),
        "type_forms": len(aggregate["type_form_files"]),
        "files_with_imports": aggregate["files_with_imports"],
        "files_with_deps": aggregate["files_with_deps"],
        "dependency_references": aggregate["dependency_refs"],
        "unique_dependency_files": len(aggregate["dep_files_referenced"]),
    }


def load_bxsh_files(path):
    rows = {}
    if not path.exists():
        return rows
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        for line in handle:
            if not line.strip():
                continue
            values = line.rstrip("\n").split("\t")
            row = dict(zip(header, values + [""] * (len(header) - len(values))))
            rows[(row["repo"], row["path"])] = row
    return rows


def bxsh_stage(row):
    if row["status"] == "checked" and row.get("lower") == "ok":
        return "accepted"
    if row["status"] == "checked":
        return "lower_refused"
    if row["status"] == "check_refused":
        return "check_refused"
    if row["status"] == "load_parse_refused":
        return "parse_refused"
    return row["status"]


def compute_crosscheck(records, bxsh_files):
    rust_by_key = {(row["repo"], row["path"]): row for row in records}
    matched = []
    unmatched_bxsh = []
    for key, bxsh_row in bxsh_files.items():
        rust_row = rust_by_key.get(key)
        if rust_row is None:
            unmatched_bxsh.append(key)
            continue
        matched.append((key, bxsh_row, rust_row))
    unmatched_rust = [key for key in rust_by_key if key not in bxsh_files]
    subsets = {}
    for subset in ("all_matched", "pinned_match", "drifted_snapshot"):
        subset_rows = [
            item
            for item in matched
            if subset == "all_matched"
            or (subset == "pinned_match" and item[2]["pin_match"] == "yes")
            or (subset == "drifted_snapshot" and item[2]["pin_match"] == "no")
        ]
        if not subset_rows:
            continue
        matrix = defaultdict(Counter)
        stages = defaultdict(Counter)
        for _, bxsh_row, rust_row in subset_rows:
            stage = bxsh_stage(bxsh_row)
            matrix[stage][rust_row["status"]] += 1
            stages[stage][rust_row["status"]] += 1
        stage_summary = {}
        for stage in sorted(stages):
            counts = stages[stage]
            total = sum(counts.values())
            stage_summary[stage] = {
                "total": total,
                "rust_ok": counts.get("ok", 0),
                "rust_parse_error": counts.get("parse_error", 0),
                "rust_check_error": counts.get("check_error", 0),
                "rust_tool_error": counts.get("tool_error", 0),
                "rust_ok_pct": round(100.0 * counts.get("ok", 0) / total, 2) if total else None,
            }
        subsets[subset] = {
            "files": len(subset_rows),
            "matrix": {
                stage: dict(sorted(stages[stage].items()))
                for stage in sorted(stages)
            },
            "stages": stage_summary,
        }
    return {
        "schema": "bxsh-fleet-surface/rust-crosscheck-bxsh/v1",
        "bxsh_source": "results/static-files.tsv.gz",
        "bxsh_total_files": len(bxsh_files),
        "rust_files": len(records),
        "matched_files": len(matched),
        "unmatched_bxsh_count": len(unmatched_bxsh),
        "unmatched_bxsh_files": [
            {"repo": repo, "path": path}
            for repo, path in sorted(unmatched_bxsh)[:50]
        ],
        "unmatched_rust_count": len(unmatched_rust),
        "unmatched_rust_files": [
            {"repo": repo, "path": path}
            for repo, path in sorted(unmatched_rust)[:50]
        ],
        "by_subset": subsets,
    }


def write_crosscheck_tsv(path, crosscheck):
    rows = []
    for subset in ("all_matched", "pinned_match", "drifted_snapshot"):
        data = crosscheck["by_subset"].get(subset)
        if not data:
            continue
        for stage in sorted(data["matrix"]):
            for status in sorted(data["matrix"][stage]):
                rows.append(
                    {
                        "subset": subset,
                        "bxsh_stage": stage,
                        "rust_status": status,
                        "files": data["matrix"][stage][status],
                    }
                )
    write_tsv(path, ["subset", "bxsh_stage", "rust_status", "files"], rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--xsht", type=Path, default=DEFAULT_XSHT)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--mode", choices=("auto", "surface", "fallback"), default="auto")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--repo-timeout", type=float, default=900.0)
    parser.add_argument("--surface-workers", type=int, default=1)
    parser.add_argument("--surface-chunk", type=int, default=32)
    parser.add_argument("--skip-roles", default="reference")
    parser.add_argument("--skip-api-queries", action="store_true")
    parser.add_argument("--reuse-stage", action="store_true")
    parser.add_argument("--bxsh-files", type=Path, default=DEFAULT_BXSH_FILES)
    parser.add_argument("--pinned-summary", type=Path, default=DEFAULT_PINNED_SUMMARY)
    args = parser.parse_args()

    scratch = args.scratch.resolve()
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)
    (scratch / "home").mkdir(parents=True, exist_ok=True)
    (scratch / "tmp").mkdir(parents=True, exist_ok=True)
    manifest = read_json(args.manifest)
    if manifest.get("schema") != "bxsh-fleet-surface/fleet-manifest/v1":
        raise SystemExit("unexpected manifest schema %r" % manifest.get("schema"))
    skip_roles = {item for item in args.skip_roles.split(",") if item}
    started_at = time.time()

    if args.reuse_stage and (scratch / "rust-staged.json").exists():
        staged = read_json(scratch / "rust-staged.json")
    else:
        staged = stage_manifest(manifest, scratch, skip_roles)

    write_tsv(
        out_dir / "rust-staged-repos.tsv",
        [
            "name",
            "role",
            "origin",
            "status",
            "expected_revision",
            "observed_revision",
            "expected_tree",
            "observed_tree",
            "current_head",
            "xsh_files_expected",
            "xsh_files_staged",
            "pin_match",
            "snapshot_sha256",
            "stage_kind",
            "note",
        ],
        staged,
    )

    env = extractor_env(scratch)
    xsht = args.xsht.resolve()
    if not xsht.exists():
        raise SystemExit("Rust xsht binary not found: %s" % xsht)
    xsht_meta = binary_metadata(xsht, env)
    surface_probe = probe_surface(xsht, staged, scratch, env)
    check_probe = {}
    mode = args.mode
    if mode == "auto":
        mode = "surface" if surface_probe.get("available") else "fallback"
    if mode == "surface" and not surface_probe.get("available"):
        raise SystemExit("xsht surface is not available: %s" % surface_probe.get("reason", "probe failed"))
    if mode == "fallback":
        check_probe = probe_check(xsht, staged, scratch, env)
        if not check_probe.get("available"):
            raise SystemExit("xsht check is not available: %s" % check_probe.get("reason", "probe failed"))

    summary = fetch_api_summary(xsht, scratch, env)
    write_json(out_dir / "rust-api-summary.json", summary)
    items = build_api_items(summary)
    write_tsv(
        out_dir / "rust-api-items.tsv",
        ["api_id", "kind", "group", "overloads", "raw"],
        [
            {
                "api_id": api_id,
                "kind": items[api_id]["kind"],
                "group": items[api_id]["group"],
                "overloads": items[api_id]["overloads"],
                "raw": items[api_id]["raw"],
            }
            for api_id in sorted(items)
        ],
    )
    if args.skip_api_queries:
        query_status = {"skipped": len(items)}
        with gzip.open(out_dir / "rust-api-inventory.jsonl.gz", "wt", encoding="utf-8") as handle:
            for api_id in sorted(items):
                handle.write(
                    json.dumps(
                        {
                            "api_id": api_id,
                            "query": "",
                            "status": "not-queried",
                            "kind": items[api_id]["kind"],
                            "effects": [],
                            "tags": [],
                            "summary": "",
                        },
                        sort_keys=True,
                        separators=(",", ":"),
                    )
                    + "\n"
                )
    else:
        _, query_status = query_api_inventory(xsht, items, scratch, env, out_dir)
    inventory_meta = api_inventory_metadata(summary, items, xsht_meta, query_status, args.pinned_summary)
    write_json(out_dir / "rust-api-inventory-summary.json", inventory_meta)

    aggregate = None
    if mode == "surface":
        records, repo_rows, aggregate = extract_surface(xsht, staged, scratch, env, args, out_dir)
    else:
        records, repo_rows = extract_fallback(xsht, staged, scratch, env, args, out_dir)

    records.sort(key=lambda row: (row["repo"], row["path"]))
    repo_rows.sort(key=lambda row: row["name"])
    if aggregate is not None:
        for api_id, meta in items.items():
            aggregate["api_kinds"].setdefault(api_id, meta["kind"])
    surface_aggregates = write_aggregates(aggregate, out_dir) if aggregate is not None else None

    with gzip.open(out_dir / "rust-status-files.tsv.gz", "wt", encoding="utf-8") as handle:
        handle.write("repo\trole\tpin_match\tpath\tstatus\texit_code\tdiag_count\tfirst_code\tcodes\n")
        for row in records:
            unique_codes = sorted(set(row.get("codes", [])))
            handle.write(
                "\t".join(
                    [
                        row["repo"],
                        row["role"],
                        row["pin_match"],
                        row["path"],
                        row["status"],
                        str(row.get("exit_code", "")),
                        str(row.get("diag_count", 0)),
                        row.get("first_code", ""),
                        ",".join(unique_codes),
                    ]
                )
                + "\n"
            )
    if mode == "surface":
        with gzip.open(out_dir / "rust-surface-files.jsonl.gz", "wt", encoding="utf-8") as handle:
            for row in records:
                if row.get("surface") is not None:
                    surface_row = dict(row["surface"])
                    surface_row["repo"] = row["repo"]
                    surface_row["role"] = row["role"]
                    surface_row["pin_match"] = row["pin_match"]
                    handle.write(json.dumps(surface_row, sort_keys=True, separators=(",", ":")) + "\n")

    write_tsv(
        out_dir / "rust-repo-summary.tsv",
        [
            "name",
            "role",
            "stage_status",
            "pin_match",
            "xsh_files_expected",
            "xsh_files_extracted",
            "ok",
            "parse_error",
            "check_error",
            "tool_error",
            "expected_revision",
            "observed_revision",
            "snapshot_sha256",
        ],
        repo_rows,
    )
    write_json(out_dir / "rust-repo-summary.json", repo_rows)

    refusal_groups = {}
    code_files = defaultdict(set)
    code_occurrences = Counter()
    code_statuses = defaultdict(set)
    for row in records:
        key = (row["status"], row.get("first_code", ""))
        group = refusal_groups.setdefault(
            key,
            {"status": row["status"], "first_code": row.get("first_code", ""), "files": 0, "repos": set(), "example": "", "message": ""},
        )
        if row["status"] != "ok":
            group["files"] += 1
            group["repos"].add(row["repo"])
            if not group["example"]:
                group["example"] = row["repo"] + "/" + row["path"]
                group["message"] = row.get("message", "")
        unique_codes = set(row.get("codes", []))
        for code in row.get("codes", []):
            code_occurrences[code] += 1
        for code in unique_codes:
            code_files[code].add((row["repo"], row["path"]))
            code_statuses[code].add(row["status"])
    refusal_rows = []
    for key in sorted(refusal_groups, key=lambda item: (-refusal_groups[item]["files"], item)):
        group = refusal_groups[key]
        if group["files"] == 0:
            continue
        refusal_rows.append(
            {
                "status": group["status"],
                "first_code": group["first_code"],
                "files": group["files"],
                "repos": ",".join(sorted(group["repos"])),
                "example": group["example"],
                "message": group["message"],
            }
        )
    write_tsv(
        out_dir / "rust-refusals.tsv",
        ["status", "first_code", "files", "repos", "example", "message"],
        refusal_rows,
    )
    code_rows = [
        {
            "code": code,
            "files": len(code_files[code]),
            "occurrences": code_occurrences[code],
            "statuses": ",".join(sorted(code_statuses[code])),
        }
        for code in sorted(code_files, key=lambda code: (-len(code_files[code]), -code_occurrences[code], code))
    ]
    write_tsv(out_dir / "rust-diagnostic-codes.tsv", ["code", "files", "occurrences", "statuses"], code_rows)

    bxsh_files = load_bxsh_files(args.bxsh_files)
    crosscheck = compute_crosscheck(records, bxsh_files) if bxsh_files else None
    if crosscheck is not None:
        write_json(out_dir / "rust-crosscheck-bxsh.json", crosscheck)
        write_crosscheck_tsv(out_dir / "rust-crosscheck-bxsh.tsv", crosscheck)

    totals = Counter(row["status"] for row in records)
    pinned_totals = Counter(row["status"] for row in records if row["pin_match"] == "yes")
    drifted_totals = Counter(row["status"] for row in records if row["pin_match"] == "no")
    by_role = {}
    for role in sorted({row["role"] for row in records}):
        role_records = [row for row in records if row["role"] == role]
        counts = Counter(row["status"] for row in role_records)
        by_role[role] = {
            "files": len(role_records),
            "by_status": dict(sorted(counts.items())),
        }
    stage_status_counts = Counter(row["status"] for row in staged)
    missing_repos = [
        {"name": row["name"], "role": row["role"], "expected_revision": row["expected_revision"], "status": row["status"]}
        for row in staged
        if row["status"] in ("missing_repo", "missing_pin", "not_git", "stage_error", "pin_mismatch")
    ]
    summary_doc = {
        "schema": "bxsh-fleet-surface/rust-surface/v1",
        "scope": "macOS arm64 only; offline pinned fleet extraction",
        "extractor": {
            "mode": mode,
            "command": "xsht surface --format jsonl <files>" if mode == "surface" else "xsht check --format json <file>",
            "xsht_binary_sha256": xsht_meta["sha256"],
            "xsht_version": xsht_meta["version"],
            "xsht_path_placeholder": xsht_meta["path_placeholder"],
            "surface_available": bool(surface_probe.get("available")),
            "surface_probe": surface_probe,
            "check_probe": check_probe,
            "api_inventory_command": "xsht api summary --format jsonl",
            "awaiting": [] if mode == "surface" else AWAITING_FALLBACK,
        },
        "manifest": {
            "schema": manifest.get("schema"),
            "total_repositories": manifest.get("total_repositories"),
            "fleet_repositories": manifest.get("fleet_repositories"),
            "fleet_xsh_files": manifest.get("fleet_xsh_files"),
            "skip_roles": sorted(skip_roles),
        },
        "staging": {
            "status_counts": dict(sorted(stage_status_counts.items())),
            "missing_or_drifted": missing_repos,
        },
        "files": {
            "extracted": len(records),
            "by_status": dict(sorted(totals.items())),
            "pinned_match": {
                "files": sum(pinned_totals.values()),
                "by_status": dict(sorted(pinned_totals.items())),
            },
            "drifted_snapshot": {
                "files": sum(drifted_totals.values()),
                "by_status": dict(sorted(drifted_totals.items())),
            },
            "by_role": by_role,
        },
        "top_refusal_codes": [
            {"status": row["status"], "first_code": row["first_code"], "files": row["files"]}
            for row in refusal_rows[:20]
        ],
        "api_inventory": {
            "summary_file": "rust-api-summary.json",
            "items_file": "rust-api-items.tsv",
            "inventory_file": "rust-api-inventory.jsonl.gz",
            "metadata_file": "rust-api-inventory-summary.json",
            "derived_items": inventory_meta["derived_items"],
            "query_status": query_status,
        },
        "crosscheck_bxsh": {
            "files": crosscheck["matched_files"],
            "matched": crosscheck["by_subset"].get("all_matched"),
            "pinned_match": crosscheck["by_subset"].get("pinned_match"),
            "drifted_snapshot": crosscheck["by_subset"].get("drifted_snapshot"),
            "unmatched_bxsh_count": crosscheck["unmatched_bxsh_count"],
            "unmatched_bxsh_files": crosscheck["unmatched_bxsh_files"],
        }
        if crosscheck
        else None,
        "surface_aggregates": surface_aggregates,
        "elapsed_seconds": round(time.time() - started_at, 1),
    }
    write_json(out_dir / "rust-summary.json", summary_doc)
    print(
        json.dumps(
            {
                "mode": mode,
                "files": len(records),
                "by_status": dict(sorted(totals.items())),
                "matched_bxsh": crosscheck["matched_files"] if crosscheck else 0,
                "elapsed_seconds": summary_doc["elapsed_seconds"],
            },
            sort_keys=True,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
