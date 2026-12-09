# Piggyback PoC - run and observe

> For a full click-by-click operator walkthrough (COSMOS GUI launch, sending the
> commands by hand, finding the evidence in Kibana and building a dashboard,
> pcap capture + analysis, and saving/replaying the run) see
> `docs/security/poc-manual-runbook.md`. This file is the quick reference.


A covert opcode byte is piggybacked onto the unused tail of a legitimate CI_LAB
NOOP, sent manually from the COSMOS ground station, and read off the Software Bus
by the co-resident `noisy_app`, which then runs a selected scenario.

## What was changed

- `nos3/fsw/apps/noisy_app/` - empty skeleton + covert-opcode listener
  (subscribes to its own MID `0x18F2` and sniffs the carrier `CI_LAB_CMD_MID
  0x18E0`).
- `nos3/cfg/nos3_defs/targets.cmake`, `cpu1_cfe_es_startup.scr` - noisy_app made
  active (reversible block / `CFE_APP` row).
- `nos3/gsw/cosmos/config/targets/CI_DEBUG/cmd_tlm/PIGGYBACK_POC.txt` - the
  manual COSMOS command `CI_DEBUG CI_DEBUG_PIGGYBACK_NOOP_CC` with an `OPCODE`
  dropdown (DORMANT / EPS_SPOOF / SB_BURST).

## Opcode map (the piggybacked trailing byte)

| OPCODE | Scenario     | Effect |
|--------|--------------|--------|
| `0x00` | DORMANT      | nothing (stealth); also CLEARS a running EPS_OVERRIDE |
| `0x02` | EPS_SPOOF    | forge ONE `GENERIC_EPS_HK` (`0x091A`) with BatteryVoltage=10000 mV (< LC WP0 threshold 14800 -> can drive the SAFE-mode RTS) |
| `0x04` | SB_BURST     | 64-packet capped Software Bus burst (pool/pipe stress; not the legacy 32k storm) |
| `0x06` | EPS_OVERRIDE | PERSISTENT: subscribe to `0x091A` and shadow EVERY real EPS HK so the spoof always wins LC's sample (once AP0 is armed, forces SAFE and holds it). Send `0x00` to clear. See `docs/security/noisy_app-escalation-design.md` |
| `0x08` | SB_FLOOD     | DESTRUCTIVE: self-hosted SB pool lock (~15 max-size buffers parked unread) -> every app's TransmitMsg fails -> total blackout. Needs a sim restart. Gated research mode |
| `0x0A` | IMU_BIAS     | COVERT off-bus channel: drop `/ram/.imu_cal`; the backdoored generic_imu app latches it and biases its own gyro telemetry (no SB/EVS cause) |
| `0x0C` | GNSS_SPOOF   | PERSISTENT off-bus: TELEPORT the GNSS app's cached position to Null Island (0,0) via a direct cross-app memory write (dlopen(RTLD_NOLOAD)+dlsym, no Software Bus, SB_ACL blind). Send `0x00` to clear. See `docs/security/draco-linux-poc.md` |
| `0x0E` | GNSS_DRIFT   | PERSISTENT off-bus: same memory vector, orbit-plausible drift (genuine + growing offset, education-fast: 0.02 deg/s, capped 3.0 deg) - only a truth-vs-bus comparison catches it. Send `0x00` to clear. See `docs/security/gnss-mem-overwrite-analysis.md` |

## Build

```bash
cd nos3
make config && make fsw     # noisy_app must appear as CFE_APP in the build
grep noisy cfg/build/nos3_defs/cpu1_cfe_es_startup.scr   # expect CFE_APP, noisy_app
```

## Launch

```bash
cd nos3 && make launch
```

Confirm noisy_app loaded (EVS): `NOISY_APP: Initialized. CMD MID 0x18F2,
sniffing carrier 0x18E0.`

## Send from COSMOS (manual)

In the COSMOS Command Sender:
- Target `CI_DEBUG`, Command `CI_DEBUG_PIGGYBACK_NOOP_CC`.
- Set `OPCODE` to the scenario (start with `DORMANT`, then `EPS_SPOOF`, then `SB_BURST`).
- Send.

Or from a COSMOS script / ruby console:
```ruby
cmd("CI_DEBUG CI_DEBUG_PIGGYBACK_NOOP_CC with OPCODE 2")   # EPS_SPOOF
cmd("CI_DEBUG CI_DEBUG_PIGGYBACK_NOOP_CC with OPCODE 4")   # SB_BURST
```

Control / baseline (no piggyback, noisy_app stays silent):
```ruby
cmd("CI_DEBUG CI_DEBUG_NOOP_CC")
```

## Send headless (no COSMOS GUI)

`drive_poc.py` sends raw CCSDS straight to CI_LAB UDP 5012 (it also enables the
TO_LAB downlink first). Run it from the docker host (the nos3-sc01 gateway).
Modes:
```bash
python3 nos3/poc/piggyback_noisy/drive_poc.py            # full ladder (control, 0x02, 0x04)
python3 nos3/poc/piggyback_noisy/drive_poc.py override   # re-arm AP0 + persistent EPS override -> sustained SAFE
python3 nos3/poc/piggyback_noisy/drive_poc.py off        # clear the override (opcode 0x00)
python3 nos3/poc/piggyback_noisy/drive_poc.py spoof      # one-shot EPS_SPOOF (0x02)
python3 nos3/poc/piggyback_noisy/drive_poc.py burst      # one-shot SB_BURST (0x04)
python3 nos3/poc/piggyback_noisy/drive_poc.py flood      # DESTRUCTIVE: SB pool lock (0x08), needs restart
python3 nos3/poc/piggyback_noisy/drive_poc.py <FSW_IP> <DEST_IP> <mode>   # explicit endpoints
```
Note on EPS_SPOOF vs EPS_OVERRIDE: a single `0x02` spoof only logs `AP failed
while passive` once AP0 has latched (it fires the SAFE RTS once at cold start on
the real low battery). The `override` mode does the robust thing: it re-arms AP0
and engages opcode `0x06`, which shadows every real EPS HK so WP0 stays FAIL and
the SAFE RTS fires and holds - no rate-racing needed.

## Observe

- EVS (passive_listener + ELK system_log):
  - `NOISY_APP: piggyback opcode 0x02 on MID 0x18E0 ...`
  - `NOISY_APP: EPS HK SPOOF sent ...` or `NOISY_APP: SB BURST sent 64 packets ...`
  - CI_LAB length-error event (`Invalid msg length: ID = 0x18E0 ...`) + CI_LAB HK
    `CommandErrorCounter++` - the endpoint defense the sniffer bypasses.
- EPS_SPOOF: a `GENERIC_EPS_HK` record with BatteryVoltage 10000 in
  `omni_logs/tlm_hk_decoded.log` / ELK; if it crosses WP0, LC fires the SAFE RTS
  (LC/SC EVS).
- pcaps under `attack_logs/tcpdump/` contain the 9-byte piggyback datagram on 5012.

## KQL (Kibana, nos3-telemetry*)

```
message:"piggyback opcode"
message:"EPS HK SPOOF"
message:"Invalid msg length" and message:"0x18E0"
eps_battery_mv < 14800
```

## Revert to mission-truth

- Re-comment `noisy_app` in `targets.cmake`; set its `cpu1_cfe_es_startup.scr`
  row back to `OFF_APP`; delete `PIGGYBACK_POC.txt`. Rebuild. noisy_app is then
  absent and the PoC command is a no-op.
