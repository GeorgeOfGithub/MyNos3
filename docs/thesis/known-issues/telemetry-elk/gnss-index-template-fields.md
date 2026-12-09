# GNSS HK metadata fields missing from ELK index template

**Status:** Resolved

**Symptom:** GNSS dashboard metadata panels (`in_denmark_box`, `in_science_mode`,
`last_ping_seq`, `last_ping_time`, `ping_count`) were blank even though
`god_view_capture.py` emitted the fields and Logstash converted them.

**Root cause:** `nos3/elk/index_template.json` only typed the legacy
simulator-side `gnss_*` fields, not the new HK metadata fields produced by
`god_view_capture.py` and converted in `nos3/elk/logstash.conf:1296-1305`.
Combined with the too-early field-cache refresh, the new fields never reached the
Kibana data view.

**Fix:** Appended explicit numeric mappings to `index_template.json` for
`gnss_lat` (double), `gnss_lon` (double), `in_denmark_box` (integer),
`in_science_mode` (integer), `last_ping_seq` (long), `last_ping_time` (long),
`ping_count` (long). Paired with the `REQUIRED_NEW_FIELDS` gate in
`refresh_index_pattern_fields.py` (see [Kibana index-pattern field
cache](kibana-index-pattern-field-cache.md)).

**Verification:** Data view grew from 204 to 226 fields with all 7 new fields
present; the `in_denmark_box`, `in_science_mode`, and GNSS numeric panels
populated.
</content>
