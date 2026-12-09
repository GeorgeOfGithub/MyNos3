# Kibana Lens panels show "No data" / "field not found" from stale field cache

**Status:** Resolved

**Symptom:** Most Lens panels across the dashboards render "No data" (and a Lens
render-time TypeError "can't access property 'map', l.groups is undefined"), or
specific panels error with "Field <name> was not found" (for example
`link_state` on TT&C panels) even though the field has hundreds of docs in the
index.

**Root cause:** Lens resolves columns by field name against the index-pattern
saved object's cached field list (`attributes.fields`). Two failure modes:
(1) the `nos3-telemetry*` index-pattern saved objects had an empty field cache
(`fields: "[]"`), so no field resolved; (2) the cache was stale and missing
newer fields (for example TT&C `link_state`, `ground_station`, `doppler_hz`, or
GNSS `in_denmark_box`, `last_ping_seq`). The empty/stale state recurs whenever a
fresh ES index is created after the index-pattern object, and `make launch`
called the field refresh too soon (15 s after Logstash restart, before sporadic
events like a TT&C link-up have produced their fields).

**Fix:** Added `nos3/elk/refresh_index_pattern_fields.py`, which GETs
`/api/index_patterns/_fields_for_wildcard` for each `nos3-telemetry*`
index-pattern and PUTs the result back into `attributes.fields` (the dedicated
`/refresh_fields` endpoint returns 404 in this OSS Kibana 7.17 build). Added a
`make refresh-kibana-fields` target wired into `launch` and `load-run` after the
Logstash restart, with a Kibana readiness wait (non-fatal on failure). Later
extended the script with a `REQUIRED_NEW_FIELDS` gate (`wait_for_new_fields()`)
that blocks up to 180 s polling until the new GNSS HK fields are indexed before
refreshing, closing the too-early-refresh race.

**Verification:** Both index-patterns refreshed to the full field set (180, then
226/232 fields in later sessions). TT&C and GNSS panels resolved their fields; a
panel probe reported 0 BAD panels.
</content>
