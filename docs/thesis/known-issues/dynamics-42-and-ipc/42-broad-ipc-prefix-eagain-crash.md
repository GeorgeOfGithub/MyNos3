# 42 process death from broad IPC prefixes (EAGAIN on non-blocking socket)

**Status:** Resolved

**Symptom:** After adding new TX server IPC entries for TT&C (port 4286), GNSS
(port 4287), and Blackboard (port 4285) with broad field prefixes, the
`sc01-fortytwo` container exits with code 1 within seconds. `docker logs
sc01-fortytwo` shows ~142,929 mostly-blank lines (one trailing `printf("\n")`
per tick) terminated by `Error writing to socket in WriteToSocket.` and
`Exited (1)`.

**Root cause:** `Inp_IPC.txt` sets `AllowBlocking=FALSE` for every entry, so
`/home/vscode/.nos3/42/Source/iokit.c:217` makes 42 server sockets `O_NONBLOCK`.
With broad prefixes (`"SC"` + `"Orb"`), `WriteToSocket`
(`.../42/Source/AutoCode/TxRxIPC.c:7-471`) builds a ~5 KB message per 100 Hz
tick per socket. The sim consumers read byte-by-byte via `rgetc`
(`read(fd,&buf,1)` per byte) in
`nos3/sims/sim_common/src/sim_data_42socket_provider.cpp:218-230` and cannot
drain the kernel TCP send buffer fast enough. When a buffer fills, `write()`
returns -1 (EWOULDBLOCK) and 42 has no EAGAIN handling: `TxRxIPC.c:464-468` does
`if (Success < 0) { printf(...); exit(1); }`.

**Fix:** Tightened the prefixes in `nos3/cfg/InOut/Inp_IPC.txt` (and the build
copy `cfg/build/InOut/Inp_IPC.txt`): TT&C lists exactly `"SC[0].GPS[0].PosW"` +
`"SC[0].GPS[0].VelW"` (count 2); GNSS lists exactly `"SC[0].GPS[0].PosW"`
(count 1). This drops the per-tick payload on those sockets from ~5 KB to ~150 B
and keeps 42 alive. These tight prefixes are load-bearing and must not be
widened back to `"SC"` / `"Orb"`.

**Verification:** After rebuild and `make launch`, `sc01-fortytwo` stayed `Up`
and stable past 5 minutes; `nos3-truth42.log` continued streaming valid PosW
values; TT&C and GNSS logs showed live data.

Recommended follow-ups (not blocking): replace the byte-by-byte `rgetc`/`rgets`
reader in `sim_data_42socket_provider.cpp` with a buffered reader, and/or patch
42's `WriteToSocket` to retry on EAGAIN or grow the kernel send buffer via
`setsockopt`.
</content>
