# TO_LAB / TO pipe msg-limit floods (god_view spawns, ALLSUBS)

**Status:** Resolved

**Symptom:**
- `Msg Limit Err, MsgId 0x18e8, pipe TO_LAB_CMD_PIPE, sender CI_LAB_APP` every
  2-22 s; `cfs_god_view.json` and `tlm_hk_decoded.log` stay 0 bytes; no HK/HS in
  Kibana.
- `Msg Limit Err, MsgId 0x80d, pipe TO_TLM_PIPE_0, sender CFE_SB` during the
  first ~30 s.

**Root cause:**
- 0x18e8 (`TO_LAB_OUTPUT_ENABLE_CC`): `make launch` spawns host-side
  `scripts/god_view_capture.py`, and `make stop` only `docker stop`s containers,
  never `pkill`s the capture scripts. After a few cycles, 2-3 concurrent
  god_view instances each resend the enable command every 30 s, overflowing the
  modest-limit `TO_LAB_CMD_PIPE`; TO_LAB may never latch a destination IP.
- 0x80d (`CFE_SB_ALLSUBS_TLM_MID`): `to_config.c` subscribes to it (and
  `CFE_SB_ONESUB_TLM_MID`) with MsgLimit=1; the startup `CFE_SB_Subscribe` burst
  (with SBN republishing ALLSUBS reports) overflows the single slot.

**Fix:**
- `nos3/Makefile`: add `pkill -f god_view_capture.py` (and the other capture
  scripts: `cfs_evs_capture.sh`, `sim_logs_capture.sh`, `cpu_monitor.sh`) to
  both the `stop` and `launch` targets. Add `flush=True` to the startup `print`
  calls in `god_view_capture.py` so its log is not block-buffered.
  (`god_view_capture.py` also holds an fcntl singleton lock on
  `/tmp/nos3_god_view.lock`.)
- `nos3/cfg/nos3_defs/tables/to_config.c`: raise MsgLimit for
  `CFE_SB_ALLSUBS_TLM_MID` and `CFE_SB_ONESUB_TLM_MID` from 1 to 64 (requires
  FSW rebuild to regenerate `to_config.tbl`).

**Verification:** `ps aux | grep -c god_view_capture.py` = 2 (process + grep);
`Msg Limit Err,MsgId 0x18e8` and `0x80d` counts 0; `cfs_god_view.json` grows.
</content>
