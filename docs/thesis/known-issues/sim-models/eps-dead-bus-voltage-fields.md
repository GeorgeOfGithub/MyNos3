# EPS HK bus-voltage fields serialized but never updated

**Status:** Resolved

**Symptom:** The `Bus3p3Voltage`, `Bus5p0Voltage`, and `Bus12Voltage` HK packet
fields (bytes 4-9) were zero-initialized and never written, so they stayed at
zero in telemetry.

**Root cause:** The HK struct slots existed and were serialized but the sim
never assigned them a per-tick value.

**Fix:** Populate each rail per tick by linear-scaling the nominal voltage by
SOC fraction within a deliberately small +/-2% band:
`_bus[1]._voltage = 1000 * (3.3 * (0.98 + 0.04 * soc_frac))`, and analogously
for 5.0 V and 12.0 V, where `soc_frac = _battery_watthrs / _max_battery`. The
small swing reflects tightly-regulated rails while still indicating live data.

**Verification:** EPS validation loop confirmed the previously dead bus-voltage
HK fields now scale with SOC and emit non-constant values.
</content>
