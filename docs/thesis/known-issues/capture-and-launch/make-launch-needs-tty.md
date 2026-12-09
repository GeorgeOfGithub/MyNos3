# make / make launch fail without a TTY (non-interactive shells)

**Status:** Constraint

**Symptom (what breaks if violated):** From a non-interactive shell (CI piping,
cron, automated tooling), `make` / `make launch` fail with `the input device is
not a TTY` and `make[1]: *** Error 1`.

**Root cause:** `DFLAGS` in `nos3/scripts/env.sh` is `docker run --rm -it ...`;
the `-it` requires an allocated TTY.

**Fix:** Wrap the command to allocate a pseudo-TTY:
`script -qec "make" /tmp/build.log` (works for `make launch`, `make save-run`,
etc.). Caveat: `make launch` backgrounds capture scripts; if run under `script`
as a background task, the wrapper exiting SIGHUPs those captures (see
[omni_logs freeze](sim-log-capture-freeze.md)). Restart them detached, for
example
`setsid nohup ./scripts/cfs_evs_capture.sh >>omni_logs/cfs_evs.log 2>/dev/null </dev/null &`
(same for `sim_logs_capture.sh`, `cpu_monitor.sh`, `passive_listener.py`).
</content>
