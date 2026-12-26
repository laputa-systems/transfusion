#!/usr/bin/env python3
"""Disposable mutations for the TRF-41 refresh-verify negative controls."""

import json
import shutil
import sys
from pathlib import Path

PLAN = "receipts/TRF-41/plan-v0.0.22.json"
COPY_PATHS = [
    "locks",
    "provenance",
    "scripts",
    "bootstrap",
    "build.xsh",
    "upstream",
    "receipts/TRF-33/promotion",
    "receipts/TRF-33/frontier-final2",
    "receipts/TRF-33/oracle-final2",
    "apps/bxsh/compat/frontier",
]


def write_plans(out_dir):
    base = json.loads(Path(PLAN).read_text(encoding="utf-8"))

    def write(name, mutate):
        data = json.loads(json.dumps(base))
        mutate(data)
        Path(out_dir, name).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    write("plan-tampered-input.json", lambda d: d["inputs"].__setitem__("digest", "0" * 64))
    write("plan-tampered-gate.json",
          lambda d: d["promotion"]["gates"]["oracles"][0].__setitem__("sha256", "0" * 64))
    write("plan-tampered-frontier.json",
          lambda d: d["promotion"]["gates"]["frontier"].__setitem__("expected_matched_sha256", "0" * 64))
    write("plan-tampered-current-baseline.json",
          lambda d: d["promotion"]["gates"]["current_baseline"].__setitem__(
              "expected_matched_sha256", "0" * 64))
    write("plan-tampered-current-tree.json",
          lambda d: d["dev_store"].__setitem__("current_tree_identity", "0" * 64))
    write("plan-tampered-identity.json",
          lambda d: d["promotion"]["identity"].__setitem__("dev_store_identity", "0" * 64))
    write("plan-missing-rollback.json", lambda d: d["rollback"].__setitem__(
        "preserved", [{"tag": "v0.0.19", "commit": "0" * 40, "dev_identity": "0" * 64}]))


def copy_tree(dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for rel in COPY_PATHS:
        source = Path(rel)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, copy_function=shutil.copy2)
        else:
            shutil.copy2(source, target)
    for rel in ("receipts/TRF-41/plan-v0.0.22.json", "receipts/TRF-41/plan-v0.0.22-inventory.tsv"):
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rel, target)


def flip_oracle(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["cases"][0]["verdict"] = "differ"
    data["cases"][0]["pass"] = False
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv):
    if len(argv) >= 2 and argv[1] == "plans" and len(argv) == 3:
        write_plans(argv[2])
    elif len(argv) >= 2 and argv[1] == "tree" and len(argv) == 3:
        copy_tree(argv[2])
    elif len(argv) >= 2 and argv[1] == "flip-oracle" and len(argv) == 3:
        flip_oracle(argv[2])
    else:
        print("usage: control-mutations.py plans DIR | tree DEST | flip-oracle RECEIPT", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
