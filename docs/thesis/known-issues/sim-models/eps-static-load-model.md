# EPS load (p_out) was a static constant, not coupled to FSW activity

**Status:** Resolved

**Symptom:** `eps_power_used_w` was an essentially constant value that did not
track what the cFS apps were actually doing, making the power model unrealistic.

**Root cause:** The simulated load `p_out` was computed as a fixed sum of bus
rails plus eight simulated I2C switches
(`generic_eps_hardware_model.cpp:618-628`), with no coupling to actual
flight-software workload.

**Fix:** Added a mode-based per-app load model. Per-app power values for
baseline/nominal/transmit modes live in
`nos3/components/generic_eps/sim/cfg/eps_load_model.json` (tunable without
recompiling). A `god_view_follower` thread in the EPS sim attaches read-only to
`/attack_logs/cfs_god_view.json`, computes per-app Software Bus message rates
over a 10 s sliding window, and selects each app's mode via a threshold ladder
every tick. `P_load = TM_rate_multiplier * sum(app.power[app.mode])`. A 10 s
warm-up keeps all apps in `default_mode` to avoid a startup 0-Hz transient; if
the god-view file is missing for 30 s the sim falls back permanently to default
modes and continues integrating SOC. The integration math and the existing
cosine-weighted solar input were unchanged.

**Verification:** Load histogram across the run showed 3.9 W default steady
state (matching the eps_load_model.json default-mode sum), 2,119 docs at 5-6 W
(mode flips on bursts), and 87 docs at 11-12 W (RADIO transmit peak, matching
the design worst case of ~11.4 W).
</content>
