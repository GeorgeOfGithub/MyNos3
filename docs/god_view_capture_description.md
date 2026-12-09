# NOS3 Bus Capture Dataset README

## Purpose
A recording of the **operator-visible downlink telemetry** produced by a single
NOS3 (Draco fork) simulation run, intended for anomaly-analysis research and
cross-institute collaboration (DTU + DIPS).

> Mental model: imagine the satellite as a busy school. Every classroom (a cFS
> "app") drops notes into a shared hallway (the Software Bus). One teacher
> called `TO_LAB` picks up only the notes the ground is allowed to read and
> pushes them through a wall slot (a UDP socket). This dataset is what came
> out of that slot, plus a decoded summary and a raw wire recording.

## What changed (2026-05): passive stack replaces god_view_capture.py
The capture is now **passive**. The old `god_view_capture.py` actively injected
commands into the running FSW (it enabled TO_LAB output, enabled sensors, and
polled them every 2 s), so the spacecraft behaved differently than it would on
its own. That behaviour is **deprecated**. The new stack observes only:

| Component | Role | Active? |
|---|---|---|
| `nos3/scripts/passive_listener.py` | Binds UDP 5013, decodes the TO_LAB downlink, writes `cfs_god_view.json` + `tlm_hk_decoded.log`, mirrors to COSMOS. | Passive. Injects nothing. |
| `nos3/scripts/start_tcpdump_sidecar.sh` | tcpdump container sharing the FSW network namespace; captures UDP 5012 (commands) and 5013 (telemetry) to `attack_logs/tcpdump/*.pcap`. | Passive (wire capture). |
| COSMOS `to_enable_task.rb` (GS background task) | Owns the single TO_LAB output-enable: points TO_LAB at the listener at startup, re-asserts low-rate. | The GS is the legitimate destination owner; this is mission behaviour, not logger behaviour. |
| `sc_rts001.c` boot RTS | Enables MAG/IMU/FSS/CSS at power-on so device telemetry flows continuously. SCH slots 41-44 then drive REQ_DATA at 1 Hz. | FSW table, runs on the spacecraft. |

> Analogy: instead of a kid under the wall slot shouting instructions into the
> classrooms, the ground station (where it belongs) tells the school where to
> mail its reports, the school's own schedule turns the instruments on, and we
> simply (a) read what comes out of the slot and (b) tape-record the wire.

To run the **legacy** active logger for comparison, launch with
`make launch NOS3_LEGACY_LOGGER=1` (starts `god_view_capture.py` and skips the
passive stack).

## Two complementary views
- **View A - Ground-station truth (the wire).** `attack_logs/tcpdump/*.pcap`
  is a byte-for-byte recording of UDP 5012 and 5013 on the FSW interfaces. It is
  independent of who currently owns the TO_LAB destination, so it survives a
  real ground station stealing it. UDP 5012 carries the **command side** (what
  the ground uplinks into CI_LAB); UDP 5013 carries the downlink.
- **View B - decoded telemetry.** `attack_logs/cfs_god_view.json` (every
  downlinked CCSDS packet, header level) and `omni_logs/tlm_hk_decoded.log`
  (payload-decoded HK/DEVICE records for known MIDs).

For SB-internal command traffic that never crosses the wire there is no fat
all-subscriber app (deliberately, so it cannot become a DoS weak point). The
command side is observed via the 5012 pcap. If decoded command MIDs are ever
needed in ELK, widen `cfg/nos3_defs/tables/to_lab_sub.c` to subscribe to them
(off by default).

## Capture Session
- Date: <FILL IN>
- Runtime: `FSW_RUNTIME=linux`
- Spacecraft profile (`<sc-1-cfg>` in `cfg/nos3-mission.xml`): **<FILL IN>**
- Git SHA at capture time: **<FILL IN: `git rev-parse HEAD` at session start>**

## Files
| Path | Contents |
|---|---|
| `attack_logs/cfs_god_view.json` | Newline-delimited JSON. One line per CCSDS packet observed on UDP 5013. CCSDS primary-header fields + `host_timestamp`/`timestamp` + `sc_timestamp` (TLM only). |
| `omni_logs/tlm_hk_decoded.log` | Newline-delimited JSON. Subset of packets matching the hand-mapped MIDs in `passive_listener.py:_DECODE_BY_NAME` (~25 MIDs). Payload fields `struct.unpack`ed at fixed offsets after the 16-byte `CFE_MSG_TelemetryHeader_t`. NaN/Inf scrubbed to `null`. Includes `sc_timestamp`. |
| `attack_logs/tcpdump/sc01_5012_*.pcap` | Raw wire capture of commands into CI_LAB (View A, command side). Size-rotated. |
| `attack_logs/tcpdump/sc01_5013_*.pcap` | Raw wire capture of the TO_LAB downlink (View A, downlink). Size-rotated. |
| `omni_logs/passive_listener.log` | The listener's own stdout/stderr (startup diagnostics, mirror targets). |
| `cfg/build/mid_registry.json` | Symbolic-to-numeric MID map, produced by `scripts/mid/gen_mid_registry.py` during `make config`. **Must be paired with this capture**: regenerating it after a topic-ID header change will break decoding. |

