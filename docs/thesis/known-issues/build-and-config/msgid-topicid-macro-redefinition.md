# CFE_PLATFORM_*_TOPICID_TO_MIDV macro redefinition under -Werror

**Status:** Resolved

**Symptom:** `make fsw` (any translation unit that pulls in a component
`*_msgid_values.h`) fails:
```
error: "CFE_PLATFORM_CMD_TOPICID_TO_MIDV" redefined
  cfg/build/nos3_defs/cfe_msgid_api.h:22
note: previous definition: fsw/cfe/modules/core_api/config/default_cfe_core_api_msgid_mapping.h:49
```

**Root cause:** `cfg/nos3_defs/cfe_msgid_api.h` includes
`cfe_core_api_base_msgids.h` first (which already defines
`CFE_PLATFORM_CMD_TOPICID_TO_MIDV` / `CFE_PLATFORM_TLM_TOPICID_TO_MIDV`), then
redefines both macros at lines 22-23. The values are numerically identical
(`0x1800 | topic`, `0x0800 | topic`), but the preprocessor still flags the
redefinition, and `arch_build_custom.cmake`'s `-Werror` makes it fatal.

**Fix:** Wrap both macro definitions in `cfg/nos3_defs/cfe_msgid_api.h` with
`#ifndef` guards:
```c
#ifndef CFE_PLATFORM_CMD_TOPICID_TO_MIDV
#define CFE_PLATFORM_CMD_TOPICID_TO_MIDV(topic)  (0x1800 | (topic))
#endif
#ifndef CFE_PLATFORM_TLM_TOPICID_TO_MIDV
#define CFE_PLATFORM_TLM_TOPICID_TO_MIDV(topic)  (0x0800 | (topic))
#endif
```
Safe because whichever definition wins yields identical MID values.

**Verification:** Rebuild via `make config && make fsw`; confirm absence of the
`redefined` error. (Only triggered when a component such as arducam that
includes `cfe_msgid_api.h` is enabled.)
</content>
