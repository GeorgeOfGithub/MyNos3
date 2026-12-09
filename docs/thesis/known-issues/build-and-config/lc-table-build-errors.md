# LC ADT/WDT table compilation failures (Draco LC)

**Status:** Resolved

**Symptom:** `make fsw` fails on LC tables under `-Werror`:
```
lc_def_adt.c: error: initializer-string for array of 'char' is too long
lc_def_wdt.c: error: 'LC_MultiType_t' has no member named 'Unsigned16in32'
lc_def_wdt.c: error: 'LC_MultiType_t' has no member named 'Unsigned8in32'
```

**Root cause:**
- A) `LC_MAX_ACTION_TEXT` is 32 (`fsw/apps/lc/fsw/inc/lc_interface_cfg.h`), so
  `EventText` is `char[32]` (31 usable chars). Three strings in
  `cfg/nos3_defs/tables/lc_def_adt.c` exceeded that ("Battery voltage critical -
  entering SAFE mode" = 46, "CPU utilization high - check FSW" = 32, "Reaction
  wheel offline - starting desaturation sequence" = 56).
- B) In Draco, `LC_MultiType_t` (`fsw/apps/lc/config/default_lc_tblstruct.h`) is
  a flat union with direct members (`Unsigned16`, `Unsigned8`). The WDT table
  used the old wrapped members `Unsigned16in32` / `Unsigned8in32`, which no
  longer exist (WP entries 0, 1, 4, 5 affected).

**Fix:** In `cfg/nos3_defs/tables/lc_def_adt.c`, shorten the three EventText
strings to 31 chars or fewer. In `cfg/nos3_defs/tables/lc_def_wdt.c`, drop the
intermediate wrapper: `.ComparisonValue.Unsigned16 = N` and
`.ComparisonValue.Unsigned8 = N`.

**Verification:** `make config && make fsw`; confirm absence of
`initializer-string ... too long` and `has no member named
'Unsigned16in32'/'Unsigned8in32'`.
</content>
