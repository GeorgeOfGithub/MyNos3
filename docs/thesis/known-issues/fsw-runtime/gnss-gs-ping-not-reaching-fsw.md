# GNSS ground-station ping commands never reach FSW

**Status:** Resolved

**Symptom:** GNSS-to-GS Validation dashboard panels (last echoed seq, pings
serviced, closed round-trips, uplinks) were empty. FSW logged zero `GS_PING` EVS
events and GENERIC_GNSS `cmd_count` stayed at 1 across runs, even though COSMOS
reported dispatching ping commands.

**Root cause:** Two stacked issues. (1) CmdTlmServer never actually ran:
`ci_launch.sh` started `xvfb-run ruby CmdTlmServer ...` after a best-effort
apt-install of `xvfb` from `snapshot.ubuntu.com`, which is unreachable from the
devcontainer network; the apt install failed, `xvfb-run` was missing, and the
COSMOS container was just a `tail -f /dev/null` shell with no Ruby process.
CmdTlmServer 4.5 always loads `cmd_tlm_server_gui` via the GUI executable, so the
GUI dependency was load-bearing, not optional. (2) COSMOS's DEBUG interface
listened on UDP 5013 inside its own network namespace, but TO_LAB sent downlink
to the host (where `god_view_capture.py` binds `0.0.0.0:5013`), so even with
CmdTlmServer up COSMOS received zero telemetry, the responder's `seq != last_seq`
check never fired, and ACQ never happened.

**Fix:** (1) Added a pure-Ruby headless wrapper
`nos3/gsw/cosmos/tools/CmdTlmServerHeadless` that loads `Cosmos::CmdTlmServer`
directly without `cmd_tlm_server_gui`/Qt/X, and switched the default `cosmos`
branch of `ci_launch.sh` to run it (removing the xvfb dependency and the X11
passthrough on the cosmos container); the `cosmos-gui` branch is unchanged.
(2) Added `-p 5113:5013/udp` to the COSMOS `docker run` and a telemetry mirror
in `god_view_capture.py` that re-sends each received TLM packet to a
configurable destination (default `127.0.0.1:5113`, env `NOS3_TLM_MIRROR_DEST`),
so COSMOS gets a duplicate without competing for the TO_LAB destination slot.

**Verification:** After relaunch, `cmd_tlm_server.log` showed the GNSS GS
Responder start and first ACQ; GENERIC_GNSS `cmd_count>1` = 39, `last_ping_seq>0`
= 39, `ping_count>0` = 39; `tags:gnss_gs_ping_roundtrip` = 39,
`tags:gnss_ping_uplink` = 10; `GS_PING` EVS events = 11.
</content>
