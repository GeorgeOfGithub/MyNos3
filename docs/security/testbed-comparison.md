# Testbed comparison: cFS/Linux vs RTEMS (GNSS spoof PoC)

This document defines how the two thesis testbeds are kept comparable so the GNSS
direct-memory spoof PoC and its Kibana representation are identical except for the
deliberate platform differences. It records the differences that are intended, the
items that are identical by construction, the fixes applied on 2026-06-10, and the
procedure for an apples-to-apples comparison.

- **cFS/Linux** (this repo): ELK instance `nos3-draco`, Elasticsearch :9202, Kibana :5603.
- **RTEMS** (`github.com/blackhawk27/dtu-satellite-supply-chain-NOS3-Draco-RTEMS`):
  ELK instance `nos3-rtems`, Elasticsearch :9201, Kibana :5602.

## Intended differences (the ONLY allowed deltas)

1. **Victim-symbol resolution in the PoC.** RTEMS links every app statically into one
   image with a flat global symbol table, so the implant reaches the GNSS position
   cache with a plain `extern GENERIC_GNSS_AppData`. cFS loads each app as an
   `RTLD_LOCAL` `.so`, so the implant resolves the symbol at runtime via
   `dlopen("cf/generic_gnss.so", RTLD_NOLOAD) + dlsym` (`NOISY_ResolveGnssAppData`,
   `noisy_app.c`). Same single-address-space write thereafter. See
   `gnss-mem-overwrite-analysis.md` and `draco-linux-poc.md`.
2. **ELK instance identity.** Project name, ES/Kibana ports, and Docker network differ
   so both stacks can run side by side. These are load-bearing - do NOT unify them.
3. **Wall-clock rate (NOS Engine time dilation).** Both run the same sim-time logic, but
   wall-clock rate depends on host CPU load. On this box cFS ran at ~1/7-1/10th
   real-time (`sc_timestamp` +1.0 s per HK vs `host_timestamp` +6-10 s). This is NOT a
   code difference; never compare the testbeds on a wall-clock axis. Always compare on
   `sc_timestamp` (sim time), which cancels dilation. To reduce dilation, free host CPU
   (stop unused sims/ELK during a measured run) or pin more cores to the sim.

## Identical by construction (verified 2026-06-10)

- **PoC opcodes / trigger.** `0x00/0x02/0x06/0x08/0x0A/0x0C/0x0E`, carrier MID `0x18E0`,
  direct MID `0x18F2`, and `attack_eps_piggyback.py` `OPCODES` match. GNSS drift `#define`s
  match: `GNSS_DRIFT_LAT/LON_STEP 0.02`, `*_CAP 3.0`, `GNSS_SHADOW_PERIOD_MS 20`.
- **Logstash GNSS parsing.** `[GNSS_TRUTH]` -> `gnss_truth_lat/lon/alt_m`, `[GNSS]` sat
  counts, Denmark box (lat 55-58, lon 8-16), and PoC EVS tags (`piggyback_opcode`,
  `eps_spoof`, `sb_pool_lock`) are identical. ZTA/SB_ACL parsing is intentionally absent
  from cFS (see `debug/rtems_port_ledger.md`).
- **Index template.** `refresh_interval: 5s`; identical GNSS field mappings; `gnss_truth_*`
  and `in_denmark_box_truth` are dynamic on both.
- **GNSS PoC dashboard** (`build_poc_gnss`, dashboard "PoC: GNSS Position Spoof"): same
  panels (bus-vs-truth lat, bus-vs-truth lon, teleport ticks `gnss_lat in [-0.5,0.5]`,
  Denmark box bus-vs-truth, spacecraft-mode timeline, EVS tail), 10 s refresh, `now-30m`.

## Fixes applied 2026-06-10 (must exist in BOTH repos to compare)

These were diagnosed on cFS but the root causes exist in the shared baseline, so the
same fixes must be mirrored into the RTEMS repo for a valid comparison.

1. **Truth-stop was a log-capture artifact, not the attack.** The GNSS sim keeps emitting
   `[GNSS_TRUTH]`; the `omni_logs/*.log` capture layer stopped writing. Fixed in
   `nos3/scripts/sim_logs_capture.sh` (reattach `docker logs -f` on any stream drop, not
   only on container restart, using `--since` to avoid re-dump/duplication) and
   `nos3/Makefile` (capture children started under `setsid </dev/null` so they survive
   the launch shell / pty exit). Verified: truth tracks the container live, survives a
   killed stream and `make launch` returning, no duplicate lines.
2. **Drift compounding.** `NOISY_GnssShadowTask` re-read its own spoofed `LastBusLat`
   between fresh samples and re-added the step (~50x/sample at 20 ms vs 1 Hz) -> ~1 deg/s
   runaway. Fixed by latching `last_genuine_*` on a fresh sample and writing
   `last_genuine + offset`. Verified: rises ~0.02 deg/sim-s, plateaus at the 3.0 cap,
   snaps back to truth on clear. `gnss-mem-overwrite-analysis.md` shadow-period note
   corrected 100 ms -> 20 ms.

> RTEMS-side TODO: apply both fixes in the RTEMS repo (its drift loop is byte-identical
> and its capture layer shares the same pattern) before publishing comparison curves.

## Comparison procedure

Run the identical scenario on each testbed:

```bash
cd nos3 && make launch        # via the TTY wrapper; wait for a valid GNSS FIX
./scripts/attack/run_gnss_drift_compare.sh --label cfs    # on cFS
# (on RTEMS, same script, --label rtems)
```

It writes `omni_logs/gnss_drift_compare_<label>.csv`:
`wall_iso,phase,bus_sc_timestamp,bus_lat,bus_lon,truth_lat,truth_lon,gap_lat`.

Overlay `gap_lat` vs `bus_sc_timestamp` (sim time) from both CSVs. With the drift fix in
place both testbeds should show the same curve: linear ~0.02 deg/sim-s rise, plateau at
3.0 deg, snap-back to ~0 on the `0x00` clear - independent of wall-clock dilation.

For the full picture also archive each run with
`make save-run RUN_LABEL=gnss_drift_<platform>` and compare the "PoC: GNSS Position
Spoof" dashboards (bus-vs-truth panels) side by side.

## Measured cFS reference (2026-06-10, dilation ~2.5-7x)

- Drift offset growth: 0.46 -> 2.73 deg over 122 sim-seconds = **0.0186 deg/sim-s**
  (orbital ~0.04 + drift ~0.02), plateau at the 3.0 cap (gap 2.99 at clear).
- Clear (`0x00`): gap collapsed 2.99 -> 0.13 within ~12 s.
- Truth + bus both indexed throughout (`gnss_truth_lat` and `gnss_lat` present in ES).
