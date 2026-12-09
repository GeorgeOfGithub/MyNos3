# 42 IPC socket configuration constraints (Inp_IPC.txt)

**Status:** Constraint

This file summarizes the load-bearing rules for `nos3/cfg/InOut/Inp_IPC.txt`.
Each rule prevents a hard failure documented in its own file. Always edit the
SOURCE under `cfg/InOut/`, then run `make config` to propagate to
`cfg/build/InOut/` (see [two-level config sync](../build-and-config/two-level-config-sync.md)).

**What breaks if violated:**

- Setting a port to `TX`/`RX` for a sim that nothing connects to (Star Tracker
  port 4282; Thruster port 4280 with `<thruster><enable>false</enable>`) makes
  42 hang indefinitely in `inet_csk_accept`, stalling the whole sim at startup.
  See [42 startup hang on Star Tracker IPC](42-startup-hang-star-tracker-ipc.md).
- Widening the TT&C (port 4286) or GNSS (port 4287) prefixes back to broad
  `"SC"`/`"Orb"` makes 42 emit ~5 KB/tick at 100 Hz; the byte-by-byte reader in
  `sim_data_42socket_provider.cpp:218-230` cannot drain the kernel send buffer,
  42 hits EAGAIN in `WriteToSocket` (`TxRxIPC.c:464-468`) and `exit(1)`s within
  seconds. See [42 broad-prefix EAGAIN crash](42-broad-ipc-prefix-eagain-crash.md).
- Comment text over ~100 chars on an Inp_IPC line overflows 42's
  `char junk[120]` `%[^\n]` fscanf in `InitInterProcessComm` (`42ipc.c:43`),
  corrupting the next field. See [42 IPC comment overflow](42-ipc-comment-buffer-overflow.md).

**Rules:**

- Keep the Star Tracker (4282) and Thruster (4280) IPC entries `OFF`. The active
  sim XML uses `GENERIC_STAR_TRACKER_PROVIDER`, not `_42_PROVIDER`; the thruster
  is disabled (`<thruster><enable>false</enable>` in `sc-mission-config.xml`),
  so the `generic-thruster-sim` exits early and nothing connects.
- Keep TT&C (4286) prefixes TIGHT: exactly `"SC[0].GPS[0].PosW"` +
  `"SC[0].GPS[0].VelW"` (count 2). Keep GNSS (4287) exactly `"SC[0].GPS[0].PosW"`
  (count 1). Do not widen.
- Keep per-line edit comments under ~100 chars.
- The Blackboard component needs a TX socket to `fortytwo:4285` with prefix
  `SC[0]` (socket count 18) to receive EPS-correlated truth data.
- Related FSW parsing requirement: the GNSS and TT&C data-point parsers must
  strip `[` and `]` from IPC value strings. See
  [GNSS/TT&C vector bracket parsing](gnss-ttc-vector-bracket-parsing.md).
</content>
