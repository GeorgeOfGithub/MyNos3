# tlm_hk_decoded.log double-ingested by wildcard Logstash input

**Status:** Resolved

**Symptom:** hk_decoded records appeared twice in Elasticsearch, once correctly
parsed as `hk_decoded` and once as a generic `system_log`.

**Root cause:** The wildcard `/omni_logs/*.log` Logstash input matched
`tlm_hk_decoded.log` in addition to the explicit hk_decoded input, so the file
was parsed twice.

**Fix:** Added `exclude => "tlm_hk_decoded.log"` to the wildcard input in
`nos3/elk/logstash.conf` so the file is parsed exactly once by its dedicated
input.

**Verification:** hk_decoded records ingest once; per-type doc counts reconcile.
</content>
