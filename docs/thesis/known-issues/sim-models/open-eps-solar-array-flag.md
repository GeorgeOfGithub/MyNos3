# eps_solar_array_enabled reflects charge-allow, not eclipse/sunlight

**Status:** Open

**Symptom:** The Kibana field `eps_solar_array_enabled` reports `true` even
during eclipse, which misleads users who expect it to mean "spacecraft in
sunlight".

**Root cause:** `generic_eps_hardware_model.cpp:658` emits `Solar Array
Connected? %d` from `_solar_array_inhibit`, which is set to 0 only when the
battery is at or above max watt-hours (charge inhibit to prevent overcharge);
otherwise it stays 1 regardless of eclipse. The variable is a charge-allow flag,
not a sunlight indicator.

**Fix:** Not applied. Renaming the existing Kibana field is avoided, and EPS
code changes are out of scope absent a harness regression. Minimal fix path: add
a separate sim debug line `In Sun? %d` driven from `data_point->get_in_sun()`
and a separate Logstash field `eps_in_sun`, leaving `eps_solar_array_enabled` as
the charge-allow flag.
</content>
