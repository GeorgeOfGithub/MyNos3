# Synthetic star tracker quaternion not unit-normalised

**Status:** Resolved

**Symptom:** The synthetic star-tracker data path emitted quaternions whose sum
of squares was far from 1 (live sample `q0=0.616, q1=1.232, q2=1.848, q3=2.464`,
sum of squares ~10.6). The values were positions in space, not a valid rotation,
and the uint16 byte encode (`generic_star_tracker_hardware_model.cpp:173-184`)
saturated.

**Root cause:** The synthetic-only constructor in
`nos3/components/generic_star_tracker/sim/src/generic_star_tracker_data_point.cpp`
set components as `count*0.001`, `count*0.002`, `count*0.003`, `count*0.004`, so
magnitude grew without bound as the request count increased. The active sim XML
selects `GENERIC_STAR_TRACKER_PROVIDER` (synthetic), so this is the path that
runs. The 42 data path (`do_parsing()`) already emits unit quaternions and was
untouched.

**Fix:** Replaced the four lines in the synthetic constructor with a unit
quaternion for a slow rotation about `n = (1,1,1)/sqrt(3)`: `theta = count*0.001`,
`q0 = cos(theta/2)`, `q1 = q2 = q3 = sin(theta/2)/sqrt(3)`, giving
`q0^2+q1^2+q2^2+q3^2 = 1` by construction. Added `<cmath>` include.

**Verification:** A harness check asserts zero quaternion components outside
`[-1.001, 1.001]`; it returned hits=0. Fresh synthetic samples showed
`q0 ~= 1.0` with sum of squares == 1.
</content>
