# PSP registers tick callback before enabling NOS Engine bus time

**Status:** Resolved

**Symptom:** Erratic behavior in time-sensitive startup sequences: if a NOS
Engine tick fires before time-setting is enabled, the PSP tries to set cFS time
on a bus that does not yet accept time commands.

**Root cause:** In `nos3/fsw/psp/fsw/nos-linux/src/cfe_psp_start.c`,
`NE_bus_add_time_tick_callback()` was called immediately after `NE_create_bus()`,
before `NE_bus_enable_set_time()`.

**Fix:** Insert `NE_bus_enable_set_time(CFE_PSP_Bus)` between bus creation and
tick-callback registration.

**Verification:** Time-set commands are accepted from the first tick onward;
startup timing is stable.
</content>