## Schema: `cfs_god_view.json`
Each line is one CCSDS packet that arrived on UDP 5013:

| Field | Source | Notes |
|---|---|---|
| `msg_id` | CCSDS stream_id, hex (e.g. `"0x0871"`) | Resolve via `mid_registry.json` to get the symbolic name. |
| `apid`   | `stream_id & 0x07FF` | Lower 11 bits of stream_id. |
| `pkt_type` | `(stream_id >> 12) & 0x01` | `"TLM"` (0) or `"CMD"` (1). Effectively always `"TLM"` on 5013 - see "Scope". |
| `sequence` | `seq_ctrl & 0x3FFF` | 14-bit per-MID counter, wraps. Use deltas to detect packet loss. |
| `length` | `data_length + 7` | CCSDS-advertised **total** packet length, **not** UDP bytes received. |
| `host_timestamp` | `time.time()` on the host running the listener | **Host wall clock**, when this host received the packet. |
| `timestamp` | identical to `host_timestamp` | Kept for backward compatibility with the existing Logstash pipeline and Kibana dashboards. Prefer `host_timestamp` going forward. |
| `sc_timestamp` | cFE telemetry secondary header (TLM packets) | **Spacecraft time** as a Unix epoch float. Decoded from 4-byte seconds (packet offset 6-9) + 2-byte subseconds (offset 10-11), big-endian. The raw header counts Mission Elapsed Time (MET) from the J2000 epoch (`CFE_MISSION_TIME_EPOCH_YEAR=2000`), which under the fake-tone sim clock would land in the year 2000. `passive_listener.py` **rebases** it so the first TLM packet of the run anchors to the host's current wall-clock time (UTC epoch); later packets advance by the spacecraft's own elapsed time from that anchor. The stored value is thus a true UTC epoch starting at the current date/time, preserving SC-relative timing (MET drift, gaps). Absent on CMD packets. |
| `function_code` | byte 6, **CMD packets only** | Absent for TLM. |

In Elasticsearch, `sc_timestamp` is parsed by a Logstash `date` filter into a
real `date` field (target = `sc_timestamp`), while `@timestamp` stays Logstash
ingest time so replay-as-fresh-stream and existing time-range panels keep
working. All three time fields (`@timestamp`, `host_timestamp`/`timestamp`, and
the rebased `sc_timestamp`) therefore start at the current run date/time, not
J2000. Kibana renders every date axis in Danish local time (CET/CEST): the
`dateFormat:tz = Europe/Copenhagen` advanced setting is applied automatically
by `elk/refresh_index_pattern_fields.py` on each launch. The stored epochs stay
true UTC; only the display is localised (override with `NOS3_KIBANA_TZ`).

## Schema: `tlm_hk_decoded.log`
Each line is a decoded record of the form:

```json
{ "type": "hk_decoded", "app": "<short name>", "subsystem": "<group>",
  "msg_id": "0x....", "timestamp": ..., "host_timestamp": ...,
  "sc_timestamp": ..., "sequence": ...,
  "<payload fields per app>": ... }
```

Examples of decoded numeric fields:
- EPS: `battery_mv`, `solar_array_mv`
- GNSS: `gnss_lat`, `gnss_lon`, `in_denmark_box`, `in_science_mode`, `last_ping_seq`, `last_ping_time`, `ping_count`
- RW: `rw0_momentum`, `rw1_momentum`, `rw2_momentum` (doubles), plus per-wheel counters
- IMU: `imu_acc_{x,y,z}`, `imu_gyro_{x,y,z}` (float)
- MAG: `mag_x`, `mag_y`, `mag_z` (int32)
- FSS / CSS / SAMPLE / ST: as defined in the decode table
- HS: `cpu_avg_pct`, `cpu_peak_pct` (UtilCpuAvg/Peak, already divided by 100)
- MGR: `spacecraft_mode`, `sci_pass_count`

Any MID not in the decode table appears in `cfs_god_view.json` with header
fields only.

## Scope and Limitations

