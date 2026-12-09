# Hard comms blackout reworked to realistic SAFE-mode telemetry downgrade

**Status:** Resolved

**Symptom:** The DTU SAFE-mode response made the vehicle uncommandable: a hard
comms blackout disabled the command receiver (CI_LAB uplink) and stopped all
downlink (TO_LAB output), which does not match real spacecraft behavior.

**Root cause:** The DTU fork had added `CI_LAB_DISABLE_UPLINK_CC`
(UplinkEnabled/UplinkDropped globals, a ReadUpLink drop gate) and a `TO_LAB
OUTPUT_DISABLE_CC` blackout path, and `sc_rts004.c` issued those on SAFE entry,
taking the whole link down.

**Fix:** Removed the hard-blackout code: deleted `CI_LAB_DISABLE_UPLINK_CC`
(globals, handler, ReadUpLink drop gate, msg/event defs) so the command receiver
is never deliberately disabled, and removed the `TO_LAB OUTPUT_DISABLE_CC`
blackout path. Added a realistic downgrade instead: `TO_LAB_SET_SAFE_TLM_CC`
keeps only the leading housekeeping streams and drops high-rate device/science
telemetry; `TO_LAB_SET_NOMINAL_TLM_CC` re-subscribes the full table.
`to_lab_sub.c` was reordered so the leading contiguous block is every
`*_HK_TLM_MID` (cFE-core + all FSW app + all subsystem HK) plus the IMU device
stream (0x0926), and `TO_LAB_SAFE_BEACON_COUNT` was set to 34. `sc_rts004.c` now
issues `SET_SAFE_TLM` at wakeup 2 instead of the disable commands. (Not
load-bearing; revertible.)

**Verification:** Live run: an EPS-spoof override tripped `Batt volt critical:
SAFE : AP = 0 ... RTS = 4`, RTS 4 logged "TO: SAFE-mode downlink downgrade
engaged; 34 housekeeping streams kept", `link_state` stayed ACQUIRED, and a
clean NOOP after the trip returned "CI: NOOP command" (uplink alive). The SAFE
beacon window contained EPS/MGR/HS/IMU HK while GNSS device and ADCS DI streams
were absent; distinct downlinked MIDs dropped 36 -> 29 and packets/22s
418 -> 188; `SET_NOMINAL_TLM` restored 57 streams. Caveat: TT&C sim throughput
is a fixed placeholder, so `packets_downlinked` does not reflect the
subscription cut (the downgrade is evidenced by the TO_LAB EVS event and the
reduced forwarded MID set).
</content>
