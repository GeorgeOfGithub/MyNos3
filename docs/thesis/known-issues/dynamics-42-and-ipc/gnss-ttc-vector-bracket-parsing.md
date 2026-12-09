# GNSS / TT&C data points stay INVALID due to unstripped vector brackets

**Status:** Resolved

**Symptom:** Ports 4286 (TT&C) and 4287 (GNSS) connected to 42 (TCP
ESTABLISHED), but their data points never populated `SC[0].GPS[0].PosW`. The
data point stayed `_valid=false` forever even when the IPC line arrived.

**Root cause:** 42 emits vector values wrapped in brackets, e.g.
`SC[0].GPS[0].PosW = [4308198 -70559 5232365]`. The parsers
`nos3/components/generic_tt_c/sim/src/generic_tt_c_data_point.cpp:35-43` and
`nos3/components/generic_gnss/sim/src/generic_gnss_data_point.cpp:28-31`
sanitized commas but did not strip `[` and `]`. `stringstream >> double` then
failed on the leading `[`. Truth42 avoided this by using
`Sim42DataPoint::parse_double_vector()` (`sim_42data_point.cpp:183-192`), which
strips brackets first.

**Fix:** Extended the comma-to-space sanitiser in both
`generic_tt_c_data_point.cpp` and `generic_gnss_data_point.cpp` to also strip
`[` and `]` before parsing. Rebuilt `libgeneric_tt_c_sim.so` and
`libgeneric_gnss_sim.so`. This bracket-stripping is load-bearing.

**Verification:** After restart, `nos3-ttc.log` showed a live Denmark pass
(`link_state=ACQUIRED`, populated doppler/elevation/range), `nos3-gnss.log`
showed `solution_type=FIX_3D num_sats_total=12`, and an Elasticsearch query
`subsystem:nos3-ttc AND ground_station:DTU` returned 105 documents with
populated numeric fields.
</content>
