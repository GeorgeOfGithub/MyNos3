# EPSTemperature HK slot filled from 12V bus voltage

**Status:** Open

**Symptom:** The HK payload byte slot for `EPSTemperature` (bytes 10-11) carries
the 12V bus voltage in mV instead of a temperature. Downstream FSW reads
EPSTemperature as a voltage.

**Root cause:** `nos3/components/generic_eps/sim/src/generic_eps_hardware_model.cpp:457-458`
assigns the EPSTemperature slot from `_bus[3]._voltage` rather than a
temperature source.

**Fix:** Not applied. Deferred because touching the HK packet layout risks
bumping the CRC and invalidating canned ground-data tests, and EPS code changes
are out of scope absent a harness regression. Minimal fix path: assign a real
temperature source (the sim tracks bus temperatures elsewhere) or zero the slot
with a named "unused" marker, plus an FSW-side decode regression test.
</content>
