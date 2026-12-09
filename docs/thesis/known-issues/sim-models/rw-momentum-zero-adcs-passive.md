# Reaction wheel momentum stuck at zero (ADCS never left PASSIVE mode)

**Status:** Resolved

**Symptom:** `rw_momentum` (RW HK `CURRENT_MOMENTUM`) read 0.000000 in every
reaction wheel log line across a 41-minute run, despite the 42 -> sim -> FSW
chain being alive.

**Root cause:** `Generic_ADCS_AppData.GNCPacket.Payload.Mode` was
zero-initialized by cFE to PASSIVE_MODE (0). PASSIVE hardcodes `Tcmd[i] = 0.0`
in `generic_adcs_adac.c:84-107`, so `send_rw_commands()` always saw
`torque == CurrentRw[i] == 0` and never transmitted SET_TORQUE. Nothing ever
commanded ADCS out of PASSIVE; MGR had no reference to ADCS and never drove its
mode.

**Fix:** Added an autonomous ADCS-mode sequencer to MGR (`mgr_app.c` /
`mgr_app.h`): `MGR_AppInit` broadcasts `ENABLE_CC` (FC=2) to the DI sensor
command MIDs (MAG, IMU, CSS, FSS, TORQUER, NOVATEL) then commands
`GENERIC_ADCS_SET_MODE_CC` with `BDOT_MODE` to start detumble at boot. A new
`MGR_DriveAdcsForCurrentMode()` runs at 1 Hz from `MGR_ReportHousekeeping`:
SAFE/SAFE_REBOOT -> SUNSAFE_MODE (hmgmt OFF), SCIENCE/SCIENCE_REBOOT ->
INERTIAL_MODE (hmgmt ON), tracking `LastAdcsModeCommanded`/`LastAdcsHmgmtCommanded`
(sentinel `0xFF`) to avoid republishing every tick. Added MGR event IDs 50/51 in
`mgr_events.h` and ADCS include paths in MGR's `CMakeLists.txt`; sensor MIDs and
`ENABLE_CC=2` are baked as `#define`s in `mgr_app.c`.

**Verification:** After rebuild/launch, MGR commanded ADCS BDOT at T+2.29 s then
SUNSAFE/INERTIAL on mode changes; `SET_TORQUE` counts went from 0/0/0 to
317/224/209 across rw0/1/2, and `CURRENT_MOMENTUM` climbed (for example 0.001564
on RW0, integrating under INERTIAL + HMGMT_ON).
</content>
