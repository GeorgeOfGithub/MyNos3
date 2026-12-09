# configure.py: duplicate app injection and stale launch-script copies

**Status:** Resolved

**Symptom:** `make config` injected some apps twice into the generated startup
script, and failed with `FileNotFoundError` while copying per-subsystem launch
scripts that no longer exist.

**Root cause:** In `nos3/scripts/cfg/configure.py`: (1) the startup-script
parser scanned the entire `cpu1_cfe_es_startup.scr` including the disabled pool
below the `!` EOF marker, so apps listed in both sections were injected twice;
(2) twelve `os.system('cp ..._launch.sh ...')` calls referenced launch scripts
that had been consolidated into `scripts/launch.sh`.

**Fix:** Restrict the second-pass scan to lines after the `!` EOF marker only;
remove the twelve stale `cp` calls.

**Verification:** `make config` produces a startup script with no duplicate app
rows and no `FileNotFoundError`.
</content>
