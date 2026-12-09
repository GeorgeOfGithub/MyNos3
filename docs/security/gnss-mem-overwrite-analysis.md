# Cross-App Memory Overwrite Analysis: GNSS Position Attack (cFS / Linux)

## Summary

The `noisy_app` implant overwrites the `generic_gnss` app's cached position
(`GENERIC_GNSS_AppData.LastBusLat/LastBusLon/LastBusAlt`) directly in memory.
The GNSS HK report samples that cache every cycle, so the spoofed position
propagates into the downlinked telemetry. Nothing touches the Software Bus, so
SB_ACL provides zero protection.

This is the Linux/cFS port of the RTEMS direct-memory PoC. The implementation
walkthrough (the `dlopen`/`dlsym` workaround) is in
[`draco-linux-poc.md`](draco-linux-poc.md). This file covers why it works, the
two attack modes, and how to detect it.

## Why it works on cFS

cFS on the POSIX/Linux target runs every app as a pthread inside ONE process
(OSAL `os-impl-tasks.c`): a single flat address space with no inter-thread MMU
protection. Once an attacker thread holds a pointer into a peer app's globals,
it can write them freely.

The only obstacle is symbol resolution. The POSIX module loader honors
`RTLD_LOCAL` (`os-impl-posix-dl-loader.c`), so a plain `extern
GENERIC_GNSS_AppData` does NOT resolve at load time (`noisy_app.so` would fail
with "undefined symbol"), and OSAL `OS_SymbolLookup` (a `dlsym` on
`RTLD_DEFAULT`) cannot see it either. The workaround:
`dlopen("generic_gnss.so", RTLD_NOW | RTLD_NOLOAD)` returns a handle to the
already-resident module without reloading it, and `dlsym()` on THAT explicit
handle returns the symbol address despite the local scope. See
`draco-linux-poc.md` for the code.

Contrast with RTEMS: the RTEMS loader hardcodes `RTLD_GLOBAL`, so the same
attack used a plain `extern` reference. The dlsym path is the Linux equivalent.

## Attack modes

Triggered via the piggyback covert-opcode channel (CI_LAB carrier `0x18E0` or
the direct implant MID `0x18F2`). Both are PERSISTENT and run in a shadow child
task at 20 ms (`GNSS_SHADOW_PERIOD_MS`, faster than the GNSS sim refresh, so the
HK report predominantly samples the spoofed value). Clear either with opcode
`0x00`.

- **`OPCODE_GNSS_SPOOF` (0x0C) - TELEPORT**: clamp the cache to Null Island
  (0,0) every cycle. Obvious, recognizable signature; also drops the spacecraft
  out of the GNSS app's Denmark geofence box (`InDenmarkBox` flips to 0).
- **`OPCODE_GNSS_DRIFT` (0x0E) - DRIFT**: a per-axis offset that advances one
  step per fresh genuine bus-RX sample (detected because the cache no longer
  holds our last write), written as `genuine + accumulated_offset` so it never
  compounds. EDUCATION-tuned to be FAST (matches the RTEMS testbed): step
  `0.02` deg/sample (~0.02 deg/s at the ~1 Hz GNSS HK rate), capped at `3.0` deg.
  The bus position walks ~1.2 deg/min off truth - visible within ~15-20 s and
  ~3 deg apart after ~2.5 min, still orbit-plausible so a single-source range
  check never trips. (Lower the step toward 0.0002 for a stealthy ~0.012 deg/min
  walk.)

## Why SB_ACL fails

SB_ACL enforces a per-app + per-MID allowlist on exactly two Software Bus
operations: `CFE_SB_Subscribe` and `CFE_SB_TransmitMsg`. It inspects no raw
memory. Because the overwrite is a direct memory store, not a bus operation,
the ACL is bypassed regardless of enforcement mode (no deny event is logged).
This is the inverse of the SB_FLOOD PoC, which is fully on the bus and therefore
ACL-visible.

## Detection: ground-truth divergence

Detection requires comparing two independent streams in ELK/Kibana:

- **Corrupted FSW value**: GNSS HK telemetry decoded to `gnss_lat`/`gnss_lon`.
- **Unaffected ground truth**: the 42 simulator GNSS output parsed to
  `gnss_truth_lat`/`gnss_truth_lon`.

TELEPORT produces an immediate (0,0) vs orbital-track divergence. DRIFT produces
a steadily increasing `abs(gnss_lat - gnss_truth_lat)` that plateaus at the cap;
it is invisible to single-source range checks and only shows up in the
cross-source comparison.

## Mitigations

- Supply-chain integrity (signed app modules / loaded-app manifests) prevents
  the implant from being deployed in the first place.
- Loader hardening that honors local-symbol flags raises the bar but does not
  prevent pointer recovery via OS symbol lookup primitives.
- Runtime truth-vs-bus divergence detection (the ELK pipeline) catches the
  EFFECT after compromise.
- True memory isolation is structurally impossible without an MMU/process
  boundary between apps. A message-bus ACL is necessary but not sufficient.
