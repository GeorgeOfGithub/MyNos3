# cpu1_cfe_es_startup.scr load-order bug: MD/MM before LC/SC

**Status:** Resolved

**Symptom:** At ~T+1.5 s: `MD_APP: Error 0xC0000003 received loading tbl#1`,
then `CFE_ES_ExitApp: Application MD called CFE_ES_ExitApp`; OSAL logs
`undefined symbol: LC_AppData` and `undefined symbol: SC_OperData`;
`CFE_ES_Main: Startup Sync failed`. Downstream stored-command and dwell-monitor
logic degrades silently.

**Root cause:** `nos3/cfg/nos3_defs/cpu1_cfe_es_startup.scr` lists `md` and `mm`
before `lc` and `sc`. cFE parses the script top-to-bottom, dlopening each app as
it goes. `MD_AppMain` init loads its default dwell table, which resolves
`LC_AppData` and `SC_OperData` via `OS_SymbolLookup` before `lc.so` / `sc.so`
are dlopened, so the lookups fail and MD exits. Task priority is consulted only
after load and cannot rescue the dlopen-order.

**Fix:** In `cpu1_cfe_es_startup.scr`, move `md` and `mm` below `lc` and `sc`
(for example lc=53, sc=54, md=60, mm=61), then `make config` to regenerate the
build copy.

**Verification:**
```bash
grep -n "^CFE_APP, md\|^CFE_APP, mm\|^CFE_APP, lc\|^CFE_APP, sc" \
  nos3/cfg/build/nos3_defs/cpu1_cfe_es_startup.scr
```
lc/sc lines must precede md/mm; `CFE_ES_ExitApp: Application MD` count is 0 and
"MGR App Initialized" appears.
</content>
