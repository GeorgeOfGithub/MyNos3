# HS CPU utilization reports garbage (0xFFFFFFFF sentinel) on Linux PSP

**Status:** Resolved

**Symptom:** HS CPU Monitor panels showed garbage values around 42949672.95
("CPU %"), and `cpu_avg_pct` / `cpu_peak_pct` had 0 usable docs.

**Root cause:** The NOS3 Linux PSP does not expose process-level CPU
utilisation, so HS `UtilCpuAvg`/`UtilCpuPeak` come back as `0xFFFFFFFF`. The
decoder divided that sentinel by 100, yielding 42949672.95. (`HS_SysMonInit`
also emits "No system monitor device available" on this PSP, which is expected
boot noise.)

**Fix:** Updated `nos3/scripts/god_view_capture.py` to skip the `0xFFFFFFFF`
sentinel, so HS CPU fields honestly show "No data" rather than a fabricated
value. Repointed the HS CPU Monitor Lens panels to the real container-level
`TOTAL_CPU_PCT` field (from the cpu_monitor sidecar, ~110 docs, range 0-40%) for
average and peak.

**Verification:** HS docs ingested after the decoder fix no longer carry bogus
`cpu_avg_pct` values; the HS CPU panels render real container CPU percentages.
</content>
