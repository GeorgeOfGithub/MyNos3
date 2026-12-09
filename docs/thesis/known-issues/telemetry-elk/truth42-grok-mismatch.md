# Truth42 numeric fields empty due to outdated grok pattern

**Status:** Resolved

**Symptom:** `nos3-truth42` had 6430 system_log docs in Elasticsearch, but
`t42_pos_x`, `t42_q0`, `t42_gyro_x`, `t42_svb_x`, `t42_vel_x` were all at 0 docs.

**Root cause:** The truth42 grok block in `nos3/elk/logstash.conf` expected the
legacy upstream format `SC[0] PosN: ... VelN: ... qbn: ...`. The current
`truth42sim` writes `Pos: ..., Vel: ..., qn : ..., svb: ..., GyroB: ...,
LinAccB: ..., wn : ...` (no `SC[0]` prefix, `qn` instead of `qbn`, colon after a
space). The grok matched zero lines, so no fields were extracted.

**Fix:** Rewrote the truth42 grok with multi-pattern matches that handle both
the legacy and current formats, and added captures for the new `LinAccB`
(body-frame linear acceleration) and `wn` (inertial rates) fields.

**Verification:** `t42_pos_x`, `t42_q0`, `t42_gyro_x`, `t42_linacc_x`,
`t42_wn_x` now each have 3186 docs. The Sensor Ground Truth Overview dashboard
renders position, quaternion, and gyro lines.
</content>
