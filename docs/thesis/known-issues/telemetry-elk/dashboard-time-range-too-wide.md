# Saved dashboard time range too wide for a freshly-created daily index

**Status:** Resolved

**Symptom:** Four panels on "NOS3 Standard Mission Validation" (Latest battery
SOC, Solar array enabled, Reaction wheel momentum, Star tracker quaternion)
reported "No results found" even though the underlying fields were populated in
Elasticsearch.

**Root cause:** The dashboard saved object stored `timeFrom: now-24h` with
`timeRestore: true`. Sim runs are under one hour (typically under 15 minutes)
and the daily index had not accumulated 24h of data, so the saved range opened a
window that mostly predated the index. Replaying each panel's exact lens DSL at
`now-1h` and `now-15m` returned non-null aggregations with thousands of hits.

**Fix:** Rewrote the saved range from `now-24h` to `now-1h` in
`nos3/elk/dashboards/nos3-eo1-dashboards.ndjson` and
`nos3/elk/build_kibana_dashboards.py:756`.

**Verification:** `GET /api/saved_objects/dashboard/nos3-std-mission-validation`
reported `attributes.timeFrom = now-1h`; lens-equivalent `_search` for all four
panels returned renders at both `now-1h` and `now-15m`.
</content>
