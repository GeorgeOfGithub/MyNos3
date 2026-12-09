# 42 GUI windows not appearing

**Status:** Resolved (two distinct causes) plus standing constraint

The 42 Cam, 42 Map, and 42 Unit Sphere Viewer windows failing to appear has had
two different root causes. The diagnostic that tells them apart is
`docker ps -a --filter name=fortytwo`: an absent or `Exited` row means the launch
failed before/during 42 startup (not an X11 problem); a running row means X11.

## Cause 1: WSLg/X11 passthrough override (constraint)

**Symptom:** `make launch` runs to completion with no visible errors and all
containers start, but the 42 GUI windows do not appear on the Windows desktop. A
fresh clone of upstream shows the windows correctly.

**Root cause:** Two changes broke a working WSL2 + Docker Desktop setup. (1) A
`runArgs` block and `containerEnv` block were added to
`.devcontainer/devcontainer.json` that explicitly mounted WSLg paths
(`/mnt/wslg`, `/tmp/.X11-unix`, `/usr/lib/wsl`, `/dev/dxg`) and hardcoded
`DISPLAY`, `WAYLAND_DISPLAY`, `XDG_RUNTIME_DIR`, `LD_LIBRARY_PATH`. Docker
Desktop's WSL2 integration already forwards X automatically; the explicit mounts
replaced the working defaults with an unreachable X socket (`xhost` returned
`unable to open display ":0"`). (2) In `nos3/scripts/ci_launch.sh`, the
42-container `xhost +local:*` call was wrapped as
`timeout 2 xhost +local:* >/dev/null 2>&1 || true`, which silently swallowed the
resulting failure under `set -e`, hiding the diagnostic.

**Fix:** Revert both files to upstream
(`git checkout origin/main -- .devcontainer/devcontainer.json nos3/scripts/ci_launch.sh`),
removing the `runArgs`/`containerEnv` blocks and restoring the unwrapped
`xhost +local:*`, then rebuild the devcontainer. No host-side changes, no
external X server, no `make clean`. **These files must stay aligned with
upstream.** Do not add WSLg mounts or env injection.

**Verification ladder (run inside the devcontainer before changing anything):**
```bash
echo "$DISPLAY"            # expect :0 (or :1)
ls -la /tmp/.X11-unix/     # expect X0 socket present
xhost                      # expect "access control disabled"
xeyes &                    # expect a window on the Windows desktop
```
If `xeyes` works, X11 is healthy and the bug is elsewhere (FSW, launch script,
container state). If it fails, revert the two files as above.

## Cause 2: stale COSMOS container aborts the launch

**Symptom:** Same visible symptom, but the repo is byte-identical to upstream so
reverting files does nothing.

**Root cause:** A `cosmos-openc3-operator-1` container survived a previous
session (`make stop` / `scripts/stop.sh` does not tear down the compose-managed
COSMOS container). `ci_launch.sh` launches COSMOS by name (~line 88) before the
42 launch block (~line 176), and the duplicate name aborts the script:
`Conflict. The container name "/cosmos-openc3-operator-1" is already in use ...
make: *** [Makefile:316: launch] Error 125`. 42 was therefore never started.

**Fix:** `docker rm -f cosmos-openc3-operator-1` then `cd nos3 && make launch`.
No repo changes required.

**Verification:** `sc01-fortytwo` comes up and stays `Up`; all 28 NOS3
containers run; the three GUI windows render.

Suggested follow-up (not done): have `stop.sh` also remove
`cosmos-openc3-operator-1`, or have `ci_launch.sh` defensively `docker rm -f`
known names before `docker run`.
</content>
