# Known issues, root causes, and fixes

This folder is the consolidated engineering record for the NOS3-DTU-EO1
testbed: every non-trivial bug that was diagnosed during bring-up, its root
cause, the fix that resolved it, and how the fix was verified. Each file
documents one issue (or one tightly related cluster) using a fixed structure:

- **Status:** Resolved, Mitigated, Open, or Constraint
- **Symptom:** what was observed
- **Root cause:** the underlying cause, with `path:line` references
- **Fix:** the change that resolved it
- **Verification:** how the fix was confirmed

The files are grouped by area. Open items and standing constraints are listed
at the end.

## Load-bearing invariants (do not revert without reading)

These configuration choices look innocuous but each one prevents a hard startup
failure. Reverting any of them breaks the simulation.

- [42 IPC socket constraints](dynamics-42-and-ipc/ipc-socket-constraints.md):
  Star Tracker (port 4282) and Thruster (port 4280) IPC entries must stay
  `OFF`; TT&C (4286) and GNSS (4287) prefixes must stay tight; per-line comments
  in `Inp_IPC.txt` must stay short.
- [GNSS/TT&C vector bracket parsing](dynamics-42-and-ipc/gnss-ttc-vector-bracket-parsing.md):
  the data-point parsers must strip `[` and `]`.
- [Do not add WSLg/X11 passthrough](dynamics-42-and-ipc/42-gui-windows-not-appearing.md):
  keep `.devcontainer/devcontainer.json` and `ci_launch.sh` aligned with upstream.
- [Two-level config sync](build-and-config/two-level-config-sync.md): always edit
  the source under `cfg/nos3_defs/`, then run `make config`; never hand-patch the
  generated `cfg/build/` copy.

## 42 dynamics and IPC

- [42 startup hang on Star Tracker IPC](dynamics-42-and-ipc/42-startup-hang-star-tracker-ipc.md)
- [42 process death from broad IPC prefixes](dynamics-42-and-ipc/42-broad-ipc-prefix-eagain-crash.md)
- [42 crash on long Inp_IPC comment](dynamics-42-and-ipc/42-ipc-comment-buffer-overflow.md)
- [GNSS/TT&C data points stay INVALID (unstripped vector brackets)](dynamics-42-and-ipc/gnss-ttc-vector-bracket-parsing.md)
- [42 GUI windows not appearing](dynamics-42-and-ipc/42-gui-windows-not-appearing.md)
- [42 IPC socket constraints (summary)](dynamics-42-and-ipc/ipc-socket-constraints.md)

## Build and configuration (cFS Draco / cFE 7.0.0)

- [Draco message-ID API migration](build-and-config/draco-cfe7-msgid-api-migration.md)
- [TOPICID_TO_MIDV macro redefinition](build-and-config/msgid-topicid-macro-redefinition.md)
- [Component msgid headers not on include path](build-and-config/component-msgid-headers-include-path.md)
- [CFE_PLATFORM_ES_MAX_APPLICATIONS bump](build-and-config/cpu1-max-applications-bump.md)
- [LC ADT/WDT table build errors](build-and-config/lc-table-build-errors.md)
- [SC RTS table build errors and type renames](build-and-config/sc-rts-table-build-errors.md)
- [Draco-era cFE/OSAL API removals](build-and-config/draco-legacy-cfe-api-removals.md)
- [configure.py duplicate-app and stale-copy bugs](build-and-config/configure-py-duplicate-app.md)
- [FSW build OOM from unbounded -j](build-and-config/build-oom-num-cpus-cap.md)
- [Two-level config sync](build-and-config/two-level-config-sync.md) (constraint)
- [Build and runtime are Docker-only](build-and-config/build-runtime-docker-only.md) (constraint)

## Flight-software runtime

- [NOS Engine bogus startup tick stalls timers](fsw-runtime/nos-engine-bogus-startup-tick.md)
- [WSL2 POSIX mqueue EAGAIN misclassified as fatal](fsw-runtime/wsl2-posix-mqueue-eagain.md)
- [Startup script load order (MD/MM before LC/SC)](fsw-runtime/startup-scr-md-mm-load-order.md)
- [SCH terminates on transient OS_SEM_FAILURE](fsw-runtime/sch-terminate-on-transient-sem-failure.md)
- [SCH schedule table remainder >= frequency](fsw-runtime/sch-schedule-table-remainder.md)
- [SBN scheduled but not loaded](fsw-runtime/sbn-scheduled-but-not-loaded.md)
- [LC sample-AP wakeup length truncation](fsw-runtime/lc-sample-ap-msg-length.md)
- [MGR init stall and command-pipe overflow](fsw-runtime/mgr-init-stall-and-cmd-pipe-overflow.md)
- [MGR HK MsgId clobbered by RestoreHkFile](fsw-runtime/mgr-hk-msgid-clobbered.md)
- [TO_LAB / TO pipe msg-limit floods](fsw-runtime/to-lab-pipe-msglimit-overflow.md)
- [Generic component default MsgLimit too low](fsw-runtime/component-default-msglimit.md)
- [SC RTS 004 rejected at boot](fsw-runtime/sc-rts4-rejected-at-boot.md)
- [DS file-create race on cold boot](fsw-runtime/ds-cold-boot-file-create-race.md)
- [iodriver PSP module not loaded](fsw-runtime/iodriver-psp-module-list.md)
- [PSP enables bus time after registering tick callback](fsw-runtime/psp-bus-time-before-tick-callback.md)
- [Comms blackout reworked to SAFE-mode downgrade](fsw-runtime/comms-blackout-safe-downgrade.md)
- [LC CDS persistence (warm-boot stall)](fsw-runtime/lc-cds-persistence-warm-boot.md)

