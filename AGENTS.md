# Agent guide

Read [docs/roadmap.md](docs/roadmap.md) before starting. It fixes source pins, donor policy, sequence, gates, ownership and stop rules. "Continue the campaign" means its working loop.

- Start T00; create fleet-compatible buildlib task wiring and TODO tickets from the roadmap, then dispatch independent ready lanes with usr/orchestrate. Coordinator owns shared interfaces, locks, TODO, integration and generated ratchets.
- Import pristine Blood source separately from integration patches; preserve upstream notices. Do not change source/semantic pins during feature work.
- Use locked toolchain and Buildlib tasks only; no implicit downloads or fallback. Linux x86-64 musl native first; isolate the bootstrap seed if it needs glibc. Do not claim qualification from a cross-build.
- Write executable contracts first. Rust XSH at pinned target is the primary oracle. Protect recorded outcomes, track unsupported/refused/host-blocked separately, run independent negative controls. No hidden fallback to another interpreter.
- Read the pinned Blood skill and use isolated compiler stores. Use narrow tests for lane work, full gates on integration, reserve resources for native qualification and benchmarks.
- Keep production XSH unchanged. Record blockers and evidence, park stalled tickets per roadmap, continue independent work.
