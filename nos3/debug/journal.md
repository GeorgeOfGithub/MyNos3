# Debug journal

## 2026-04-25: 42 startup hang root-cause + fix

**Symptom**: After my round-1 changes (ST sim swap to synthetic provider,
SCH msgtbl edits, etc.), 42 (`sc01-fortytwo`) intermittently hung at startup
with 0% CPU. GPS sim consequently emitted all-zero positions and the Denmark
geofence never fired in restarted runs.

**Root cause** (verified via `cat /proc/1/syscall` and `/proc/1/fd/<n>` inside
the container): 42 was blocked in `accept()` on listening socket FD 16,
which mapped to TCP port **4282**. Inp_IPC.txt's "Star Tracker IPC" entry
told 42 to be `TX SERVER on port 4282` - i.e. listen on 4282 and wait for the
ST sim to connect as a client. After my round-1 swap of the ST sim from
`GENERIC_STAR_TRACKER_42_PROVIDER` to `GENERIC_STAR_TRACKER_PROVIDER`
(synthetic, no 42 dependency), nothing connects to 4282 anymore. 42's
sequential IPC bring-up therefore wedges on the synthetic-bypassed socket
and never reaches its main sim loop, so no orbit data is produced.

**Fix**: `cfg/InOut/Inp_IPC.txt` - Star Tracker IPC entry, IPC Mode `TX` -> `OFF`
(file also re-synced to `cfg/build/InOut/` and `~/.nos3/42/NOS3InOut/`).

**Cautionary detail**: 42's input parser is line-by-line and rejects standalone
`#` comment lines or values followed by extra tokens with `Bogus input X in
DecodeString (42init.c:249)`. Comments must stay on the same line after the
`!` terminator and must be brief.

**Verification**: With the fix, `sc01-fortytwo` jumps to ~95-160% CPU at
startup and GPS produces valid orbit telemetry within ~10 sec of TELEMETRY
connect (e.g. ECEF coordinates `4299862, -57113, 5239375` and Geodetic
`(0.88, -0.013, 399992) rad/m`). Denmark overfly fires on schedule.

**Load-bearing**: this edit must not be reverted unless the ST sim is also
reverted to the 42 provider. If both ST and 42 IPC mode are flipped back
together, document why before touching either.

---

## 2026-04-25 17:50 - Sensor Ground Truth panels: enable + decode + poll

**Symptom**: Sensor Ground Truth Overview dashboard panels (Magnetometer,
IMU Accelerations, IMU Gyro Rates, FSS Sun Angles, Star Tracker Quaternion,
Reaction Wheel Momenta) returned no documents on a live `make launch`. All
six TSVB visualisations filter on `mag_x`, `imu_acc_x`, `fss_alpha`,
`st_q0`, `rw_momentum` etc., and only `rw_momentum` and `st_q*` had data
because their sims log device DEBUG output. mag/imu/fss/css/sample never
log device values at INFO; their values live only in CCSDS DEVICE_TLM
packets that were never being captured.

**Three independent root causes** stacked together to produce the empty
panels:

1. **No `GENERIC_*_ENABLE_CC` was sent.** The mission RTSes (sc_rts001..037)
   only enable TORQUER, STAR_TRACKER, SAMPLE, and RW. MAG, IMU, FSS, CSS
   apps load and reply to HK requests with their counters, but their
   `ReportDeviceTelemetry()` early-exits because `DeviceEnabled !=
   GENERIC_*_DEVICE_ENABLED`, so `*_DEVICE_TLM_MID` is never published.

2. **No periodic FC=1 (REQ_DATA_TLM) on those apps.** SCH only sends
   `GENERIC_*_REQ_HK_TLM` (FC=0) for MAG/IMU/FSS/CSS/SAMPLE. FC=0 calls
   `ReportHousekeeping()` which publishes the HK_TLM_MID with counters
   only. FC=1 is required to publish the DEVICE_TLM_MID. Compare to ST,
   which has slot 39 in `sch_def_msgtbl.c` carrying FC=0x0100 to publish
   ST DEVICE_TLM and that is why st_q* worked from the start.

3. **god_view_capture had no decoder for the device payloads.** Even if
   DEVICE_TLM packets had been published, `_DECODE_BY_NAME` did not list
   any of MAG/IMU/FSS/CSS/SAMPLE/RW, so the decoded JSON in
   `tlm_hk_decoded.log` would not have had `mag_x`, `imu_acc_x`, etc.

**Fix** (all in `nos3/scripts/god_view_capture.py`):

