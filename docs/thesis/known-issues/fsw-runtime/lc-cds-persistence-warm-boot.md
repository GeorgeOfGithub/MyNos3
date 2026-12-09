# LC CDS persistence enabled; verification blocked by warm-boot stall

**Status:** Mitigated

**Symptom:** Goal was to make an LC AP0 PASSIVE latch survive an operator
recovery reboot via the Critical Data Store. The LC_CDS_RESTORED event and
post-reset AP0=PASSIVE state could not be observed live because the in-place cFS
warm boot stalls after a commanded processor reset.

**Root cause:** LC's `LC_SAVE_TO_CDS` build flag was OFF (upstream default), so
LC state did not persist across a processor reset. Separately, the test harness
cannot complete an in-place warm boot: after a commanded `CFE_ES_RESTART_CC`
(RestartType=1 PROCESSOR), cFE respawns and runs `CFE_ES_CDSEarlyInit`, but
stalls at `CFE_*_EarlyInit` because the NOS Engine time/bus link does not
re-establish after a processor reset while the sim bus stays up (`NosEngine.Common
... failed to route confirmed message`). This is a harness limitation, not a
defect in the CDS change.

**Fix:** Enabled `LC_SAVE_TO_CDS` in `fsw/apps/lc/fsw/inc/lc_internal_cfg.h`
with `LC_STATE_WHEN_CDS_RESTORED = LC_STATE_FROM_CDS`, so LC persists
WRT/ART/AppData across a processor reset (bounded by
`CFE_PLATFORM_ES_MAX_PROCESSOR_RESETS=2`; a power-on reset wipes CDS). Added an
`lc_cds_restored` tag in `nos3/elk/logstash.conf` matching the LC EVS "Previous
state restored from Critical Data Store" event. (Revert by re-commenting the
`LC_SAVE_TO_CDS` block.)

**Verification:** CDS persistence is confirmed active: cold boot logs "Default
state loaded and written to CDS" (event 22) instead of "CDS disabled" (event 23),
and the commanded processor reset executed and ran `CFE_ES_CDSEarlyInit`. The
post-reset LC_CDS_RESTORED event remains unverified pending a
NOS-Engine-preserving restart or a mocked-bus cFS unit test (the warm-boot stall
is the harness limitation above).
</content>
