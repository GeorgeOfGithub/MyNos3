# Kibana index-pattern saved object missing, breaking two dashboards

**Status:** Resolved

**Symptom:** All panels on the "Cyber-Physical Attack Radar" (7 panels) and "FSW
vs Sim Cross-Reference" (8 panels) dashboards rendered "No results" / failed to
resolve their data source.

**Root cause:** Both dashboards referenced index-pattern saved object
`03771670-2663-11f1-9950-757ed527c264` via
`indexpattern-datasource-current-indexpattern` and
`indexpattern-datasource-layer-*`, but that saved object did not exist (`GET` on
it returned 404). The other seven dashboards used the canonical
`5b3163a0-3ea7-11f1-adf4-55f5fc5a104a` (title `nos3-telemetry*`, time field
`@timestamp`). The two broken dashboards were authored against the canonical
data view but saved with a stale id.

**Fix:** Recreated the missing saved object with the same id and the canonical
attributes:
`POST /api/saved_objects/index-pattern/03771670-2663-11f1-9950-757ed527c264`
with `{"attributes":{"title":"nos3-telemetry*","timeFieldName":"@timestamp"}}`.

**Verification:** `GET` on the new object confirmed title `nos3-telemetry*` and
timeFieldName `@timestamp`; both dashboards then resolved their references.
Recommended follow-up: consolidate the two index-pattern objects into one and
add a startup regression check that every dashboard reference resolves.
</content>
