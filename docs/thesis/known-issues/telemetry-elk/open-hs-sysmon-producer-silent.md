# HS_SYSMON CPU-util fields have no live producer

**Status:** Open

**Symptom:** The HS CPU Monitor dashboard fields `hs_cpu_pct`,
`hs_cpu_util_scaled`, and `hs_cpu_util_peak` are not emitted: the live index has
zero docs matching `evs_raw: HS_SYSMON` and zero docs with `hs_cpu_pct` set.
`hs_cpu_util_scaled` and `hs_cpu_util_peak` are absent from the index entirely.

**Root cause:** `nos3/elk/logstash.conf:391` parses these fields from an
`evs_raw: "HS_SYSMON cpu_pct=..."` line, but that producer is silent in the
current FSW build (the cFS HS app does not emit the expected `WriteToSysLog`
line). The Logstash rule and index template entries are correct; the upstream
producer does not run.

**Fix:** None applied. Investigation path: confirm `cpu_monitor.log` content and
whether the cFS HS app emits the HS_SYSMON SysLog line in the current FSW build.
The container-level `TOTAL_CPU_PCT` field (from the cpu_monitor sidecar) is the
working substitute the HS CPU panels were repointed to (see [HS CPU utilization
sentinel](hs-cpu-utilization-sentinel.md)).
</content>
