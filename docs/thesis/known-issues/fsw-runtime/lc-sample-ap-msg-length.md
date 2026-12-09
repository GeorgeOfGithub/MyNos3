# LC sample-AP wakeup truncated by SCH (Len=8, expected=16)

**Status:** Resolved

**Symptom:** Every sim second from first LC wakeup: `LC 42/4: Invalid AP sample
msg length: ID = 0x000018A6, CC = 0, Len = 8, Expected = 16`. LC loads but never
runs a successful sample (zero `LC_APSAMPLE_INF_EID` events; AP counters and
`CurrentLCState` never advance; downstream science-overfly tagging never fires).

**Root cause:** `nos3/cfg/nos3_defs/tables/sch_def_msgtbl.c:102` packs only the
8-byte CCSDS command header for the LC wakeup (length field `0x0001`). LC's
dispatcher (`fsw/apps/lc/fsw/src/lc_dispatch.c:112-123`) sets
`ExpectedLength = sizeof(LC_SampleAPCmd_t)` = 16 (header plus the 8-byte payload
StartIndex/EndIndex/UpdateAge/Padding, struct at
`fsw/apps/lc/config/default_lc_msgstruct.h:206-225`) and fires
`LC_APSAMPLE_LEN_ERR_EID` on mismatch. LC is the only stock SCH wakeup consumer
carrying a payload.

**Fix:** Edit `sch_def_msgtbl.c:102` so the LC wakeup packs a full 16-byte
`LC_SampleAPCmd_t`. CCSDS length field = bytes - 7 = 9. Payload Start=0,
End=0xFFFF, UpdateAge=1, Pad=0:
```c
{{CFE_MAKE_BIG16(LC_SAMPLE_AP_MID), CFE_MAKE_BIG16(0xC000), CFE_MAKE_BIG16(0x0009), CFE_MAKE_BIG16(0x0000),
  CFE_MAKE_BIG16(0x0000), CFE_MAKE_BIG16(0xFFFF), CFE_MAKE_BIG16(0x0001), CFE_MAKE_BIG16(0x0000)}},
```
LC clamps Start/End to the configured AP range, so 0xFFFF resolves to
`LC_MAX_ACTIONPOINTS - 1`.

**Verification:** After `make config && make fsw && make launch` (~30 s):
`LC_APSAMPLE_LEN_ERR` count 0, `LC 42/4` count 0, `LC 1003/3` growing. In Kibana
`evs_app_name:LC AND evs_event_id:1003` returns documents.
</content>
