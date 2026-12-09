# GNSS HK records dropped by Logstash due to NaN in JSON

**Status:** Resolved

**Symptom:** 12 of 81 GENERIC_GNSS HK lines were dropped at ingest and tagged
`_jsonparsefailure`. GNSS-dependent dashboard panels were missing early-boot
data.

**Root cause:** `god_view_capture.py` decoded `gnss_lat`/`gnss_lon` as Python
`float('nan')` for the first few HK ticks (before the GNSS sim's UART child task
cached its first sample). `json.dumps` emits this as the literal token `NaN`,
which is not valid JSON, so Logstash's `json` codec rejected the line.

**Fix:** Added a `_scrub_nan(record)` helper in
`nos3/scripts/god_view_capture.py` (plus `import math`) that replaces every
NaN / +-Inf float with `None` before `json.dumps`, called for both
`cfs_god_view.json` and `tlm_hk_decoded.log` writes.

**Verification:** After a fresh launch, `tags:_jsonparsefailure` = 0 (was 15);
GENERIC_GNSS doc count rose from 79 to 169.
</content>
