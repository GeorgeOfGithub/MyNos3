# Generic component CMD/HK subscriptions default MsgLimit=4

**Status:** Resolved

**Symptom:** `Msg Limit Err, MsgId 0x1921, pipe FSS_CMD_PIPE` and `MsgId
0x192b, pipe MAG_CMD_PIPE` every few seconds during runs exercising the uplink
path; surplus commands dropped silently.

**Root cause:** generic_fss and generic_mag (and similar components) subscribed
via `CFE_SB_Subscribe` with no explicit MsgLimit, yielding
`CFE_PLATFORM_SB_DEFAULT_MSG_LIMIT = 4` per MID, while pipe depth is 32. SCH
publishes REQ_HK at 1 Hz and CI_LAB-forwarded uplink can burst CMD MIDs faster
than the main loop drains; even a 5-command burst overflows 4 slots.

**Fix:** Switch the affected apps to `CFE_SB_SubscribeEx` on both their CMD and
REQ_HK MIDs with `CFE_SB_DEFAULT_QOS` and `MsgLim = <APP>_PIPE_DEPTH` (32).
Mirrors the established pattern in `components/mgr/fsw/cfs/src/mgr_app.c`.

**Verification:** `evs_event_id: 17 AND evs_message: ("0x1921" OR "0x192b")`
returns 0 hits after a 5-minute soak including uplink bursts.
</content>
