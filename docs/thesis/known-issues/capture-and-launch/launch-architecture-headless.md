# Launch architecture: headless tmux replaces 13 X11 launch scripts

**Status:** Resolved

**Symptom:** The pre-Draco launch system used 13 separate shell scripts that
each opened `gnome-terminal` tabs and required a live X11 display; headless
CI/cloud could not launch the stack. COSMOS GSW needed `--display` X11
forwarding. Inconsistent underscore/hyphen container names broke `docker exec`
lookups in CI.

**Root cause:** Per-subsystem `gnome-terminal`-based launch scripts with
hardcoded X11 dependency and inconsistent container naming.

**Fix:** Consolidated all FSW/GSW launch scripts into a single
`nos3/scripts/launch.sh`: a tmux-based session (no host X11 dependency, survives
SSH disconnect) with COSMOS running headless under `xvfb-run` inside Docker, a
fixed window layout (FSW, 42+Truth42, component sims, COSMOS, ELK), preflight
checks for tmux and build artifacts, and consistent hyphenated container names
(`sc01-nos-fsw`). `ci_launch.sh` updated: `sudo` on root-owned filesystem ops
(`mkdir`/`rm -rf`/`cp`), underscore-to-hyphen container names, and
`blackboard-sim` added to the sim list. `sim_logs_capture.sh` expanded from 7 to
22 sim-to-container mappings (adds CSS, Torquer, Thruster, Radio, Truth42,
Blackboard, Sample). Thirteen obsolete `gnome-terminal` launch scripts deleted.

**Verification:** Stack launches headless in CI with all containers named
consistently and all sims captured for ELK.
</content>
