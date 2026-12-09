# EPS battery SOC glued at ~100% (no hysteresis band, no upper clamp)

**Status:** Resolved

**Symptom:** `eps_battery_soc_pct` stayed at ~100% for an entire run even when
`eps_power_used_w > eps_solar_power_w`, making the SOC telemetry look broken.

**Root cause:** `generic_eps_hardware_model.cpp` used a 99.999%-to-100% inhibit
band around `_max_battery` and had no hard upper clamp, so `battery_watthrs`
floated slightly above the max and the charge-inhibit toggle never released; the
SOC formula then read ~100% permanently. Compounded by `<battery-watt-hrs>`
being unspecified in `nos3-simulator.xml` (defaulting to 10 Wh, small relative
to the 3-4 W average load).

**Fix:** Added two parametric members `_charge_resume_frac` (default 0.90) and
`_charge_stop_frac` (default 1.00) to `generic_eps_hardware_model.{hpp,cpp}`,
parsed from `simulator.hardware-model.physical.bus.{charge-resume-frac,
charge-stop-frac}`, and reworked the inhibit logic to use them. Added a hard
`[0, _max_battery]` clamp at the end of the integrator update (around lines
695-700) so battery_watthrs cannot drift above max. Set
`<battery-watt-hrs>40.0</battery-watt-hrs>`,
`<charge-resume-frac>0.90</charge-resume-frac>`,
`<charge-stop-frac>1.00</charge-stop-frac>` under `generic-eps-sim/physical/bus`
in `nos3-simulator.xml`, `.sockets.xml`, and `.shmem.xml`.

**Verification:** Over a ~13-minute run, SOC decreased smoothly and
monotonically at ~0.066%/min (min SOC 98.95%, below the 99% acceptance
threshold); `wh` ranged 39.73-40.00 with the upper clamp holding.
</content>
