# iodriver PSP module not loaded (nos-linux PSP)

**Status:** Resolved

**Symptom:** `OS_ModuleLoad_Impl(): Error loading shared library: ./cf/hs.so:
undefined symbol: CFE_PSP_IODriver_Command`; component simulators fail to attach
because the I/O driver is not initialized.

**Root cause:** `nos3/fsw/psp/fsw/nos-linux/psp_module_list.cmake` did not
include `iodriver`. `targets.cmake` adds iodriver to `MISSION_GLOBAL_APPLIST`,
which compiles the binary but never calls `iodriver_Init()`: PSP modules must be
in the PSP module list to be initialized at startup. (The pc-linux /
amd64-posix unit-test PSP already lists iodriver in its own
`psp_module_list.cmake`.)

**Fix:** Add `iodriver` to `nos3/fsw/psp/fsw/nos-linux/psp_module_list.cmake`
(and remove the duplicate registration that had also been in `targets.cmake`,
which otherwise causes a CMake double-registration error).

**Verification:** hs.so loads with `CFE_PSP_IODriver_Command` resolved;
component simulators attach.
</content>
