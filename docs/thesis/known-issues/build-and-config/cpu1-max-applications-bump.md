# CFE_PLATFORM_ES_MAX_APPLICATIONS too low for Draco app count

**Status:** Resolved

**Symptom:** Draco mission configurations load more apps than the pre-Draco
limit allowed, risking app-load failures at the ES ceiling.

**Root cause:** `CFE_PLATFORM_ES_MAX_APPLICATIONS` was 32, below the expanded
mission app count under Draco.

**Fix:** Increased `CFE_PLATFORM_ES_MAX_APPLICATIONS` from 32 to 48 in
`nos3/cfg/nos3_defs/cpu1_platform_cfg.h`.

**Verification:** Full mission profile loads all component apps without
exceeding the ES application table.
</content>
