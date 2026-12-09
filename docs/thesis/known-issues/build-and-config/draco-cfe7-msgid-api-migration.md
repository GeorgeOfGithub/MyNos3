# Draco / cFE 7.0.0 message-ID API migration

**Status:** Resolved

**Symptom:** After the cFS Draco (cFE 7.0.0) bump, all 16 NOS3 component
`*_msgids.h` files failed to compile. Raw CCSDS hex literals (`0x18XX` commands,
`0x08XX` telemetry) could no longer be implicitly converted to the now-opaque
`CFE_SB_MsgId_t` type, producing implicit integer-to-struct conversion errors
under strict C99/C11, plus silent runtime MID-comparison mismatches when type
widths changed across platforms.

**Root cause:** The Draco MID API refactor replaced direct integer MIDs with a
topic-ID-to-MID indirection (`CFE_PLATFORM_*_TOPICID_TO_MIDV()`); the legacy
raw-hex `#define` pattern is no longer valid.

**Fix:** Split each component's single `*_msgids.h` into three files:
- `*_topicids.h` - integer topic-ID constants (`DEFAULT_COMPONENT_CMD_TOPICID`, etc.)
- `*_msgid_values.h` - computes MIDs via `CFE_PLATFORM_*_TOPICID_TO_MIDV()`,
  includes the mapping header
- `*_msgids.h` (updated) - includes `*_msgid_values.h`, exposes only the final
  `COMPONENT_CMD_MID` / `COMPONENT_HK_TLM_MID` symbols

Added two mission-wide infrastructure headers:
- `nos3/cfg/nos3_defs/cfe_msgid_api.h` - wraps the Draco core
  `cfe_core_api_msgid_mapping.h`, providing the standard 0x0800/0x1800-base
  macros for heritage apps.
- `nos3/cfg/nos3_defs/nos3_component_msgid_mapping.h` - defines NOS3 0x0900-base
  TLM / 0x1900-base CMD variants for generic sensor/actuator components.

Generic components (0x1900/0x0900 base): generic_adcs, generic_css, generic_eps,
generic_fss, generic_imu, generic_mag, generic_radio, generic_reaction_wheel,
generic_star_tracker, generic_torquer. Heritage base (0x1800/0x0800): arducam
(cam), generic_thruster, mgr, novatel_oem615, sample, syn.

Supporting build changes: `cpu1_platform_cfg.h` adds
`#include "nos3_component_msgid_mapping.h"`; `targets.cmake` adds `nos3_defs` to
`APPLICATION_PLATFORM_INC_LIST`; `arch_build_custom.cmake` adds
`include_directories(${MISSION_DEFS})` so every cFS app inherits the `nos3_defs/`
path. noisy_app needed an explicit `nos3_defs/` include path in its CMakeLists.

**Verification:** `make config && make fsw` compiles all 16 components cleanly
with no integer-to-struct conversion errors.

**Coding-standard note:** New cFS apps should define MIDs in
`fsw/inc/<app>_msgids.h` with hardcoded values and follow the include/CMake
patterns of an existing working app (for example `sample_app`) rather than
relying on Draco-only macros.
</content>
