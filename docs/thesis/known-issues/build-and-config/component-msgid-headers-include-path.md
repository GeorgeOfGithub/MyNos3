# Component _msgids.h headers not found by table compilation

**Status:** Resolved

**Symptom:** `make fsw` fails compiling generated table sources:
```
cfg/build/nos3_defs/tables/hk_cpy_tbl.c:36:10: fatal error: generic_adcs_msgids.h: No such file or directory
```
(and similarly for other component msgid headers included from table sources).

**Root cause:** `cfg/nos3_defs/targets.cmake` builds
`APPLICATION_PLATFORM_INC_LIST` (every component's `platform_inc/`), but that
list was never passed to `include_directories()` anywhere - it was dead code.
The only global include path added in `arch_build_custom.cmake` was
`include_directories(${MISSION_DEFS})` (just `cfg/build/nos3_defs/`). Table
object targets (for example `tblobj_*` in `apps/hk/`) inherit only the global
include dirs at target-definition time, so headers like `generic_adcs_msgids.h`
were unfindable despite existing at
`components/generic_adcs/fsw/cfs/platform_inc/`.

**Fix:** Add one line in `cfg/nos3_defs/arch_build_custom.cmake` after the
existing `include_directories(${MISSION_DEFS})`:
```cmake
include_directories(${APPLICATION_PLATFORM_INC_LIST})
```
This wires up the dead list and exposes all component `platform_inc/` globally.
When adding a new component to `MISSION_GLOBAL_APPLIST`, its `platform_inc/` is
then automatically on the path; re-run `make config` after any `targets.cmake`
change. (A duplicate `iodriver` entry registered both here and in
`psp_module_list.cmake` was also removed to avoid a CMake double-registration
error.)

**Verification:** `make config && make fsw`; confirm absence of
`No such file or directory` for component msgid headers.
</content>
