# Sim data-point first-tick stof/stod parse exceptions

**Status:** Resolved

**Symptom:** A burst of `Parsing exception stof` / `Parsing exception stod`
ERROR lines at sim startup from the CSS, IMU, MAG, and RW sims (for example ~25
rows per reaction wheel, 108 rows from IMU in one run; ~206 total across the
four sims), and a `std::invalid_argument` crash in the blackboard sim during
initialization. The downstream signals (such as `rw_momentum`) populate
correctly about one second later.

**Root cause:** Each sim constructs its first data point from whatever 42 frame
is available the instant the 42 socket connects. If the relevant key
(`SC[N].Whl[M].H`, `SC[N].CSS[0].Illum`, `SC[N].Accel[0].TrueAcc`,
`SC[N].MAG[0].Field`) is still empty, `std::stof`/`std::stod("")` throws. The
blackboard sim's `do_parsing()` likewise called `stof()` on telemetry fields
before 42 began streaming, throwing on the empty buffer. This is a startup race,
not a fault: the next 42 frame (~1 s later) has valid content. EPS, FSS, Radio,
and GPS use safer parsers (`parse_double_vector`, `strtod`) and were not
affected.

**Fix:** Added an empty-string guard before the first `std::stof`/`std::stod`
call in each parser, deferring to the next tick at debug level (the data vector
is already zeroed at the top of the function); the catch-handler stays at ERROR
so a real parse failure on a populated frame remains loud. Files:
`generic_css_data_point.cpp`, `generic_imu_data_point.cpp`,
`generic_mag_data_point.cpp`, `generic_rw_data_point.cpp` (all under the
respective `components/<name>/sim/src/`). For the blackboard sim, added an
early-return guard at the top of `do_parsing()` in
`components/blackboard/sim/src/blackboard_data_point.cpp`:
```cpp
if (_dp.get_lines().empty()) return;
```
A scoped Logstash drop on the exact subsystem + message pair was also added so
retroactively re-ingested saved runs stay clean.

**Verification:** After rebuild and fresh launch, the `Parsing exception` count
across all currently-emitting sims dropped to 0 (RW logs 29 -> 2, IMU 132 -> 18
of raw retries before the guard fully suppressed them); the blackboard sim
starts cleanly. Elasticsearch `tags:sim_error` = 0.
</content>
