# MGR app init stall (bogus tick) + MGR_CMD_PIPE overflow

**Status:** Resolved

**Symptom:** `Msg Limit Err, MsgId 0x18f9, pipe MGR_CMD_PIPE, sender SCH` once
per sim-second from ~T+8 s, never clearing. MGR is effectively dead: only
"Loading file: /cf/mgr.so" and "Restore Hk Packet error: Anomalous reboot,
returning to SAFE MODE" appear; no "MGR App Initialized" (`mgr_app.c:168`); no
HK on MID `0x08F8`.

**Root cause:** Two stacked problems:
1. `MGR_RestoreHkFile()` (`mgr_app.c:534-590`) calls `OS_GetLocalTime` /
   `OS_SetLocalTime` unconditionally. During the bogus NOS Engine startup tick
   window (see [NOS Engine bogus startup tick](nos-engine-bogus-startup-tick.md)),
   `OS_GetLocalTime` returns a huge value; folding it plus the suspect persisted
   `TimeTics` into `OS_SetLocalTime` poisons OSAL time and the init task never
   returns, so `MGR_AppInit` never reaches the startup event and the main loop
   never starts.
2. MGR subscribes to `MGR_CMD_MID` and `MGR_REQ_HK_MID` via plain
   `CFE_SB_Subscribe` (`mgr_app.c:124`, `:135`), defaulting MsgLimit to
   `CFE_PLATFORM_SB_DEFAULT_MSG_LIMIT = 4` while pipe depth is 32. With the main
   loop dead, SCH's 1 Hz HK request fills the 4 slots within 4 s and overflows
   every cycle.

**Fix (two edits in `components/mgr/fsw/cfs/src/mgr_app.c`):**
- On the anomalous-reboot branch zero `TimeTics`, then guard the OS clock
  round-trip so it is skipped entirely when both
  `MGR_CFG_REBOOT_TIME_TIC_OFFSET` and `TimeTics` are 0, avoiding feeding a
  bogus tick into `OS_SetLocalTime`.
- Replace both `CFE_SB_Subscribe` calls with
  `CFE_SB_SubscribeEx(..., CFE_SB_DEFAULT_QOS, MGR_PIPE_DEPTH)` (MsgLimit 32).

Related: `MGR_RestoreHkFile()` also wrote `HkTelemetryPkt` to the persistence
file before calling `CFE_MSG_Init()` and setting `SpacecraftMode`, writing an
uninitialized struct on first boot. Fix: move `CFE_MSG_Init()` and
`SpacecraftMode` init before the file open/write. (See also
[MGR HK MsgId clobbered by RestoreHkFile](mgr-hk-msgid-clobbered.md).)

**Verification:** After `make fsw` and relaunch (~30 s): `Msg Limit
Err,MsgId 0x18f9` count 0, "MGR App Initialized" present (~T+1.64 s), 76 HK
packets on `0x08F8` within 90 s, `MGR: TimeTics` prints at 1 Hz.
</content>
