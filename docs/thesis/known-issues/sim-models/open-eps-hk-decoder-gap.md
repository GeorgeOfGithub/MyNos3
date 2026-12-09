# EPS HK decoder surfaces only two of many HK fields

**Status:** Open

**Symptom:** The EPS HK packet carries 8 voltage/temperature fields plus 8
switches, but only `battery_mv` and `solar_array_mv` are decoded, and even those
are not mapped to the Kibana field names. The hk_decoded path therefore
contributes nothing to the EPS panels, which are sourced exclusively from the
sim-stdout text path with no HK-packet redundancy.

**Root cause:** Two gaps. (1)
`nos3/scripts/god_view_capture.py:45-49` decodes only `battery_mv` and
`solar_array_mv` for `GENERIC_EPS_HK_TLM_MID`. (2) The Logstash `hk_decoded`
branch (`nos3/elk/logstash.conf:1081+`) never renames the decoded fields to the
Kibana names (`eps_battery_mv` etc.).

**Fix:** Not applied. Deferred because surfacing both the stdout and HK paths to
the same Kibana field would require Logstash deduplication, and a single source
of truth is cleaner for now. Minimal fix path: extend the decoder tuple list
with the remaining HK fields in struct order, add `mutate { rename => ... }`
rules inside the `hk_decoded` block, guarded against fields already set by the
system_log pipeline.
</content>