- Added DEVICE_TLM decoders for `GENERIC_MAG_DEVICE_TLM_MID`,
  `GENERIC_IMU_DEVICE_TLM_MID`, `GENERIC_FSS_DEVICE_TLM_MID`,
  `GENERIC_CSS_DEVICE_TLM_MID`, `SAMPLE_DEVICE_TLM_MID`,
  `GENERIC_STAR_TRACKER_DEVICE_TLM_MID`, and HK decoders for
  `GENERIC_RW_APP_HK_TLM_MID`. Field offsets verified against the packed
  `Device_Data_tlm_t` structs in `components/<comp>/fsw/shared/*_device.h`.
  Field names match the existing TSVB visualisations exactly: `mag_x/y/z`,
  `imu_acc_x/y/z`, `imu_gyro_x/y/z`, `fss_alpha`, `fss_beta`, `st_q0..q3`,
  plus new `rw0_momentum`/`rw1_momentum`/`rw2_momentum`, `sample_x/y/z`,
  `css_v0..v5`.

- Added a `sensor_loop` thread that
  (a) sends GENERIC_*_ENABLE_CC to MAG, IMU, FSS, CSS, SAMPLE, THRUSTER
      once at startup (after an 8 s warm-up so cFE finishes app init), and
  (b) sends FC=1 (REQ_DATA_TLM) on each sensor's REQ_HK_MID every 2 s
      so the apps publish DEVICE_TLM packets that TO_LAB forwards back
      to god_view for decoding.

**Verification (2026-04-25 17:52, last 30 min window):**

| Field         | Docs | Source       |
|---------------|-----:|--------------|
| mag_x/y/z     |  280 | hk_decoded   |
| imu_acc_x     |  279 | hk_decoded   |
| imu_gyro_x    |  279 | hk_decoded   |
| fss_alpha     |  279 | hk_decoded   |
| fss_beta      |  279 | hk_decoded   |
| st_q0..q3     |  577 | hk_decoded   |
| sample_x      |  141 | hk_decoded   |
| css_v0        |  141 | hk_decoded   |
| rw0_momentum  |  138 | hk_decoded   |
| rw_momentum   |  ~1k | sim DEBUG    |

All six Sensor Ground Truth Overview TSVB panels now render time series.
Values vary with attitude (mag_x drifts 11k -> 6k -> -1.7k as the
spacecraft rotates in SAFE), confirming live wire-up to 42 dynamics.

**OBC App Error Counters panel** (`52ed72e0-270c-11f1-931f-8d88664861d1`,
panel `00000003-0000-...`) was patched in-place via the saved-objects API:
`sourceField` `CMDCOUNTER` -> `cmd_count`, `ERRCOUNTER` -> `cmd_err_count`,
panel query `cpu_monitor` -> `cmd_count: *`. Both fields populate from
hk_decoded and the panel now plots curves.

**Open**: SC RTS001 still does not enable MAG/IMU/FSS/CSS, so on a fresh
`make launch` the sensors stay dark for the first ~8 s until the
god_view_capture sensor_loop runs. A cleaner long-term fix is either to
add ENABLE commands to RTS001 or to extend `sch_def_msgtbl.c` with FC=1
slots for these apps so SCH itself drives DEVICE_TLM publication. Both
require an FSW rebuild.

## 2026-04-25 19:35 - Fix `t.find(...) is undefined` in lens.chunk.1.js

Root cause: two Lens panels I converted to `lnsMetric` in the previous
session (`nos3-std-mission-validation` panel `pnl-965a61de` "CI_LAB
uplink commands", and `52ed72e0-...` panel `00000004-...` "Slots
Skipped") had a new layer id in `datasourceStates.indexpattern.layers`
but no matching `indexpattern-datasource-layer-<lid>` entry in
`embeddableConfig.attributes.references`. Lens resolves a layer's index
pattern via `references.find(r => r.name === ...)`; when that returns
`undefined`, the next `.id` access throws.

Fix: appended the missing reference to each panel's
`embeddableConfig.attributes.references`, pointing at the same index
pattern already used by `indexpattern-datasource-current-indexpattern`
on that panel. Patched via Kibana saved-objects API.

Verification: re-ran the sweep across all 10 dashboards; zero panels
now have a layer without its corresponding reference.

User does NOT need to restart the sim; this was purely Kibana
saved-object state. A hard browser reload (Ctrl+Shift+R) on Mission
Validation should clear the cached Lens bundle state and the panels
will render.

## Verification addendum (2026-06-04, corrected downlink observable)

Reviewer point: the TT&C packets_downlinked is a fixed placeholder, so it is the
wrong gauge. Correct observable = TO_LAB's real output on UDP 5013, captured by
scripts/passive_listener.py into attack_logs/cfs_god_view.json (nos3-telemetry* index).
Measured live, equal 22s windows:
- full-rate (after SET_NOMINAL_TLM): 36 distinct downlinked msg_id, 418 pkts
- after SET_SAFE_TLM downgrade:      10 distinct downlinked msg_id, 113 pkts
Device/science MIDs (0x0871,0x0926,0x0950,0x0952,0x0993,...) drop out; cFE-core +
FSW HK beacon continues. ~73% throughput cut, nonzero (downgrade, not blackout).
SET_NOMINAL_TLM (CC=8) verified: "full-rate downlink restored; 57 streams subscribed".
Docs detection + Appendix A.4 corrected to use cfs_god_view.json / UDP 5013, with an
explicit note not to use the TT&C placeholder counter.