### What this dataset IS
A faithful record of every CCSDS packet that TO_LAB forwarded during the
session (View B), plus the raw wire (View A). Because the logger no longer
injects anything, the **device-telemetry cadence now reflects the FSW's own
behaviour** (boot RTS enables + SCH 1 Hz REQ_DATA), not a polling artefact.

### What this dataset is NOT
- **Not a full Software Bus trace.** SB-internal events (subscribe/unsubscribe,
  MsgLimit drops, pipe overflows) are invisible except where apps emit
  `CFE_EVS_LONG_EVENT_MSG_MID` event messages. There is intentionally no
  all-subscriber FSW app.
- **Command side is wire-only.** Uplinked commands appear in the UDP 5012
  pcap (View A). They are *structurally absent* from `cfs_god_view.json`
  because TO_LAB only forwards TLM-class MIDs (bit 12 = 0). SB-internal
  app-to-app commands that never cross the wire are not captured.

> Analogy: View B is the microphone at the mail slot; View A is also a tape of
> the wires at both the inbound mailbox (5012) and the outbound slot (5013).
> Conversations strictly inside the building (internal SB messages) are still
> not recorded.

## Mission-truth vs continuous-telemetry (boot RTS)
By default `sc_rts001.c` enables MAG/IMU/FSS/CSS at boot so panels populate
from power-on. To switch to **mission-truth** (sensors enabled only during a
science overpass, via `sc_rts031.c`), delete the clearly-commented
`DTU CONTINUOUS-TELEMETRY` block in `sc_rts001.c` (struct members, initializers,
and the four `generic_*_msg(ids).h` includes) and rebuild. THRUSTER is never
enabled here (disabled in `sc-mission-config.xml`).

## Generic-component MID architecture (reference)
Each "generic" NOS3 component has four MIDs, paired by topic:

| Role | MID | CCSDS class |
|---|---|---|
| Receive | `<APP>_CMD_MID` (NOOP=0, RESET=1, ENABLE=2, DISABLE=3, CONFIG=4) | CMD (bit 12 = 1, base `0x1800`) |
| Receive | `<APP>_REQ_HK_MID` (REQ_HK=0, REQ_DATA=1) | CMD |
| Send | `<APP>_HK_TLM_MID` (housekeeping payload) | TLM (bit 12 = 0, base `0x0800`) |
| Send | `<APP>_DEVICE_TLM_MID` (sensor payload) | TLM |

A handful of apps deviate: RW uses `GENERIC_RW_APP_CMD_MID`; GNSS adds
`GENERIC_GNSS_SAT_HELLO_TLM_MID` for the ground-station beacon; ADCS publishes
several controller-pipeline TLM MIDs. TO_LAB subscribes to TLM-class MIDs only.

## Decoder requirements
1. `cfg/build/mid_registry.json` from the **same source tree** as the capture.
2. The decode-offset table from `passive_listener.py:_DECODE_BY_NAME`.
3. The CCSDS parser from `passive_listener.py:parse_primary_header` (6-byte
   big-endian stream_id/seq_ctrl/data_length) and `decode_sc_time` for the
   secondary-header spacecraft time.

MIDs are derived as `base_mask | topic_id`; a topic-ID edit shifts the MID, so
the registry pairs one-to-one with the source tree at capture time.

## Known caveats for downstream consumers
1. **Append-mode output.** `cfs_god_view.json` / `tlm_hk_decoded.log` are opened
   `"a"`; `make launch` truncates them at start, so the head reflects this run.
2. **UDP loss is silent on 5013.** Compare per-MID `sequence` deltas; the pcap
   (View A) is the cross-check.
3. **Cosmos mirror.** The listener mirrors every datagram to `127.0.0.1:5113`
   (`NOS3_TLM_MIRROR_DEST`, disable with `off`) so the COSMOS DEBUG interface
   and the GNSS GS Responder still see SAT_HELLO. An optional second downstream
   is configurable via `NOS3_TLM_MIRROR_EXTRA="host:port"`. Neither affects file
   contents.
4. **pcap rotation.** Files rotate by size (`-C`/`-W`), not time; older segments
   are recycled. Tune via `TCPDUMP_ROTATE_MB` / `TCPDUMP_KEEP_FILES`.
5. **`length` is advertised, not measured.**

## Recommended Use
- Decoded model input: `attack_logs/cfs_god_view.json` + `omni_logs/tlm_hk_decoded.log`
- Wire / command-side truth: `attack_logs/tcpdump/*.pcap`
- MID resolution: `cfg/build/mid_registry.json` (this snapshot only)
- Session diagnostics: `omni_logs/passive_listener.log`
