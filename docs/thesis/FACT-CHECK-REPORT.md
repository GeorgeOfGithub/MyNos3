# Fact-check report

This report records the repo-wide fact-check of the documentation against the
actual code, performed during the pre-thesis cleanup. It lists what was
corrected in place, what remains as known doc-debt, and what could not be
verified statically. Use it to decide what to trust when writing the thesis
setup chapter.

## Corrected in place

### README.md
- ELK ports: Kibana `5601` to `5603`, Elasticsearch `9200` to `9202` (real
  values from `nos3/elk/.env`). Added a note that the ports are parameterized.
- Container names in the architecture table corrected to the real runtime
  names: `nos3-fsw` to `sc01-nos-fsw`; sim prefixes `nos3-` to `sc01-`;
  `nos3-cosmos` to `cosmos-openc3-operator-1`; ELK `nos3-*` to `nos3-draco-*`.
- COSMOS console: removed the unverifiable `http://localhost:2902/` URL. The
  default `make launch` runs COSMOS headless (no web UI); the GUI is opened by
  `make cosmos-gui`. No `2902` port exists in the launch scripts.
- Telemetry producer: the default god-view producer is
  `scripts/passive_listener.py`; `god_view_capture.py` is legacy-only
  (`NOS3_LEGACY_LOGGER=1`).
- ADCS field list: `imu_rate_x/y/z` to `imu_gyro_x/y/z` (+ `imu_acc_x/y/z`),
  `mag_field_x/y/z` to `mag_x/y/z`, removed the non-existent `css_svn_x/y/z`,
  added `st_q0..q3`.
- Repository-layout tree: removed the deleted `debug/` entry; added
  `known-issues/`, `security/`, `cfs-resource-limits/`.

### docs/thesis/05-elk/
- `03-kibana-dashboards.md`: `mag_field_x/y/z` to `mag_x/y/z`, `imu_rate_x/y/z`
  to `imu_gyro_x/y/z`, `ttc_link_state` to `link_state`, `truth_q0` to
  `t42_q0`, the dashboard query discriminator `event.dataset` to `type.keyword`
  (3 occurrences), `mgr_boot_counter` to `spacecraft_mode`, and `css_svn_x/y/z`
  annotated as mapped-but-not-populated.
- `01-logstash-filters.md`: truth-state fields `truth_pos/vel_x/y/z`,
  `truth_q0..q3` to `t42_*`; mode-name aliases corrected to `SAFE`,
  `SAFE_REBOOT`, `SCIENCE`, `SCIENCE_REBOOT`, `OTHER`.
- `02-elasticsearch-mappings.md`: `in_denmark_box` and `in_science_mode`
  `boolean` to `integer`; `last_ping_time` `date` to `long` (match
  `index_template.json`).

### docs/thesis/04-apps/
- `mgr.md`: command MID `0x19F8` to `0x18F8`, HK MID `0x09F8` to `0x08F8`
  (MGR uses the heritage 0x1800/0x0800 base, not the 0x1900 component base);
  corrected the macro-base pointer accordingly.
- `reaction_wheel.md`: HK MID `0x0992` to `0x0993`.
- `gnss.md`, `tt_c.md`: header path `fsw/platform_inc` to `fsw/cfs/platform_inc`.

### CLAUDE.md
- ELK ports corrected to 5603/9202; network `nos3-core` to `nos3-draco-core`.

## Verified correct (no change needed)
- All documented `make` targets exist (config, prep, all, fsw, sim, gsw, launch,
  cosmos-gui, ci-launch, stop, clean, uninstall, save-run, load-run, test-fsw,
  start-elk, refresh-kibana-fields, code-coverage).
- `.env` values (`COMPOSE_PROJECT_NAME=nos3-draco`, `ES_PORT=9202`,
  `KIBANA_PORT=5603`, `NETWORK_NAME=nos3-draco-core`).
- Dashboard count "15" matches `nos3-eo1-dashboards.ndjson`; all 15 README
  dashboard titles match the ndjson titles.
- The CCSDS MID quick-reference ranges (EPS 0x191A-0x191B, Novatel
  0x1870-0x1871, Reaction Wheel 0x1992-0x1993, Radio 0x1930-0x1931, ADCS
  0x1940-0x194F, Sample 0x18FA-0x18FB) all match the component headers.
- Per-app MIDs in `eps.md`, `gnss.md`, `tt_c.md`, `adcs.md` are correct.
- IPC ports (TT&C 4286, GNSS 4287, Thruster 4280 OFF, Star Tracker 4282 OFF)
  match `Inp_IPC.txt`, with the documented tight prefixes.

## Known doc-debt (recommended follow-up, not yet fixed)
These are stale but not actively misleading on a single fact; they need a
section-level rewrite that is best done by the thesis author:

- **05-elk two-dashboard narrative.** `00-pipeline.md`, `03-kibana-dashboards.md`,
  and `04-build-and-load.md` describe the testbed as shipping two "Standard"
  dashboards. The builder (`build_kibana_dashboards.py`) now defines ~20
  dashboards + 1 saved search and ships 15 in the ndjson. The narrative should
  be updated to the current model.
- **04-build-and-load.md step 6** claims `build_kibana_dashboards.py` exports the
  ndjson; it does not (it POSTs saved objects to a live Kibana). The ndjson is
  maintained separately. Correct or remove that step.
- **Stale line numbers and file sizes** throughout `05-elk/*` (e.g. "logstash.conf
  ~1316 lines" vs actual ~1548; "build script ~1585 lines" vs ~3500). These
  drift on every edit; consider removing hard line/size citations.
- **`mgr_boot_counter`** (03-kibana) was renamed to `spacecraft_mode` as the
  nearest real MGR HK field; confirm the intended panel.

## Code observation (not a doc bug)
- `mgr_app.c:35` hardcodes `MGR_NOVATEL_CMD_MID 0x1970` (0x1900 base), but the
  novatel_oem615 app subscribes at the heritage `0x1870`
  (`novatel_oem615_msgid_values.h:5`). MGR's enable broadcast to the GNSS
  receiver may therefore not be delivered. The per-app docs faithfully quote the
  source, so this is a possible code bug rather than a doc error. Worth a check.
- Network-name split: `nos3/elk/.env` parameterizes the ELK compose network as
  `nos3-draco-core`, while `scripts/ci_launch.sh` creates and uses a hardcoded
  `nos3-core` for the FSW/sim/COSMOS stack. Confirm at runtime that ELK reaches
  the rest of the stack (it tails files, so it may not need the same network).

## Could not be verified statically (need a live run)
- COSMOS operator UI behaviour and exact access path (needs `make cosmos-gui`).
- Whether `pkt_type`, `apid`, `last_ping_seq`, `ping_count` are populated at
  runtime (mapped in the template; producer is `god_view_capture.py` output,
  not statically traced here).
- Build timings, container counts, and "42 GUI windows appear" claims.
- The `docs/screenshots/*.png` referenced by the README were not checked for
  existence.
</content>