## Simulator hardware models

- [Sim data-point first-tick stof/stod guards](sim-models/sim-datapoint-stof-guards.md)
- [EPS battery SOC stuck at ~100%](sim-models/eps-battery-soc-clamp.md)
- [EPS SOC hardcoded capacity divisor](sim-models/eps-soc-capacity-divisor.md)
- [EPS power-balance fields never coexist](sim-models/eps-power-balance-fields.md)
- [EPS static load model replaced with mode-based model](sim-models/eps-static-load-model.md)
- [EPS dead bus-voltage HK fields](sim-models/eps-dead-bus-voltage-fields.md)
- [Star tracker quaternion not normalised](sim-models/startracker-quaternion-not-normalised.md)
- [Reaction wheel momentum stuck at zero (ADCS PASSIVE)](sim-models/rw-momentum-zero-adcs-passive.md)
- [Reaction wheel momentum has no producer when FSW silent](sim-models/rw-momentum-no-producer.md)

## Telemetry and ELK pipeline

- [Kibana index-pattern field cache empty/stale](telemetry-elk/kibana-index-pattern-field-cache.md)
- [Kibana missing index-pattern saved object](telemetry-elk/kibana-missing-index-pattern.md)
- [Dashboard saved time range too wide for fresh index](telemetry-elk/dashboard-time-range-too-wide.md)
- [Lens rejects max() on a boolean field](telemetry-elk/lens-boolean-max-aggregation.md)
- [hk_decoded panels empty (@timestamp rewritten to sim epoch)](telemetry-elk/hk-decoded-timestamp-override.md)
- [hk_decoded double-ingested by wildcard input](telemetry-elk/hk-decoded-double-ingest.md)
- [GNSS HK dropped on NaN in JSON](telemetry-elk/gnss-hk-nan-json.md)
- [GNSS HK fields missing from index template](telemetry-elk/gnss-index-template-fields.md)
- [Truth42 numeric fields empty (grok mismatch)](telemetry-elk/truth42-grok-mismatch.md)
- [Benign cFS events misclassified as ERROR/CRITICAL](telemetry-elk/logstash-severity-misclassification.md)
- [SB sequence-gap wraparound false positives](telemetry-elk/sb-sequence-gap-wraparound.md)
- [Component "device already enabled" ERROR noise](telemetry-elk/device-enable-already-enabled-noise.md)
- [HS CPU utilization sentinel on Linux PSP](telemetry-elk/hs-cpu-utilization-sentinel.md)
- [HS resets-performed decoded at wrong offset](telemetry-elk/hs-resets-performed-offset.md)
- [Logstash /dev/null sincedb replay artifact](telemetry-elk/logstash-sincedb-replay.md)

## Capture and launch

- [omni_logs freeze (SIGHUP and reattach guard)](capture-and-launch/sim-log-capture-freeze.md)
- [Launch architecture: headless tmux replaces X11 scripts](capture-and-launch/launch-architecture-headless.md)
- [make launch needs a TTY](capture-and-launch/make-launch-needs-tty.md)
- [ELK network prerequisite and port remap](capture-and-launch/elk-network-and-ports.md)

## GNSS ground-station and security PoC notes

- [GNSS GS ping commands never reach FSW](fsw-runtime/gnss-gs-ping-not-reaching-fsw.md)
- [GNSS GS responder echo timeout too short](fsw-runtime/gnss-gs-responder-timeout.md)
- [GNSS drift PoC compounding and time dilation](sim-models/gnss-drift-poc-compounding.md)

## Open items

- [HS_SYSMON CPU-util producer silent](telemetry-elk/open-hs-sysmon-producer-silent.md)
- [EPS temperature HK slot mixup](sim-models/open-eps-temperature-slot.md)
- [eps_solar_array_enabled is a charge-allow flag, not sunlight](sim-models/open-eps-solar-array-flag.md)
- [EPS HK decoder coverage gap](sim-models/open-eps-hk-decoder-gap.md)

## RTEMS sibling testbed

- [RTEMS-to-cFS port ledger summary](build-and-config/rtems-port-ledger-summary.md)
</content>
