# 42 startup hang on Star Tracker IPC (port 4282)

**Status:** Resolved

**Symptom:** On `make launch`, the 42 dynamics process blocks forever during
startup. The whole sim stalls at bring-up; 42 sits in `inet_csk_accept` waiting
for a TCP connection that never arrives.

**Root cause:** `nos3/cfg/InOut/Inp_IPC.txt` entry 16 (port 4282, Star Tracker)
was set to `TX`, telling 42 to open a server socket and wait for a consumer. The
active simulator XML uses `GENERIC_STAR_TRACKER_PROVIDER`, not the
`_42_PROVIDER` variant, so nothing ever connects to `fortytwo:4282`. 42 blocks
indefinitely in `inet_csk_accept`.

**Fix:** Set entry 16 (port 4282) to `OFF` in `nos3/cfg/InOut/Inp_IPC.txt` so 42
does not open or wait on that socket. This edit is load-bearing and must not be
reverted. See also [42 IPC socket constraints](ipc-socket-constraints.md).

**Verification:** 30 of 30 cold-restart cycles passed after the fix.
</content>
