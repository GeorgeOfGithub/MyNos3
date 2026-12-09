# hk_decoded panels empty due to @timestamp rewritten to sim epoch

**Status:** Resolved

**Symptom:** 13 hk_decoded Kibana panels (spacecraft_mode, sci_pass_count,
cmd_count, battery_mv, st_q1..q4, etc.) showed "No results found" in
last-N-minute panels even though 3020 hk_decoded docs existed in Elasticsearch.

**Root cause:** The LAYER 3 hk_decoded filter in `nos3/elk/logstash.conf` ran
`date { match => ["timestamp", "UNIX"], target => "@timestamp" }`, rewriting
`@timestamp` to the producer-side sim epoch (10+ hours stale at session time).
The system_log and software_bus pipelines kept ingest-time `@timestamp`, so they
populated; hk_decoded did not, falling outside the panels' time windows.

**Fix:** Removed the `date {}` override from the hk_decoded block and renamed the
producer field to `sim_timestamp_unix` so the original sim epoch remains
queryable. hk_decoded now uses ingest time like the other pipelines, so replays
render as "fresh." (See also [logstash /dev/null sincedb replay
artifact](logstash-sincedb-replay.md).)

**Verification:** After restart, all 13 panels populated; latest hk_decoded
`@timestamp` aligned with system_log and software_bus. `spacecraft_mode`
reported 251 docs (143 SAFE, 108 SCIENCE).
</content>
