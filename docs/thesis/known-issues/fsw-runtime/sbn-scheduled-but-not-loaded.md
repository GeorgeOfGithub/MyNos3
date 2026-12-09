# Scheduler table sends to SBN app that is not loaded

**Status:** Resolved

**Symptom:** Software Bus error events on every scheduler cycle from SCH
attempting to send `SBN_CMD_MID` to an app with no registered pipe; plus an
off-by-one scheduler message-table size error.

**Root cause:** SBN was removed from the default loaded app list in
`cpu1_cfe_es_startup.scr` for Draco, but its active entries remained in
`sch_def_msgtbl.c` and `sch_def_schtbl.c`. Additionally `sch_def_msgtbl.c` had
only entries 0-126 where the valid index range is 0-127 (128 entries), an
off-by-one.

**Fix:**
- `cfg/nos3_defs/tables/sch_def_msgtbl.c`: replace the active `SBN_CMD_MID`
  entry with `SCH_UNUSED_MID`; add a `TO_WAKEUP_MID` entry at the freed index;
  add the missing entry 127 (`SCH_UNUSED_MID`).
- `cfg/nos3_defs/tables/sch_def_schtbl.c`: disable the SBN HK request slot
  (`SCH_UNUSED`); correct the MD Wakeup slot offset from 4 to 3.
- `cfg/nos3_defs/cpu1_cfe_es_startup.scr`: separate always-loaded core apps from
  mission/component apps (including SBN) below the marker line, loaded only when
  configured via `make config`.
- `cfg/nos3_defs/tables/to_config.c`: uncomment `#include "hs_msgids.h"` /
  `#include "hk_msgids.h"` and add routing entries for `HS_HK_TLM_MID` and
  `HK_COMBINED_PKT1_MID` (previously unrouted).

**Verification:** No Software Bus errors targeting `SBN_CMD_MID` on scheduler
cycles; HS/HK telemetry routed.
</content>
