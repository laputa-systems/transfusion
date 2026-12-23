# Thin convenience wrapper over the single Buildlib task path.
# The task catalog itself is build.xsh; everything delegates to the approved launcher.
# macOS arm64 (aarch64-apple-darwin) only for this campaign pass.

TASKS := sh bootstrap/buildlib-tasks build.xsh
TASK_NAMES := bootstrap/acquire check lint test-unit graph export-check parity progress frontier qualify bench refresh-plan refresh-verify dist

.PHONY: tasks $(TASK_NAMES)

tasks:
	@mkdir -p "$(CURDIR)/.work/tmp" "$(CURDIR)/.work/cache"
	XDG_CACHE_HOME="$(CURDIR)/.work/cache" TMPDIR="$(CURDIR)/.work/tmp" $(TASKS) tasks --json

$(TASK_NAMES):
	@mkdir -p "$(CURDIR)/.work/tmp" "$(CURDIR)/.work/cache"
	XDG_CACHE_HOME="$(CURDIR)/.work/cache" TMPDIR="$(CURDIR)/.work/tmp" $(TASKS) run $@
