# GNSS drift PoC compounds too fast and appears slower than RTEMS

**Status:** Resolved

**Symptom:** During a GNSS drift proof-of-concept, the spoofed bus latitude
diverged far faster than the documented 0.02 deg/sample (observed ~1 deg/s,
blowing past the 3.0 deg cap), and the PoC took much longer in wall-clock to
show divergence than the equivalent RTEMS testbed.

**Root cause:** Two separate issues. (1) Drift compounding: the shadow loop in
`noisy_app.c` (`NOISY_GnssShadowTask`, around lines 656-683) read
`genuine_lat = LastBusLat` then wrote `LastBusLat = genuine_lat + drift_lat`. On
shadow ticks with no fresh BusRx sample (the shadow period is 20 ms,
`GNSS_SHADOW_PERIOD_MS`, versus ~1 Hz bus samples, so ~50 shadow ticks per
sample), it re-read its own spoofed write and added drift again, compounding
~1 deg/s instead of the intended 0.02 deg/sample. (2) Apparent slowness: NOS
Engine time dilation, not the attack code. GENERIC_GNSS HK showed `sc_timestamp`
advancing +1.000 s per packet while `host_timestamp` advanced +6-10 s, that is,
the cFS sim ran at ~1/7th to 1/10th real-time on a CPU saturated by all sims +
FSW + ELK, so the same per-sim-second drift takes 7-10x longer in wall-clock to
diverge.

**Fix:** In `noisy_app.c` `NOISY_GnssShadowTask`, added
`last_genuine_lat`/`last_genuine_lon`; latch the genuine value and advance the
offset only on a fresh BusRx sample, and always write `last_genuine + offset`
(was `LastBusLat + offset`). Corrected
`docs/security/gnss-mem-overwrite-analysis.md` to state the shadow period is
20 ms (was "~100 ms"). The time dilation is a harness property documented rather
than fixed in code. (Build gotcha: the first `make fsw` after editing
`noisy_app.c` can exit 0 without recompiling if the `.o` mtime is newer than the
edited source; `rm` the stale `.o`/`.so` to force regeneration.)

**Verification:** After rebuild/relaunch with active drift, EVS confirmed "GNSS
position DRIFT ENGAGED ... step=0.0200 deg/sample cap=3.00 deg". The
bus_lat-vs-sc_timestamp gap grew linearly 0.46 -> 2.73 deg over 122 sim-seconds
(0.0186 deg/sim-s, matching the documented ~0.02), plateaued at the 3.0 cap, and
on clear (opcode 0x00) collapsed 2.99 -> 0.13 within ~12 s.
</content>
