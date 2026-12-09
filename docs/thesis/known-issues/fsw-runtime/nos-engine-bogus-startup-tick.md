# NOS Engine bogus startup tick stalls OS_TaskDelay and the 1 Hz timer

**Status:** Resolved

**Symptom:**
- Pattern A: After a clean boot, TO_LAB logs "TO Lab Initialized, Awaiting
  enable command" then goes silent forever; `attack_logs/cfs_god_view.json`
  stays 0 bytes; `Msg Limit Err, MsgId 0x18e8` fires every ~30 s; gdb shows
  TO_LAB stuck in `NOS_clock_nanosleep`'s `while (sim_time < end_time)` loop with
  `end_time` ~14 sim-years out.
- Pattern B (after fixing only Path 1): TO_LAB unsticks and emits "TO telemetry
  output enabled" every 30 s, but `cfs_god_view.json` carries only `0x0808`
  (EVS) packets and no HK MIDs. `TIME_ONEHZ_TASK` shows ~10 voluntary context
  switches over minutes; cFE TIME's 1 Hz tick never fires, so SCH never wakes
  and no HK telemetry flows.

**Root cause:** `CFE_PSP_NosTickCallback`
(`fsw/psp/fsw/nos-linux/src/cfe_psp_start.c`) occasionally delivers a bogus huge
first NOS Engine tick (~4.5e10-5.6e10 ticks, about 14-17 sim-years). Two places
in `nos3/fsw/osal/src/os/nos/src/NOS-time.c` capture `CFE_PSP_sim_time` into
state that is never corrected when the clock rebases:
1. `NOS_clock_nanosleep` captures `end_time = req_ticks + sim_time` once on
   entry; if caught at a bogus tick the poll loop spins forever (any task doing
   `OS_TaskDelay`, for example TO_LAB, blocks forever) -> Pattern A.
2. `NOS_timer_settime` arms `expire_time += sim_time` for relative timers; if
   caught at a bogus tick, `NOS_timer_fire` never sees `expire_time <= time` and
   the timer never fires, including cFE TIME's 1 Hz tick -> Pattern B.

**Fix:** Add rebase guards at BOTH poison points in `NOS-time.c` (a one-sided
fix causes Pattern B):
- `NOS_clock_nanosleep`: each iteration, if
  `flags==0 && (end_time - sim_time) > max_residual` (with
  `max_residual = req_ticks * 1000`, or `ticks_per_second * 10` for zero-tick
  requests), rebase `end_time = sim_time + req_ticks` and CONTINUE the loop
  normally (do not `break`; break returns early and starves apps of their
  requested sleep).
- `NOS_timer_fire`: per armed entry compute `interval_ticks` from `it_interval`,
  set `max_future = interval_ticks * 1000` (or `ticks_per_second * 10`); if
  `expire_time > time + max_future`, rebase `expire_time = time + interval_ticks`,
  then run the normal `expire_time <= time` fire check in the same iteration.

Live workaround (no rebuild, Path 1 only): attach `strace` to TO_LAB's host TID
for ~1 s; the ptrace-driven `EINTR` propagates up to `OS_TaskDelay_Impl`'s
`do...while(status==EINTR)`, re-entering `NOS_clock_nanosleep` and recomputing
`end_time` from the now-sane `sim_time`.

Open follow-up: `CFE_PSP_NosTickCallback` should validate incoming ticks and
reject values far ahead of the previous tick / wall-clock (not yet done).

**Verification:** With both guards, `TIME_ONEHZ_TASK` voluntary context switches
climb ~1/s, SCH fires 1 Hz HK requests, and `cfs_god_view.json` grows with all
heritage HK MIDs; `omni_logs/tlm_hk_decoded.log` populates with numeric HK
fields.
</content>
