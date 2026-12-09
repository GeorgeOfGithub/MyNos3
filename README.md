# NOS3-DTU-EO1
## A CubeSat Supply-Chain Security Testbed

*60% of the time... it works EVERY time.*

---

A DTU bachelor-thesis fork of NASA's [NOS3 (NASA Operational Simulator
for Space Systems)](https://github.com/nasa/nos3), hosting a faithful,
end-to-end simulation of an Earth-observation CubeSat in low Earth
orbit. The fork adds three custom flight-software apps, two newly
integrated cFS apps with hardware-bus simulators, a custom telemetry
ingestion pipeline (Elasticsearch + Logstash + Kibana), and 15 curated
Kibana dashboards. Together these turn a stock spacecraft simulator
into an instrumented testbed for studying supply-chain attacks against
satellite software.

The flight binary running inside the simulation is the same binary that
would fly. The bus traffic looks like real I2C / SPI / CAN / UART
hardware traffic. The orbit is propagated by NASA Goddard's open-source
[42](https://software.nasa.gov/software/GSC-16720-1) dynamics simulator
on a realistic two-line-element. Anything an attacker positioned
somewhere along the supply chain (a hardware-bus simulator vendor, a
flight-software dependency, a build-time configuration generator, a
ground-software command path) does shows up in telemetry the same way
it would on orbit.

---

## Table of contents

- [Mission profile: NOS3-DTU-EO1](#mission-profile-nos3-dtu-eo1)
- [Architecture at a glance](#architecture-at-a-glance)
- [What this fork adds over upstream NOS3](#what-this-fork-adds-over-upstream-nos3)
- [Quick start](#quick-start)
- [What runs when you hit launch](#what-runs-when-you-hit-launch)
- [Telemetry and logging pipeline](#telemetry-and-logging-pipeline)
- [Kibana dashboards](#kibana-dashboards)
- [Save and replay a run](#save-and-replay-a-run)
- [Repository layout](#repository-layout)
- [Further reading: thesis documentation](#further-reading-thesis-documentation)
- [Acknowledgements and license](#acknowledgements-and-license)

---

## Mission profile: NOS3-DTU-EO1

`NOS3-DTU-EO1` (Earth Observation 1) is a single-spacecraft mission
operated by a simulated DTU mission control centre. The platform is a
CubeSat-class spacecraft in low Earth orbit, configured to overfly
Denmark on a regular cadence.

| Element | Value | Source |
|---|---|---|
| Orbit type | Low Earth Orbit | `nos3/cfg/InOut/Orb_LEO.txt` |
| Inclination | 60 deg | `nos3/cfg/InOut/Orb_LEO.txt` |
| RAAN | 346 deg | `nos3/cfg/InOut/Orb_LEO.txt` |
| True anomaly at epoch | 61.6 deg | `nos3/cfg/InOut/Orb_LEO.txt` |
| Ground stations | Svalbard (SvalSat), DTU Lyngby | 42 ground-station table |
| Operational modes | `SAFE`, `SCIENCE` | `mgr` app (`components/mgr/`) |
| Communications | CCSDS frames over a CryptoLib-protected RF link | `gsw/cosmos/` and `components/cryptolib/` |

The Mission Manager app (`mgr`) is the authoritative source for the
current spacecraft mode. It boots in `SAFE`, transitions to `SCIENCE`
on operator command (`MGR_SET_MODE_CC`), and persists its mode across
power cycles via a small file written through the cFS file API.
Mode-based policies in `mgr` gate which sensor commands are dispatched
in each mode.

The full mission deep-dive (orbit chain, IPC port map, function-call
traces, glossary, verification procedures) lives at
[`docs/missions/NOS3-DTU-EO1-mission-implementation.md`](docs/missions/NOS3-DTU-EO1-mission-implementation.md).

---

## Architecture at a glance

The testbed is structured as five horizontal layers. Each layer runs
in its own set of Docker containers and has its own deep-dive in
[`docs/thesis/`](docs/thesis/).

| Layer | Purpose | Containers | Source |
|---|---|---|---|
| 1. Dynamics | Propagates orbit and attitude; emits ground-truth state | `sc01-fortytwo` | `~/.nos3/42/` |
| 2. Hardware-bus simulators | One container per simulated component; emulates I2C, SPI, CAN, UART traffic | `sc01-generic-eps-sim`, `sc01-generic-tt_c-sim`, `sc01-generic-gnss-sim`, `sc01-generic-imu-sim`, ... | `nos3/components/<name>/sim/` |
| 3. Flight software | Runs the cFS binary plus all loaded apps | `sc01-nos-fsw` | `nos3/fsw/` and `nos3/components/<name>/fsw/cfs/` |
| 4. Ground software | Operator console; CCSDS commands and telemetry over CryptoLib (SDLS) | `cosmos-openc3-operator-1` | `nos3/gsw/cosmos/` |
| 5. Telemetry analysis | Tails Software Bus and simulator logs; indexes structured documents; renders dashboards | `nos3-draco-elasticsearch`, `nos3-draco-logstash`, `nos3-draco-kibana` | `nos3/elk/` |

The container topology, network membership, and trust boundaries are
captured in figures F1, F2, and F8 of the thesis figure set
([`docs/thesis/02-architecture.md`](docs/thesis/02-architecture.md)).

---

## What this fork adds over upstream NOS3

Five categories of divergence, each with a deep-dive under
[`docs/thesis/`](docs/thesis/) or [`docs/`](docs/):

1. **Custom flight-software apps.**
   - [`mgr`](nos3/components/mgr/) (Mission Manager): tracks the
     spacecraft mode (`SAFE` / `SCIENCE`), persists state across
     reboots, and uses the cFS Draco computed-MID API to dispatch
     mode-gated sensor commands.
   - [`beacon_app`](nos3/components/) (when present): a small,
     ground-commandable ping/pong telemetry app used as a baseline
     for telemetry-injection experiments.
   - [`noisy_app`](nos3/components/) (when present): an
     EPS-housekeeping spoofing payload that simulates a tampered
     hardware component reporting falsified state.

2. **Newly added cFS apps with hardware simulators.**
   - [`generic_tt_c`](nos3/components/generic_tt_c/) (telemetry and
     telecommand): wired into the cFE startup script, the 42 IPC
     port map (port 4286), and the Logstash filter set.
   - [`generic_gnss`](nos3/components/generic_gnss/) (GNSS receiver):
     wired into the cFE startup script, the 42 IPC port map (port
     4287), and the Logstash filter set.

3. **Telemetry ingestion pipeline (ELK).** Logstash tails the
   Software-Bus god-view JSON and the per-component simulator logs,
   parses them into structured fields, and writes time-stamped
   documents to Elasticsearch. Kibana renders 15 curated dashboards
   (see [Kibana dashboards](#kibana-dashboards)). Pipeline detail in
   [`docs/thesis/05-elk/`](docs/thesis/05-elk/).

4. **Mission profile and ground stations.** The active orbit in
   `nos3/cfg/InOut/Orb_LEO.txt` is tuned for Denmark overfly. Two
   ground stations were added to the 42 station table: Svalbard
   (SvalSat) and DTU Lyngby.

5. **Load-bearing hardening.** A first-tick `std::stof` empty-string
   crash that took out the entire ADCS sensor cluster
   (`generic_adcs`, `generic_reaction_wheel`, `generic_imu`,
   `generic_mag`, `generic_css`) was fixed; the EPS load model was
   extended; the 42 IPC port map carries two safety invariants
   (`OFF` on the unused star-tracker and thruster ports, tight
   string prefixes on the TT&C and GNSS ports to avoid 42's TCP
   send-buffer backpressure). Each fix has its own deep-dive in
   [`docs/thesis/04-apps/`](docs/thesis/04-apps/).

The authoritative divergence list, generated against the import
baseline commit, is at
[`docs/thesis/07-customizations-vs-upstream.md`](docs/thesis/07-customizations-vs-upstream.md).

---

## Quick start

### Prerequisites

| Requirement | Tested with | Notes |
|---|---|---|
| Linux x86_64 host | Ubuntu 22.04, Debian 12, WSL2 with Docker Desktop | macOS and native Windows are not supported. |
| Docker Engine | 24.x or 25.x | The build runs entirely inside containers. |
| `git`, `make`, `curl`, `python3` | Distribution defaults | Host-side prerequisites only. |
| Free disk | ~30 GB | Roughly 8 GB images, 5 GB build artefacts, the rest for telemetry indices and saved runs. |

A devcontainer at `.devcontainer/devcontainer.json` ships the toolchain
image and the WSLg X11 forward needed by 42's GUI windows. It is the
recommended development environment but not required for headless runs.

### The four-command run path

All `make` commands run from the `nos3/` subdirectory.

```bash
cd nos3
make config        # Generate cfg/build/ from cfg/nos3-mission.xml
make prep          # Pull Docker images, stage the 42 dynamics simulator
make               # Build flight software, simulators, and ground software
make launch        # Start the full stack: FSW + sims + 42 + GSW + ELK
```

`make` is idempotent. `make config` is rerun automatically by the `all`
target the first time you build; subsequent builds reuse `cfg/build/`.

### Optional launch variants

```bash
make cosmos-gui    # Same as launch, but with the COSMOS Launcher GUI (X11 required)
make ci-launch     # Headless variant for CI; no GUI windows; runs system tests
```

After `make launch`, the relevant URLs are:

- COSMOS operator console: opened as a desktop GUI by `make cosmos-gui` (the headless `make launch` runs COSMOS without a UI)
- Kibana telemetry dashboards: `http://localhost:5603/`
- Elasticsearch (raw API): `http://localhost:9202/`
- 42 GUI windows: 42 Cam, 42 Map, 42 Unit Sphere Viewer (on the host display)

The ELK ports and container/network names are parameterized in
[`nos3/elk/.env`](nos3/elk/.env) (`ES_PORT=9202`, `KIBANA_PORT=5603`); the
remap lets this stack coexist with a default-port ELK on the same host.

### Tear down

```bash
make stop          # Stop containers, keep build artefacts
make clean         # Also remove cfg/build/ and the FSW / sim / GSW build trees
make uninstall     # Also remove Docker containers and images
```

The full clone-to-launch reproducibility guide, including verification
checkpoints for each phase, is at
[`docs/thesis/01-reproducibility.md`](docs/thesis/01-reproducibility.md).

---

## What runs when you hit launch

After `make launch` completes, roughly 10 containers are running and
six concurrent activities are live:

1. The cFE binary boots inside `sc01-nos-fsw`, loads ~30 cFS apps from
   `fsw/build/exe/cpu1/cf/`, and starts the Software Bus.
2. The Mission Manager (`mgr`) restores its persisted mode from
   `data/mgr.bin`; if no file is present, it boots `SAFE`.
3. The 42 dynamics container propagates the EO1 orbit at 100 Hz and
   emits ground-truth state on TCP sockets (one socket per IPC port
   in `nos3/cfg/InOut/Inp_IPC.txt`).
4. The hardware-bus simulators (EPS, GNSS, TT&C, ADCS, reaction
   wheel, IMU, magnetometer, CSS, FSS, torquer, radio, ...) connect
   to their respective 42 sockets, derive sensor outputs, and
   publish them on the simulated buses.
5. The COSMOS ground software listens for operator commands at the
   uplink port and renders telemetry from the downlink port. CCSDS
   frames are wrapped by CryptoLib (SDLS) on both directions.
6. The ELK stack indexes Software Bus traffic and per-component
   simulator logs in real time, populating the time-partitioned
   index pattern `nos3-telemetry-*`.

Operator commands flow `COSMOS UI -> CryptoLib encrypt -> CI/CI_LAB
-> SB inject -> target app handler`. Telemetry runs the same path in
reverse via `TO_LAB`. The full GSW path with byte-level CCSDS frame
annotation is in
[`docs/thesis/03-communication/05-fsw-to-gsw.md`](docs/thesis/03-communication/05-fsw-to-gsw.md).

---

## Telemetry and logging pipeline

The DTU additions sit on top of NOS3's existing logs. Two log sources
are tailed by Logstash on launch:

| Source | Producer | Logstash tag | What it contains |
|---|---|---|---|
| `nos3/attack_logs/cfs_god_view.json` | `scripts/passive_listener.py` (passive CCSDS capture; legacy `god_view_capture.py` when `NOS3_LEGACY_LOGGER=1`) | `software_bus` | One JSON document per Software Bus packet, with `msg_id`, `msg_name`, `sequence`, payload bytes, and timestamp. |
| `nos3/omni_logs/*.log` | `scripts/sim_logs_capture.sh`, `scripts/cfs_evs_capture.sh`, `scripts/cpu_monitor.sh` | `system_log` | Per-component simulator logs and the cFS Event Services stream, parsed into `subsystem`, `log_level`, `sim_component`, `sim_message`. |

The Logstash filter at [`nos3/elk/logstash.conf`](nos3/elk/logstash.conf)
extracts named numeric fields ready for Kibana visualisation, including:

- **EPS**: `eps_solar_power_w`, `eps_power_used_w`, `eps_battery_wh`, `eps_battery_mv`, `eps_battery_soc_pct`, `eps_solar_array_enabled`
- **GNSS / GPS**: `gps_lat`, `gps_lon`, `gps_alt`, `gps_ecef_x/y/z`, `gps_abs_time`
- **ADCS cluster**: `rw_momentum`, `imu_gyro_x/y/z`, `imu_acc_x/y/z`, `mag_x/y/z`, `st_q0..q3` (star tracker quaternion)
- **OBC**: `TOTAL_CPU_PCT`, `CPU_PCT`, `NUM_PIDS`, `CMDCOUNTER`, `ERRCOUNTER`
- **Mission**: `mgr_mode`, `spacecraft_mode_name`, `pingcounter` (beacon)
- **Attack overlays**: `attack_armed`, `attack_loaded`, `attack_trigger_ping`, `noisy_app_spam_target`

Documents are written to time-partitioned indices
`nos3-telemetry-YYYY.MM.DD`. The index template at
[`nos3/elk/index_template.json`](nos3/elk/index_template.json) declares
the field types and lifecycle.

End-to-end pipeline detail (every grok pattern, every mutator, the
mapping rules, the daily rollover behaviour) is in
[`docs/thesis/05-elk/`](docs/thesis/05-elk/).

---

## Kibana dashboards

Kibana lives at `http://localhost:5603/` after `make launch`. The 15
dashboards below ship pre-built; the source is the Python builder at
[`nos3/elk/build_kibana_dashboards.py`](nos3/elk/build_kibana_dashboards.py),
the artefact is
[`nos3/elk/dashboards/nos3-eo1-dashboards.ndjson`](nos3/elk/dashboards/nos3-eo1-dashboards.ndjson).

### Mission overview

| Dashboard | What it shows |
|---|---|
| `NOS3 Mission: Denmark` | Ground track over Denmark, mode timeline, current ground-station contact. The headline mission view. |
| `NOS3 Standard Mission Validation` | Cross-component liveness: HK rate per app, EPS state of charge, GPS altitude, EVS event rate, attack-tag overlays. |
| `NOS3 Standard Telemetry Overview` | Per-component HK panel grid. Confirms every subsystem is publishing. |
| `Spacecraft Mode Changes` | Mode timeline derived from the MGR mode-change Logstash tagger. |

![NOS3 Mission: Denmark dashboard](docs/screenshots/mission-denmark.png)

*Figure: ground track and mission state during a Denmark overfly. The mode timeline below the map shows the autonomous SAFE-to-SCIENCE transition.*

![NOS3 Standard Mission Validation dashboard](docs/screenshots/mission-validation.png)

*Figure: end-to-end mission liveness. HK rate per component, battery state of charge, GPS altitude, and the attack-tag overlay row.*

![NOS3 Standard Telemetry Overview dashboard](docs/screenshots/telemetry-overview.png)

*Figure: per-component HK panel grid. Used by the operator to confirm every cFS app is publishing.*

### Subsystem health

| Dashboard | What it shows |
|---|---|
| `NOS3 EO1: ADCS Health` | Reaction-wheel momentum, IMU rates, MAG vector, CSS sun vector, ADCS-app-internal mode. |
| `NOS3 EO1: FSW Health` | cFE liveness, app-table population, EVS severity distribution. |
| `NOS3 EO1: Power Budget` | Solar input vs load vs battery state of charge vs eclipse / sun arc. |
| `NOS3 EO1: GNSS-to-GS Validation` | GNSS-to-ground-station validation gate for the Denmark overfly window. |
| `NOS3 EO1: TT&C Downlink Validation` | TT&C downlink state ratios per minute; beacon ping/pong round-trip. |
| `Sensor Ground Truth Overview` | Side-by-side comparison of sensor outputs against 42's ground-truth state. |
| `FSW vs Sim Cross-Reference` | Cross-reference FSW-reported telemetry against the simulator's published state for every component. |

![NOS3 EO1: Power Budget dashboard](docs/screenshots/power-budget.png)

*Figure: solar input, load, and battery SoC across an orbit. Eclipse arcs and sun arcs are visible as the SoC sawtooth.*

![NOS3 EO1: ADCS Health dashboard](docs/screenshots/adcs-health.png)

*Figure: attitude determination and control telemetry. Reaction-wheel momentum per wheel, IMU rates, MAG vector, CSS sun vector, all on a shared time axis.*

### cFS service health

| Dashboard | What it shows |
|---|---|
| `HK Telemetry Flow (Housekeeping App)` | Aggregated HK packet flow through the cFS HK app. |
| `HS CPU Monitor (Health & Safety App)` | CPU utilisation per app as reported by HS; flags apps over budget. |
| `OBC Performance Monitor (A: CPU Budget / B: SCH Health / C: TIME)` | Three-panel onboard-computer view: CPU budget, scheduler tick health, TIME service drift. |

### Research

| Dashboard | What it shows |
|---|---|
| `Thesis: Cyber-Physical Attack Radar` | Phase-tagged supply-chain attack overlay: attack-armed events, EPS HK spoofing, MM table-overwrite traces, noisy_app spam targeting, GPS-to-LC bridge events. |

![Thesis: Cyber-Physical Attack Radar dashboard](docs/screenshots/attack-radar.png)

*Figure: cyber-physical attack radar. Each attack scenario from the thesis research phases registers a tagged event row that aligns against the spacecraft state at the time of the intervention.*

Per-panel detail (data view, query, visualisation type, attack signal)
is in
[`docs/thesis/05-elk/03-kibana-dashboards.md`](docs/thesis/05-elk/03-kibana-dashboards.md).

---

## Save and replay a run

Captured runs are reproducible without re-running the simulation. Logs
plus the Software-Bus god-view JSON are archived to `~/nos3_runs/<label>/`,
and ELK can re-ingest them into fresh indices on demand.

```bash
make save-run RUN_LABEL=my_attack_scenario   # Archive current run, then stop
make load-run RUN=my_attack_scenario         # Re-ingest into ELK; sim stays off
```

`save-run` captures the git commit hash in the run's `metadata.txt` so
the exact code state is recoverable. `load-run` deletes the live
telemetry indices, copies the saved logs back into `omni_logs/` and
`attack_logs/`, restarts Logstash, and refreshes Kibana's index-pattern
field cache. The workflow is the one used to reproduce thesis attack
scenarios on a clean stack.

---

## Repository layout

```
.
|-- README.md                                   # this file
|-- .devcontainer/                              # VSCode devcontainer with the toolchain image
|-- docs/
|   |-- thesis/                                 # thesis document set (architecture, ELK, apps, ...)
|   |   `-- known-issues/                       # consolidated engineering record: bugs, root causes, fixes
|   |-- missions/                               # canonical mission deep-dive
|   |-- security/                               # threat analysis and proof-of-concept notes
|   |-- cfs-resource-limits/                    # per-app resource-limit reference
|   |-- screenshots/                            # README screenshots (drop PNGs here)
|   `-- ...                                     # protocol-stack and telemetry reference notes
|-- nos3/
|   |-- Makefile                                # top-level build entry point
|   |-- cfg/                                    # mission XML, IPC port map, generated cfg/build/
|   |-- components/                             # per-hardware-component cFS apps + simulators
|   |   |-- mgr/                                # DTU custom: Mission Manager
|   |   |-- generic_tt_c/                       # DTU added: TT&C cFS app + sim
|   |   |-- generic_gnss/                       # DTU added: GNSS cFS app + sim
|   |   `-- ...                                 # cryptolib, generic_eps, generic_adcs, ...
|   |-- fsw/                                    # cFS / cFE source and build artefacts
|   |-- gsw/                                    # ground software (cosmos / openc3 / yamcs / ait)
|   |-- sims/                                   # NOS Engine, time driver, common sim helpers
|   |-- scripts/                                # build, launch, capture scripts
|   |-- elk/                                    # Logstash, Elasticsearch index template, Kibana dashboards
|   |-- attack_logs/                            # cfs_god_view.json (live; populated at runtime)
|   `-- omni_logs/                              # *.log per-component simulator logs (live)
`-- scripts/                                    # repo-root helpers
```

---

## Further reading: thesis documentation

The repository carries a complete thesis document set. The reading
order is:

1. [`docs/thesis/00-overview.md`](docs/thesis/00-overview.md): thesis framing, supply-chain attack model, what NOS3 is, what DTU added.
2. [`docs/thesis/01-reproducibility.md`](docs/thesis/01-reproducibility.md): phase-by-phase clone-to-launch guide, mapped to the Makefile targets.
3. [`docs/thesis/02-architecture.md`](docs/thesis/02-architecture.md): containers, processes, networks, trust boundaries.
4. [`docs/thesis/03-communication/`](docs/thesis/03-communication/): one document per communication layer (host-and-containers, FSW Software Bus, FSW-to-sim, sim-to-42, FSW-to-GSW, telemetry-to-ELK).
5. [`docs/thesis/04-apps/`](docs/thesis/04-apps/): per-app deep-dives for every DTU-altered cFS app (EPS, ADCS cluster, TT&C, GNSS, MGR, beacon, ...).
6. [`docs/thesis/05-elk/`](docs/thesis/05-elk/): the ELK telemetry pipeline, end-to-end (filters, mappings, dashboards, build and load).
7. [`docs/thesis/07-customizations-vs-upstream.md`](docs/thesis/07-customizations-vs-upstream.md): the authoritative divergence list against the import baseline.
8. [`docs/thesis/09-glossary.md`](docs/thesis/09-glossary.md): acronyms, message identifiers, key terms.

For a packet-level reference of every MID byte layout and the FSW
function bodies behind the pipeline, the canonical source is
[`docs/missions/NOS3-DTU-EO1-mission-implementation.md`](docs/missions/NOS3-DTU-EO1-mission-implementation.md).

---

## Acknowledgements and license

This testbed builds on three NASA open-source projects:

- **[NOS3](https://github.com/nasa/nos3)**: NASA's Operational
  Simulator for Space Systems, developed at the Katherine Johnson
  Independent Verification and Validation Facility. Licensed under
  the NASA Open Source Agreement (NOSA) v1.3. Upstream README is
  preserved at [`nos3/README.md`](nos3/README.md).
- **[core Flight System (cFS)](https://github.com/nasa/cFS)**:
  NASA's reusable flight-software framework, developed at Goddard
  Space Flight Center.
- **[42](https://software.nasa.gov/software/GSC-16720-1)**: NASA
  Goddard's open-source spacecraft dynamics simulator.

DTU additions in this fork (the ELK pipeline, custom cFS apps,
mission profile, ground-station table additions, hardening fixes,
thesis documentation) are subject to the existing repository license.
The accompanying thesis text is the authors' own work.

The fork is maintained as a research artefact for a DTU bachelor
thesis on supply-chain attacks in satellite systems. It is not an
official NASA product. For upstream NOS3 issues and feature requests,
see the [NASA NOS3 issue tracker](https://github.com/nasa/nos3/issues).
