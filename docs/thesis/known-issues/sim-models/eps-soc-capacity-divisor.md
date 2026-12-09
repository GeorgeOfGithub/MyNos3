# EPS battery SOC computed with wrong hardcoded capacity divisor

**Status:** Resolved

**Symptom:** `eps_battery_soc_pct` reported half its true value whenever it was
populated.

**Root cause:** A Ruby filter in `nos3/elk/logstash.conf` computed SOC as
`(eps_battery_wh / 20.0) * 100`, assuming a 20 Wh battery. The simulator XML
declared a smaller capacity, so the divisor was double the real capacity and SOC
was halved.

**Fix:** Removed the Logstash Ruby computation entirely and emit SOC directly
from the sim, where the capacity is correctly known. Added
`sim_logger->debug("Battery SOC pct is %f", 100 * _bus[0]._battery_watthrs /
_max_battery)` and a matching grok in `logstash.conf`. Logstash became a
passthrough rather than a calculator. The Coulomb counter at
`generic_eps_hardware_model.cpp:645`
(`_battery_watthrs += (p_in - p_out) * dt / 3600`) was already correct and
unchanged. (See also [EPS battery SOC clamp](eps-battery-soc-clamp.md) for the
later capacity/clamp rework.)

**Verification:** SOC populated, numeric, and bounded within the expected range
across the run, varying with the orbital cycle (saturates in sun, declines in
eclipse).
</content>
