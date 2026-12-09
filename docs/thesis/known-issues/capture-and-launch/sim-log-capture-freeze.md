# omni_logs freeze mid-run (capture children killed by SIGHUP; reattach guard bug)

**Status:** Resolved

**Symptom:** Kibana telemetry (including `gnss_truth_*`) appears to "stop" or
freeze part way through a run, sometimes seemingly correlated with an attack
trigger. The sim and FSW are actually fully alive:
`docker logs sc01-generic-gnss-sim` keeps emitting live data while
`omni_logs/nos3-gnss.log` stays frozen. All `omni_logs/*.log` files freeze
together and no `docker logs -f` capture processes remain. A second, separate
case: when a single sim container restarts, only its `omni_logs/<sim>.log`
freezes while the others keep flowing.

**Root cause:** Host-side capture-layer bugs, unrelated to any attack. (1) The
`make launch` recipe backgrounded the capture children (cfs_evs_capture,
sim_logs_capture, cpu_monitor, god_view_capture, passive_listener) with a bare
`&`. When `make launch` returned and its controlling shell (notably under the
required `script -qec` TTY wrapper) exited, SIGHUP tore down the whole process
group, killing every capture child at once; the Docker containers (separate
process tree) survived, so the sim kept running but nothing wrote to omni_logs.
(2) `nos3/scripts/sim_logs_capture.sh` `reattach_worker` only re-ran
`docker logs -f` when the container `StartedAt` changed; if the log stream
broke/EOF'd without a container restart, `wait` returned, StartedAt was
unchanged, and it never reattached, freezing that one file permanently. (A
secondary cosmetic effect: the `docker logs -f >> file` pipe buffers, so
low-volume truth streams lag minutes behind high-volume ones even in a healthy
run.)

**Fix:** (1) In `nos3/Makefile`, start the capture children under
`setsid ... </dev/null` so they become their own session leaders and survive the
launch shell / pty closing (`stop.sh`'s `pkill -f` still matches them). (2) In
`sim_logs_capture.sh`, reattach whenever the stream drops while the container is
Running, not only on a StartedAt change: use `--since <StartedAt>` on a
(re)start and `--since <now>` on a same-run resume, so history is never
re-dumped and lines never duplicate.

**Verification:** On relaunch, `sim_logs_capture.sh` ran as its own session
leader (SID==PID) and captures survived after `make launch` returned. The
omni file's last truth matched the container's last truth (in sync, no freeze).
Killing the lone `docker logs -f` gnss child with no container restart triggered
a respawn with truth lines total == unique (no duplication); the old code would
have frozen the file permanently. Truth flowed throughout an active drift attack
under load.

Note: an empty (0-byte) set of `nos3-*.log` files with bus TM otherwise flowing
is a different failure: `sim_logs_capture.sh` lost its executable bit. Restore
`+x` and restart the capture.
</content>
