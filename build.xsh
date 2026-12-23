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
    task_runner.Step(name: "refresh-plan", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "refresh-plan"])),
    task_runner.Step(name: "refresh-verify", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "refresh-verify"])),
    task_runner.Step(name: "dist", needs: [], resources: [], effects: [],
                     action: .Argv(["sh", "scripts/bootstrap-unimplemented.sh", "dist"])),
  ],
  tasks: [
    task_runner.Task(name: "bootstrap/acquire", summary: "verify or explicitly acquire the pinned macOS arm64 Blood seed into the isolated cache", targets: ["seed-acquire"]),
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
    task_runner.Task(name: "refresh-plan", summary: "not implemented in this campaign pass; exits nonzero", targets: ["refresh-plan"]),
    task_runner.Task(name: "refresh-verify", summary: "not implemented in this campaign pass; exits nonzero", targets: ["refresh-verify"]),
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
