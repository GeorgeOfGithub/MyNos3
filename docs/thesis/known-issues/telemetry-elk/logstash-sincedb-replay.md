# Logstash /dev/null sincedb replays static logs with ingest-time @timestamp

**Status:** Mitigated

**Symptom:** After a Logstash restart with no sim running, every panel that
ranges on `@timestamp` sees a flow of "fresh" data and then goes cold once the
replay finishes. Time-series panels mix old and new sim states under the same
wall-clock minute (for example non-monotonic SOC across @timestamp buckets even
though internal sim SOC declines monotonically).

**Root cause:** All file inputs in `nos3/elk/logstash.conf:24-52` use
`start_position => beginning, sincedb_path => /dev/null`. On every restart
Logstash re-ingests each log from byte 0 and stamps each emitted doc with
`@timestamp = ingest time`. The true line time is preserved only in
`sim_timestamp`.

**Fix:** Left intentional. The `/dev/null` sincedb guarantees a clean slate
after `make stop`; the artifact only affects Logstash-restart-after-data-collected
scenarios, not live post-restart operation. Documented rather than changed
because altering sincedb behaviour has global blast radius. Minimal future fix
path if needed: grok `%{TIMESTAMP_ISO8601:sim_time}` out of the message and use
a `date` filter to overwrite `@timestamp`.

**Verification:** Confirmed the symptom is a replay artifact: the sim's internal
SOC declines monotonically while @timestamp buckets reorder; eclipse-side
balance stays a consistent -3.9 W.
</content>
