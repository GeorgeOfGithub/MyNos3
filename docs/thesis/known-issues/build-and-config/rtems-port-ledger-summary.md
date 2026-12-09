# RTEMS-to-cFS port ledger: decisions relevant to this testbed

**Status:** Resolved

**Symptom:** A sibling RTEMS+ZTA testbed co-evolved from a fresh import of this
cFS repo, producing a 302-file tree diff. The task was to port genuine,
platform-agnostic engineering fixes into this cFS testbed without dragging in
RTEMS-platform or zero-trust (ZTA) code. (A full 302-file disposition ledger
existed - PORT / PORT-PARTIAL / RECONCILE / FLAG / SKIP-RTEMS / SKIP-ZTA /
MODE-ONLY - and is not reproduced here.)

**Root cause:** The two repos share no git ancestry, so the port was driven by
classifying the tree diff file-by-file rather than cherry-picking. Many "RTEMS
changes" were already present in cFS (co-evolution), shrinking the
genuinely-missing set.

**Fix (decisions with lasting relevance to this cFS testbed):**
- Ported as general robustness fixes: EPS battery-voltage nominal default to
  avoid spurious cold-boot SAFE; EPS i2c-status check before parsing; IMU CAN
  boot-race (reject undersized/half-zero frames) and zero-init rate arrays;
  radio drop of non-CFE/zero-MID proxy reads (SB-flood); bounded non-blocking 42
  connect with timeout in `sim_data_42socket_provider.cpp` (sim startup-race);
  SC/LC dispatch MID-recompute hardening; cold-start SAFE-chain boot-race fixes
  (`sc_rts001.c`, `lc_def_adt.c`); unused-include cleanups; `ComponentSettings.cmake`
  gating gcov behind `ENABLE_UNIT_TESTS`.
- ELK identity is load-bearing for this testbed: `nos3/elk/.env` keeps cFS
  values `nos3-draco` / ES 9202 / Kibana 5603 (the RTEMS sibling used
  `nos3-rtems` / 9201 / 5602).
- PoC attacks ported as pure attacks with the ZTA measurement harness and
  SB_ACL coupling stripped. Notably the GNSS direct-memory spoof in noisy_app:
  cFS loads apps `RTLD_LOCAL`, so an `extern GENERIC_GNSS_AppData` does not
  link; replaced with a runtime `dlopen(RTLD_NOLOAD)+dlsym` resolver in
  `noisy_app.c`, with CMakeLists linking `${CMAKE_DL_LIBS}` and defining
  `_GNU_SOURCE`.
- Deliberately NOT ported: all RTEMS-platform files (OSAL `generic-rtems` BSP,
  PSP pc-rtems, i686-rtems5 toolchain, QEMU launch/relay, hwlib `rtems_udp`);
  all ZTA files (`sb_acl`, `zta_watchdog`, ZTA ELK/dashboards, the SB API
  publish/subscribe gate hooks); the `.devcontainer.json`/`ci_launch.sh` X11
  files (must track upstream); the novatel_oem615 UDP-reassembly rewrite
  (risky on cFS UART); GNSS GSW PING_SEQ byte-swap removal (only safe with a
  paired FSW endianness change); and ~110 exec-bit-only files.

**Verification:** Full `make` (FSW + sims + GSW) exited 0; all component apps
including the ported noisy_app GNSS-spoof and IMU covert-channel guard compiled
and linked; every `lib*_sim.so` installed; CryptoLib built 100%. Residual
code/config diff between testbeds is now RTEMS-platform + ZTA + deferred docs
only.
</content>
