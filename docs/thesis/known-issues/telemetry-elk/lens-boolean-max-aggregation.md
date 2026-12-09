# Lens rejects max() aggregation on a boolean field (Solar array enabled)

**Status:** Resolved

**Symptom:** The "Solar array enabled" metric panel showed "Field
eps_solar_array_enabled is of the wrong type" instead of a value.

**Root cause:** The panel was generated with column op `max` over
`eps_solar_array_enabled`. The index template and `_field_caps` map that field
as `boolean`, but the lens column declared `dataType: number`. Elasticsearch
will compute `max(boolean)`, but Kibana 7.17 Lens client-side validation rejects
`max` on a column whose declared dataType does not match the boolean ES type.

**Fix:** Changed the column op from `max` to `last_value` ordered by
`@timestamp desc` in `nos3/elk/build_kibana_dashboards.py` (Solar array enabled
metric panel and the matching solar-array bar_stacked panel on NOS3 EO1 Power
Budget). The boolean type is left correct and reusable; only the panel
aggregation changed. Regenerated via `make build-kibana-dashboards` so the edit
survives a rebuild.

**Verification:** Lens-equivalent `_search` with
`last_value(eps_solar_array_enabled)` returned `true` at both `now-1h` and
`now-15m`. Post-fix the panel renders the current on/off state.
</content>
