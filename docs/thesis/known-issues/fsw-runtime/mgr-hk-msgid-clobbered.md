# MGR HK packets dropped: MsgId clobbered by RestoreHkFile

**Status:** Resolved

**Symptom:** Dashboard panels filtered on MGR HK (`type:hk_decoded AND
app:MGR`) returned no results. `cfs_evs.log` showed `CFE_SB 21: Send
Err:Invalid MsgId(0x0)in msg,App MGR` every HK tick, and MGR was absent from the
app aggregation (18 apps, no MGR).

**Root cause:** In `nos3/components/mgr/fsw/cfs/src/mgr_app.c` (`MGR_AppInit`),
`CFE_MSG_Init(... MGR_HK_TLM_MID ...)` was called BEFORE `MGR_RestoreHkFile()`,
despite a comment stating it should be after. `MGR_RestoreHkFile()` reads the
entire `MGR_Hk_tlm_t` (including the TlmHeader bytes) back from the persisted
file; when the persisted header bytes were zero, the just-initialized MsgId was
overwritten with 0x0000. CFE_SB then silently dropped the MGR HK packet, so MGR
data never reached TO_LAB, `god_view_capture.py`, or Elasticsearch.

**Fix:** Moved the `CFE_MSG_Init(... MGR_HK_TLM_MID ...)` call to AFTER
`MGR_RestoreHkFile()`, matching the author's documented intent, so init writes
the correct header on top of whatever the persisted file restored.

**Verification:** After `make fsw` + relaunch, `Invalid MsgId(0x0)in msg,App
MGR` count = 0; `"app": "MGR"` lines in `tlm_hk_decoded.log` = 472 and growing;
Elasticsearch `app.keyword:"MGR"` = 508 hits with `spacecraft_mode:3` and
`sci_pass_count:1` decoded as expected.
</content>
