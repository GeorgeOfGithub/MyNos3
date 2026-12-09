# EPS power-balance fields never coexist in one document

**Status:** Resolved

**Symptom:** Panels filtered on `_exists_: "eps_power_balance_w"` returned 0
hits, and joint per-document aggregations of EPS power fields failed; the "Power
balance" line panel rendered only the Battery series.

**Root cause:** The sim emits one debug log line per metric, so each Logstash
event carries a single EPS field. The three fields (`eps_solar_power_w`,
`eps_power_used_w`, `eps_battery_wh`) never co-occur in the same document
(co-occurrence query returned 0 docs for every pair). Any filter or Ruby block
that required two EPS fields on the same event therefore never fired.

**Fix:** Two-part. (1) The sim now emits a single composite line per tick:
`EPS_TLM solar=%f used=%f balance=%f wh=%f mv=%i soc=%f sun=%d`, and
`nos3/elk/logstash.conf` gained one composite grok matching that exact format
(per-metric groks kept for back-compat). (2) Added `eps_power_balance_w: double`
to `nos3/elk/index_template.json` so the field is correctly mapped on every new
daily index. For panels that aggregate one field at a time, the panel filter was
also changed from `eps_battery_wh: *` to `subsystem.keyword: "nos3-eps"` so each
`avg(...)` averages over the docs that actually carry its field.

**Verification:** Latest composite doc carried all seven EPS fields with
`|solar - used - balance| = 0.0`. Eclipse-side composite docs showed avg solar
0.0 W, avg balance -3.91 W; sun-side docs showed avg solar 5.41 W. All three
series populate per minute-bucket.
</content>
