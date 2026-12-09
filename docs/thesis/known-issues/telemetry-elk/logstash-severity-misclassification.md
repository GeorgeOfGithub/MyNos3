# Benign cFS events misclassified as ERROR/CRITICAL by Logstash keyword heuristic

**Status:** Resolved

**Symptom:** Several benign, source-INFORMATION cFS events were tagged ERROR or
CRITICAL in Kibana because their text contained trigger keywords: LC "use of
Critical Data Store disabled" (contains "Critical"); LC "AP state change from
PASS to FAIL" and "AP failed while passive" and the "Science overfly ...
FailCount = N" trailer (contain "FAIL"); SBN "unable to connect to peer"
(contains "unable"); RTS "Start RTS NNN Rejected: RTS Disabled / RTS Not Loaded
or In Use" rejections.

**Root cause:** The `evs_severity` keyword heuristic in
`nos3/elk/logstash.conf` matched substrings like `CRITICAL`, `FAIL`, `unable`
regardless of the event's true source severity. These are expected mission
events or boot noise: the LC `LC_SAVE_TO_CDS` flag was intentionally off; AP3/AP4
PASS->FAIL are Denmark FOV entry/exit signals (source-emit at INFORMATION); SBN
multi-FSW is unused in this single-FSW build; the RTS rejections are one-shot
boot races.

**Fix:** Added higher-priority severity-override branches before the generic
CRITICAL/ERROR rule in `logstash.conf`: `Critical Data Store` -> INFORMATION;
`AP state change` and `AP = N, FailCount = M, RTS = R` (LC only) -> INFORMATION;
SBN `unable to connect to peer` -> INFORMATION + `noise_filtered` tag (doc
retained for forensics); `Start RTS NNN Rejected: RTS Disabled` and `RTS Not
Loaded or In Use` -> INFORMATION. Mission-event tags (`lc_actionpoint_fired`,
`science_overfly`) still fire so dashboards keep counting events.

**Verification:** Affected docs now report `evs_severity = INFORMATION`. Full
Kibana ERROR/`sim_error` sweep across the replay window dropped to 0 real ERROR
docs.
</content>
