# Draco-era cFE/OSAL API symbols absent from this cFE baseline

**Status:** Resolved (plus standing constraint)

**Symptom:** Build failures in heritage apps (MM, MD, CS) referencing APIs that
this cFE baseline does not provide: `OS_strnlen` undefined; message routing
failures from `TOPICID_TO_MIDV` use; `generate_configfile_set` unknown in CMake.

**Root cause:** This fork pins a specific cFE baseline rather than tracking
latest upstream cFS, so the available API surface differs from generic Draco
documentation in places. Several heritage apps were written against API surfaces
that differ from the baseline actually in use here.

**Fix:**
- Replace `OS_strnlen` with standard `strnlen` (MM app).
- Where the `TOPICID_TO_MIDV` macro caused routing failures in MD/MM, use the
  MID values matching the mission XML assignments.
- Port the CS app off the incompatible Draco-era API surface.
- Remove `generate_configfile_set` calls and use direct file references.

**Verification:** Affected apps build and route commands correctly; CS/MD/MM
load at startup.

**Constraint:** When porting or adding apps, check against an existing working
app in `fsw/apps/` (for example `sample_app`) for the correct API patterns. New
cFS apps should define MIDs in `fsw/inc/<app>_msgids.h` with hardcoded values,
use `CFE_EVS_SendEvent` (not printf) for logging, follow the
`fsw/src/<app>_app.c` + `fsw/inc/<app>_app.h` structure with unit-test stubs in
`unit-test/`, and follow the `sample_app` CMakeLists pattern (no
`generate_configfile_set`).
</content>
