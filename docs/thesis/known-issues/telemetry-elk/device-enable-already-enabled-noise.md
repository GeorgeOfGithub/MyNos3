# Component cFS apps emit spurious ERROR on cold-start device enable

**Status:** Resolved

**Symptom:** Five EVS ERROR events appeared once per boot: GENERIC_CSS, FSS, IMU,
MAG, and SAMPLE each logged "Device enable failed, already enabled". They
polluted the ERROR severity sweep though the run was healthy.

**Root cause:** On cold start, the boot SC table issues an Enable command for
each device, but the simulator already brings those devices up enabled, so the
component cFS apps emit ERROR severity once per device. One event per component
per boot, never repeated. The ERROR severity is wrong-by-design at the FSW-app
boundary.

**Fix:** Added a Logstash filter (parallel to the existing SBN `noise_filtered`
rule) at `nos3/elk/logstash.conf:680-688` that tags any EVS event matching
`/Device enable failed, already enabled/` with `noise_filtered` and replaces
`evs_severity` with `INFORMATION`. Chosen Logstash-side because it has a smaller
blast radius than editing five component cFS apps.

**Verification:** Post-fix ERROR sweep returned 0 hits across the soak; loop
terminated clean with 0 EVS ERROR/WARN/FATAL/CRITICAL.
</content>
