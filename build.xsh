##! Transfusion task catalog. Run it through the approved Buildlib bootstrap launcher:
##!   sh bootstrap/buildlib-tasks build.xsh tasks --json
##!   sh bootstrap/buildlib-tasks build.xsh plan check --json
##!   sh bootstrap/buildlib-tasks build.xsh run check
##!
##! macOS arm64 (aarch64-apple-darwin) only for this campaign pass. Tasks whose
##! implementation belongs to later campaign gates run scripts/bootstrap-unimplemented.sh
##! and fail with a clear nonzero status; they never report a pass.

use task_runner

let root = process.script_path()?.resolve()?.parent()

let catalog = task_runner.Catalog(
  steps: [
    task_runner.Step(name: "seed-acquire", needs: [], resources: ["acquisition"], effects: [.Network, .Write],
                     action: .Argv(["sh", "scripts/acquire-seed.sh", "--fetch"])),
    task_runner.Step(name: "layout-check", needs: [], resources: ["workspace"], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-check.sh"])),
    # B1 native compiler chain and S1 app builds (scripts/bootstrap-chain.sh). Every step
    # shares the `chain` resource and needs the previous generation, so the chain never
    # runs two steps at once even with --jobs > 1. Outputs stay under the ignored
    # per-worktree store .work/chain; the seed archive is read from the isolated cache.
    task_runner.Step(name: "chain-seed-extract", needs: ["layout-check"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "seed-extract"])),
    task_runner.Step(name: "chain-closure-ws", needs: ["chain-seed-extract"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "closure-ws"])),
    task_runner.Step(name: "chain-load", needs: ["chain-closure-ws"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "load"])),
    task_runner.Step(name: "chain-stage1-build", needs: ["chain-load"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage1-build"])),
    task_runner.Step(name: "chain-stage1-check", needs: ["chain-stage1-build"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage1-check"])),
    task_runner.Step(name: "chain-stage1-std-store", needs: ["chain-stage1-build"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage1-std-store"])),
    task_runner.Step(name: "chain-stage2-gate", needs: ["chain-stage1-check", "chain-stage1-std-store"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage2-gate"])),
    task_runner.Step(name: "chain-stage2-check", needs: ["chain-stage2-gate"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage2-check"])),
    task_runner.Step(name: "chain-stage2-check-fresh", needs: ["chain-stage2-gate"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage2-check-fresh"])),
    task_runner.Step(name: "chain-stage3-build", needs: ["chain-stage2-gate", "chain-stage2-check", "chain-stage2-check-fresh"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage3-build"])),
    task_runner.Step(name: "chain-stage3-std-store", needs: ["chain-stage3-build"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage3-std-store"])),
    task_runner.Step(name: "chain-stage4-build", needs: ["chain-stage3-std-store"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "stage4-build"])),
    task_runner.Step(name: "chain-reproduce", needs: ["chain-stage4-build"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "reproduce"])),
    task_runner.Step(name: "chain-apps-build", needs: ["chain-reproduce"], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "apps-build"])),
    # TRF-38 dev fast path: verify the content-addressed shared compiler/std-store entry and
    # build the S1 apps from it; on a miss, changed identity or failed verification the action
    # falls back to the full chain (in the per-worktree .work/chain) and seals the verified
    # artifacts. `bootstrap/build` above never reads the dev store.
    task_runner.Step(name: "dev-apps-build", needs: [], resources: ["chain"], effects: [.Write],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "dev-apps-build"])),
    task_runner.Step(name: "dev-store-verify", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-chain.sh", "dev-store-check"])),
    task_runner.Step(name: "lint", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "lint"])),
    task_runner.Step(name: "test-unit", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "test-unit"])),
    task_runner.Step(name: "graph", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "graph"])),
    task_runner.Step(name: "export-check", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "export-check"])),
    task_runner.Step(name: "parity", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "parity"])),
    task_runner.Step(name: "progress", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "progress"])),
    task_runner.Step(name: "frontier", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "frontier"])),
    task_runner.Step(name: "qualify", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "qualify"])),
    task_runner.Step(name: "bench", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "bench"])),
    task_runner.Step(name: "refresh-plan", needs: [], resources: [], effects: [.Write],
                     action: .Argv(["python3", "scripts/refresh.py", "plan"])),
    task_runner.Step(name: "refresh-verify", needs: [], resources: [], effects: [.Write],
                     action: .Argv(["python3", "scripts/refresh.py", "verify"])),
    task_runner.Step(name: "dist", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "dist"])),
  ],
  tasks: [
    task_runner.Task(name: "bootstrap/acquire", summary: "verify or explicitly acquire the pinned macOS arm64 Blood seed into the isolated cache", targets: ["seed-acquire"]),
    task_runner.Task(name: "bootstrap/build", summary: "full-chain qualification (never reads the dev store): build the macOS arm64 B1 compiler chain from the pinned seed and locked toolchain (stage1 -> Stage-2 gate -> stage2 -> stage3 -> stage4) with isolated stores", targets: ["chain-reproduce"]),
    task_runner.Task(name: "apps/build", summary: "build the S1 apps bxsh.main -> xsh and bxsht.main -> xsht from the verified shared dev compiler/std-store, falling back to the full chain and sealing verified artifacts on a miss or changed identity", targets: ["dev-apps-build"]),
    task_runner.Task(name: "apps/dev-store", summary: "verify the shared verified dev compiler/std-store entry for the current input identity without building (exits nonzero when missing, mismatched or tampered)", targets: ["dev-store-verify"]),
    task_runner.Task(name: "check", summary: "verify vendored Buildlib bootstrap pins, locks, source snapshot manifest and isolated cache", targets: ["layout-check"]),
    task_runner.Task(name: "lint", summary: "not implemented in this campaign pass; exits nonzero", targets: ["lint"]),
    task_runner.Task(name: "test-unit", summary: "not implemented in this campaign pass; exits nonzero", targets: ["test-unit"]),
    task_runner.Task(name: "graph", summary: "not implemented in this campaign pass; exits nonzero", targets: ["graph"]),
    task_runner.Task(name: "export-check", summary: "not implemented in this campaign pass; exits nonzero", targets: ["export-check"]),
    task_runner.Task(name: "parity", summary: "not implemented in this campaign pass; exits nonzero", targets: ["parity"]),
    task_runner.Task(name: "progress", summary: "not implemented in this campaign pass; exits nonzero", targets: ["progress"]),
    task_runner.Task(name: "frontier", summary: "not implemented in this campaign pass; exits nonzero", targets: ["frontier"]),
    task_runner.Task(name: "qualify", summary: "not implemented in this campaign pass; exits nonzero", targets: ["qualify"]),
    task_runner.Task(name: "bench", summary: "not implemented in this campaign pass; exits nonzero", targets: ["bench"]),
    task_runner.Task(name: "refresh-plan", summary: "R10 refresh plan: record candidate commit/tree, seed, full Git diff inventory, drift classes, input digests, bootstrap closure and rollback pointer; no-op on the current pin", targets: ["refresh-plan"]),
    task_runner.Task(name: "refresh-verify", summary: "R10 refresh verify: check a post-promotion plan receipt against working-tree inputs, the sealed dev-store identity, TRF-33 promotion gates and the rollback entry; fails closed on mismatch", targets: ["refresh-verify"]),
    task_runner.Task(name: "dist", summary: "not implemented in this campaign pass; exits nonzero", targets: ["dist"]),
  ],
)

# Hooks record the received signal for the deferred reraise. XSH forbids setting bindings
# from a hook, so the marker file travels through the filesystem.
let interrupted = fs.temp_sibling(fp"{env.get_or("TMPDIR", "/tmp")?}/transfusion-tasks")?
defer task_runner.reraise(interrupted)

on SIGHUP [fs, process, error] {
  interrupted.write("HUP")
  exit 129
}

on SIGINT [fs, process, error] {
  interrupted.write("INT")
  exit 130
}

on SIGQUIT [fs, process, error] {
  interrupted.write("QUIT")
  exit 131
}

on SIGTERM [fs, process, error] {
  interrupted.write("TERM")
  exit 143
}

proc apply(name: Str) {
  task_runner.execute(catalog, root, name)
}

exit task_runner.run_cli(catalog, root, args, apply)?
