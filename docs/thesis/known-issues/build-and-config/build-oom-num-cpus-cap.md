# FSW build OOM (exit 137) from unbounded -j parallelism

**Status:** Resolved

**Symptom:** `make fsw` aborts ~70% through the mission-install tree (typically
compiling `cs_cmds.c`) with `Error 137` and sibling jobs `Terminated`.

**Root cause:** `nos3/scripts/env.sh` set `NUM_CPUS="$(nproc)"` (= 20 on this
devcontainer), so `fsw_build.sh` ran `-j20` inside Docker with no `--memory`
cap. About 20 concurrent gcc processes at ~300 MB peak each exceeded the
7.6 GiB host budget (less ~2 GiB held by other tooling); the kernel OOM-killer
SIGKILLs a gcc (exit 137) and make propagates SIGTERM to siblings.

**Fix:** `nos3/scripts/env.sh` now sets `NUM_CPUS="${NUM_CPUS:-$(nproc)}"`,
allowing an override that also feeds Docker's `--cpus`. Use
`NUM_CPUS=6 make fsw` (or `NUM_CPUS=4` if ELK is running). Affects `make sim`
and `debug.sh` too (all source env.sh).

**Verification:** `docker stats` shows the build container peaking under ~5 GiB;
build passes the 70% mark and completes mission-install; artifacts at
`fsw/build/amd64-nos3/default_cpu1/exe/cpu1/core-cpu1` and
`fsw/build/exe/cpu1/cf/*.so`.
</content>
