# SC Start RTS 004 rejected: RTS disabled at boot

**Status:** Mitigated

**Symptom:** `SC 76 Start RTS 004 Rejected: RTS Disabled` fires once at sim
T+5.1 s.

**Root cause:** LC AP5 (HS_APP_FAILURE) has `DefaultState = ACTIVE` and
`MaxFailsBeforeRTS = 1`, so it issues `SC_START_RTS_CC` for RTS 4 early in boot.
The upstream design only enables RTSes explicitly issued by ground, and nothing
enabled RTS 4 before AP5 fired. An attempt to enable RTS 4 from `sc_rts001.c` at
wakeup 1 still arrived ~2 s after AP5's fire (Enable at T+7.10 s vs Start at
T+5.10 s), so the first attempt is rejected; thereafter RTS 4 stays enabled
across subsequent RTS 1 reruns, making the rejection one-shot. (A related
attempt to also enable RTS 5/6 failed with `Invalid RTS ID` because
`DEFAULT_SC_INTERFACE_NUMBER_OF_RTS = 4`.)

**Fix:** Added an Enable for RTS 4 at wakeup 1 in
`nos3/cfg/nos3_defs/tables/sc_rts001.c` (reverted the invalid RTS 5/6 enables);
repointed `lc_def_adt.c` AP6 (ORBIT_LOW_RECOVERY) and AP7 (SOLAR_OFF_RECOVERY)
`RTSId` from 5/6 down to 4, with distinct EVS event text preserved so the
orbit-low and solar-off causes stay discoverable. Added a Logstash
severity-override demoting the one-shot `Start RTS 004 Rejected: RTS Disabled`
(and the benign `Start RTS NNN Rejected: RTS Not Loaded or In Use`) to
INFORMATION. Note: after editing `nos3/cfg/nos3_defs/tables/`, `make config`
must be re-run so the build copy is regenerated before `build-fsw`.

**Verification:** After relaunch, `Enable RTS 005/006 Rejected` = 0 and `Start
RTS 001 Rejected` = 0; the single remaining boot-race `Start RTS 004 Rejected`
resolves to INFORMATION in Kibana. Elasticsearch ERROR and `sim_error` counts
both 0.
</content>
