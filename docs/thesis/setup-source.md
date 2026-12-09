# Setup 2 source material: cFS Draco 7.0.0 on Ubuntu

Source material for the "Setup" chapter of the thesis. Setup 2 is the
modernised baseline in the three-setup progression. Setup 1 is legacy
cFS 6.7.99 on Ubuntu 22 (sibling repo). Setup 3 is cFS Draco 7.0.0 plus
zero-trust on RTEMS (sibling repo). This document is written as deltas
from Setup 1; anything not mentioned has not changed by intent.

All claims are verified against the code at HEAD unless flagged as
`UNVERIFIED` or `NEEDS SETUP 1 CROSS-CHECK`. See section 12 for the
gap list.

## 1. Identity and framing

Setup 2 is the modernised cFS baseline. The host OS family and build
toolchain stay Ubuntu-based: the VSCode devcontainer pins
`mcr.microsoft.com/devcontainers/base:ubuntu-22.04`
(`.devcontainer/devcontainer.json:3`) and the build container stays
pinned at `ivvitc/nos3-64:20251107` (`nos3/scripts/env.sh:59`, unchanged
from the import baseline). The change that defines this setup is the
flight-stack bump from cFS 6.7.99-rc4+dev370 to cFS Draco 7.0.0 final,
with OSAL 5.0.99 to 7.0.0 and PSP 1.4.99 to 7.0.0 as forced
co-bumps. The 42 dynamics engine, NOS Engine bus, COSMOS ground
software, and the DTU ELK telemetry pipeline carry across unchanged in
shape; they just compile and link against the new cFE API.

Verified anchors:

- Import baseline: `55ad214` (2026-03-18, `chore: imported and
  flattened NOS3 environment with all submodules`). Author
  Blackhawk27. 13146 files / 4226621 insertions on the import commit.
- HEAD: `93131e3` (2026-05-03, `chore(elk): parameterize ports and
  container names via .env`).
- 157 commits ahead of baseline (`git rev-list --count
  55ad214..HEAD`). The customizations doc reports 144 at the
  freeze authored against `7afa0107` (2026-05-03); the 12
  additional commits from `7afa0107` to HEAD (`git rev-list
  --count 7afa0107..HEAD`) are not yet catalogued in section 8 of
  `docs/thesis/07-customizations-vs-upstream.md`. Note: the doc's
  "144" figure carries a pre-existing one-off (the true count at
  `7afa0107` is 145 per `git rev-list --count 55ad214..7afa0107`);
  this pass leaves that latent count alone and only updates the
  headline-number paragraph in section 1 of that doc.

Caveat. The import baseline at `55ad214` is itself an NOS3 fork
snapshot with submodules flattened in-tree. The thesis writer should
treat it as the closest-in-time analogue to the Setup 1 FSW stack
(cFE/OSAL/PSP version strings match Setup 1's reported 6.7.99) rather
than as a clean upstream NOS3 import. NEEDS SETUP 1 CROSS-CHECK for
which DTU additions catalogued in
`docs/thesis/07-customizations-vs-upstream.md` were already in Setup
1's tree versus introduced after the import.

## 2. What stayed the same / what changed

Inventory table at component level. Rows are scoped to layers a thesis
reader expects to see; row order matches `docs/thesis/02-architecture.md`.

| Layer / component | Status vs. Setup 1 | Verification |
|---|---|---|
| Host OS family for the devcontainer | SAME | `.devcontainer/devcontainer.json:3` pins Ubuntu 22.04. |
| Build toolchain container image | SAME, verified against Setup 1 | `nos3/scripts/env.sh:59` pins `ivvitc/nos3-64:20251107`; baseline at `55ad214` has the same pin and Setup 1 reports the same string. Local `docker inspect` shows the image labelled `org.opencontainers.image.ref.name=ubuntu`, `image.version=22.04`; size 2.08 GB content / 8.05 GB on disk; image SHA `5cadfa6ff436`, published 2025-11-07. No `Dockerfile` is bundled in this repo, so the image internals beyond label metadata stay opaque from this side. |
| 42 dynamics engine vendored at `~/.nos3/42/` | SAME | Out-of-tree; sourced from `~/.nos3/42/` per `docs/thesis/01-reproducibility.md:104-107`. NEEDS SETUP 1 CROSS-CHECK for upstream-42 SHA equality. |
| NOS Engine time driver | SAME | `nos3-core` shared service container described in `docs/thesis/02-architecture.md:31-39`. |
| Docker network model (`nos3-core` + `nos3_sc_N`) | SAME | `docs/thesis/02-architecture.md:27-49`. |
| cFE (Core Flight Executive) | CHANGED | 6.7.99 to 7.0.0. Verified `nos3/fsw/cfe/modules/core_api/fsw/inc/cfe_version.h` `CFE_MAJOR_VERSION 7 CFE_MINOR_VERSION 0 CFE_REVISION 0`. Baseline: `MAJOR 6 MINOR 7 REVISION 99`. Migration commit `06f23e7`. |
| OSAL (OS Abstraction Layer) | CHANGED | 5.0.99 to 7.0.0. `nos3/fsw/osal/src/os/inc/osapi-version.h` `OS_MAJOR_VERSION 7 OS_MINOR_VERSION 0`. Migration commit `cec5364`. |
| PSP (Platform Support Package) | CHANGED | 1.4.99 to 7.0.0. `nos3/fsw/psp/fsw/pc-linux/inc/psp_version.h` `CFE_PSP_IMPL_MAJOR_VERSION 7`. Migration commit `ccb1ead`. |
| Heritage cFS service apps (CFE_ES, EVS, SB, TBL, TIME, LC, SC, DS, FM, HK, HS, MD, MM, CS, CI, TO, SCH, SBN, CF) | CHANGED (Draco releases pulled in, API call sites updated) | Bulk upgrade at `b6059c8` and `54be962`; per-app deltas in section 4. |
| Heritage app message-ID declarations | CHANGED (new computed-MID API; same numeric MIDs) | `nos3/cfg/nos3_defs/cfe_msgid_api.h:28-33` defines `CFE_PLATFORM_CMD/TLM_TOPICID_TO_MIDV` for the `0x1800/0x0800` base. Commit `778f1ec`. |
| Component apps (`generic_eps`, `generic_adcs`, `generic_imu`, `generic_mag`, `generic_css`, `generic_fss`, `generic_torquer`, `generic_reaction_wheel`, `generic_radio`, `arducam`, `novatel_oem615`, `sample`, `syn`, `generic_thruster`, `generic_star_tracker`) | SAME-WITH-MINOR-PATCH (numeric MIDs unchanged, declaration migrated to the new API) | Per-component `<name>_topicids.h` carries the numeric topic id; `<name>_msgid_values.h` derives the MID through `nos3_component_msgid_mapping.h:23-24`. Example: `nos3/components/generic_eps/fsw/cfs/platform_inc/generic_eps_msgid_values.h:1-8` and `generic_eps_topicids.h:1-6`. NEEDS SETUP 1 CROSS-CHECK for which components existed in Setup 1's tree. |
| Component apps `generic_tt_c`, `generic_gnss` | NEW (post-baseline DTU additions) | Added 2026-04-29 in `a385a18`. Both depend on the Draco computed-MID API. SAME, verified against Setup 1: Setup 1 also carries both apps (DTU-added in both repos), so this is not a Setup-2-exclusive feature; the Draco-API dependency only matters for the per-app code shape. |
| DTU app `mgr` (mission manager) | SAME, verified against Setup 1 | Present at the import baseline `55ad214`; uses Draco APIs (`CFE_MSG_PTR`, `CFE_SB_Buffer_t`) at HEAD (`nos3/components/mgr/fsw/cfs/src/mgr_app.c:86`). Setup 1 reports `mgr` present, so this is a Setup-1-and-2 carry. |
| DTU apps `beacon_app`, `noisy_app` | SAME, verified against Setup 1 | Added post-import (`90e024c`, `dd75079`). Both present in Setup 1 per its source survey. `noisy_app` is `OFF_APP` in the cFE startup script here (`nos3/cfg/nos3_defs/cpu1_cfe_es_startup.scr:30`), matching Setup 1's "OFF by default" posture; it is loaded only when an attack scenario script flips it on. |
| Component message-ID numbering (`0x1900/0x0900` base) | SAME (declaration mechanism changed, values preserved) | `nos3/cfg/nos3_defs/nos3_component_msgid_mapping.h:23-24`. |
| OSAL `nos` platform port (`fsw/osal/src/os/nos/`) | CHANGED (new portable-source files wired in) | `nos3/fsw/osal/src/os/nos/CMakeLists.txt:37,38,70,81-83`: four new entries plus the `OSAL_CONFIG_RWLOCK` conditional block. |
| cFE internal include chain | CHANGED (one Draco gap patched) | `nos3/fsw/cfe/modules/core_api/fsw/inc/cfe_fs.h:40` adds `#include "cfe_fs_interface_cfg.h"` so `CFE_FS_FILE_CONTENT_ID` resolves through the public API header. |
| Mission config (`cpu1_platform_cfg.h`, `cfe_mission_cfg.h`) | CHANGED (new required macros added) | `nos3/cfg/nos3_defs/cfe_mission_cfg.h:191,579,593` add `CFE_MISSION_TIME_EPOCH_SECONDS`, `CFE_MISSION_MAX_NUM_FILES`, `CFE_FS_HDR_DESC_MAX_LEN`. |
| Build infrastructure (CMake) | CHANGED (`APPLICATION_PLATFORM_INC_LIST` and `iodriver` dedup) | `nos3/cfg/nos3_defs/targets.cmake:138-140` removes `iodriver` from `MISSION_GLOBAL_APPLIST`; `nos3/cfg/nos3_defs/arch_build_custom.cmake` injects `APPLICATION_PLATFORM_INC_LIST` so table compiles see component headers. Fix commit `f8f7f64`. |
| SC stored-command table sources (`sc_ats1.c`, `sc_rts001.c`, `sc_rts003.c`) | CHANGED (rewritten against Draco SC command types) | `nos3/cfg/nos3_defs/tables/sc_rts003.c:1-26` carries the cFS Draco license preamble; `54be962` and `e08c8c1` cover the refit. |
| LC watchpoint table (`lc_def_wdt.c`) | CHANGED (`LC_WATCH_NOT_USED` rename) | `nos3/cfg/nos3_defs/tables/lc_def_wdt.c:229,241,253,...` uses `LC_DATA_WATCH_NOT_USED`. Doc summary: `docs/draco-upgrade-walkthrough.md:159-167`. |
| Telemetry output table (`to_config.c`) | CHANGED (FM telemetry MID rename) | `nos3/cfg/nos3_defs/tables/to_config.c:126` uses `FM_MONITOR_TLM_MID`. |
| `Inp_IPC.txt` and related 42 IPC invariants | SAME, verified against Setup 1 | Same four-port invariant set as Setup 1: port 4280 `OFF` (`nos3/cfg/InOut/Inp_IPC.txt:67`), port 4282 `OFF` (`Inp_IPC.txt:142`), port 4286 tight `SC[0].GPS[0].PosW` + `SC[0].GPS[0].VelW` (count = 2; lines 172-180), port 4287 tight `SC[0].GPS[0].PosW` (count = 1; lines 182-190). Inline comments at lines 67, 142, 172, 182 carry the per-port rationale. Originating commits: `d16c89e3` (port 4280), `eedab6e2` (port 4282), `4e2022fb` (ports 4286 and 4287, plus the bracket-stripping parser). |
| CCSDS over RF, CryptoLib in GSW path | SAME, verified against Setup 1 (CryptoLib build flag set matches) | `docs/thesis/02-architecture.md:152-167`. No Draco-driven CryptoLib API changes were required. The build-cryptolib invocation at `nos3/Makefile:69` carries the same flag set Setup 1 reports (`-DSTANDALONE_TCP=1 -DSA_FILE=OFF -DCRYPTO_LIBGCRYPT=1 -DSA_INTERNAL=1 -DMC_INTERNAL=1 -DKEY_INTERNAL=1`; plus `-DSUPPORT=1`, which Setup 1 did not enumerate). Line offset differs from Setup 1's `Makefile:79` because the surrounding target list is shorter here; flag content is unchanged. CryptoLib upstream version is ambient and not directly verifiable from this repo. |
| COSMOS ground software path | SAME (target tlm definitions re-aligned to current struct layouts) | `0ecfbea` 2026-05-03 realigns target tlm defs; no operational behaviour change observed. |
| ELK telemetry pipeline (`nos3/elk/`) | SAME, verified against Setup 1 (structural equivalence; line counts differ slightly) | `nos3/elk/logstash.conf` references the same `0x1800`/`0x0800` heritage and `0x1900`/`0x0900` component bases; the pipeline is layered above the FSW and not coupled to the cFE API. File is 1407 lines here against Setup 1's reported 1421 lines; both expose four `file { ... path => }` input blocks (`cfs_god_view.json` plus the three `omni_logs/*.log` globs). |
| F' (F Prime) optional flight stack | CHANGED (Draco compatibility) | `f9deb5c` upgraded the F' integration; F' is not exercised in the default EO1 mission. |

## 3. Architectural deltas

For each row marked CHANGED or NEW in section 2, the substantive
delta. Items that are pure version bumps with no architectural impact
(line-count churn only) are omitted; the thesis writer can pull those
from `git diff --stat 55ad214..HEAD` on the relevant subtree.

### 3.1 The cFE MsgID type became opaque

Verified at HEAD. cFS Draco v7.0.0 changed `CFE_SB_MsgId_t` from a raw
integer to an opaque type. Hardcoded `0x1XXX` / `0x0XXX` literal MIDs no
longer compile when passed through the cFE Software Bus API; values
must be wrapped via `CFE_SB_MSGID_WRAP_VALUE()` and derived from a
topic id through the platform-supplied
`CFE_PLATFORM_CMD/TLM_TOPICID_TO_MIDV()` macro.

What broke during migration. The Draco upgrade commit `06f23e7`
broke every component app that hardcoded its MIDs, plus every cFS app
that compared `CFE_SB_MsgId_t` against an integer. The previous
`generic_eps_msgids.h` (kept on disk and verifiable via `git show
55ad214:nos3/components/generic_eps/fsw/cfs/platform_inc/generic_eps_msgids.h`)
defined `GENERIC_EPS_CMD_MID 0x191A` directly; at HEAD the same
header reduces to one line `#include "generic_eps_msgid_values.h"`
(`nos3/components/generic_eps/fsw/cfs/platform_inc/generic_eps_msgids.h:1-15`).

The fix landed as a centralised computed-MID API in two short
headers introduced in commit `778f1ec` on 2026-04-16, then made
include-path-visible to every cFS app in `9e22888`:

- `nos3/cfg/nos3_defs/cfe_msgid_api.h` (35 lines): defines
  `CFE_PLATFORM_CMD_TOPICID_TO_MIDV` and `CFE_PLATFORM_TLM_TOPICID_TO_MIDV`
  for the heritage `0x1800`/`0x0800` base. The guards at lines 28 and
  31 prevent redefinition against Draco's own
  `default_cfe_core_api_msgid_mapping.h`.
- `nos3/cfg/nos3_defs/nos3_component_msgid_mapping.h` (26 lines):
  defines `CFE_PLATFORM_COMPONENT_CMD_TOPICID_TO_MIDV` and
  `CFE_PLATFORM_COMPONENT_TLM_TOPICID_TO_MIDV` for the DTU
  `0x1900`/`0x0900` component base.

Each component then has a small `<name>_topicids.h` carrying numeric
topic ids and a `<name>_msgid_values.h` that derives MIDs through the
API. Same numeric MIDs come out; declaration mechanism is wholly
different.

### 3.2 Heritage app upgrades came with command-type renames

SC v7.0.0 wholesale-renamed every command type
(`SC_NoArgsCmd_t -> SC_NoopCmd_t`/`SC_ResetCountersCmd_t`,
`SC_RtsCmd_t -> SC_StartRtsCmd_t`/`SC_EnableRtsCmd_t`, payload field
`.RtsId -> .Payload.RtsNum`). Rather than retrofit the NOS3 RTS
tables, they were replaced with the SC v7.0.0 reference tables and
then the EO1-specific stored sequences (RTS 003 reaction-wheel
desaturation) were re-derived against the new types
(`nos3/cfg/nos3_defs/tables/sc_rts003.c:1-26`, commit `54be962`).
This is documented in `96b4768` `docs: document SC app type renames
for Draco v7.0.0`.

LC v7.0.0 renamed `LC_WATCH_NOT_USED` to `LC_DATA_WATCH_NOT_USED`;
`nos3/cfg/nos3_defs/tables/lc_def_wdt.c` was sed-rewritten across 155
sites (see `docs/draco-upgrade-walkthrough.md:159-167`).

FM v7.0.0 removed `FM_FREE_SPACE_TLM_MID`; the equivalent is now
`FM_MONITOR_TLM_MID`
(`nos3/cfg/nos3_defs/tables/to_config.c:126`).

SBN v7.0.0 renamed `CFE_SB_SUB_ENTRIES_PER_PKT` to
`CFE_MISSION_SB_SUB_ENTRIES_PER_PKT`
(`nos3/fsw/apps/sbn/fsw/src/sbn_subs.c:629,632`).

`ci_lab` v7.0.0 dropped the `.Byte` member on `CFE_MSG_Message_t`; the
NOS3 carry-forward casts the message pointer to `uint8 *` instead
(`nos3/fsw/apps/ci_lab/fsw/src/ci_lab_app.c:367`).

CS v7.0.0 surfaced an include-chain gap where
`CFE_TBL_Handle_t` was not reachable through
`cfe_tbl_extern_typedefs.h`; the local fix adds
`#include "cfe_tbl_api_typedefs.h"` in the app's table-defs header
(`docs/draco-upgrade-walkthrough.md:265-276`).

MD, MM, and CS earlier (pre-Draco-upgrade) had a different pathology
on the same axis: the apps were dropped in with Draco-era TOPICID
macros against the pre-Draco cFE in 2026-03-26 (`b2947fe`, `9309e3a`),
which forced a hardcoded-MID fallback. The April-7 upgrade reverses
the polarity: the Draco macros are now the supported path, and the
hardcoded shim values become a historical curiosity. The thesis writer
should treat the MD/MM hardcoded-MID fallback as a Setup 1 to Setup 2
transitional artefact, not a Setup 2 design point.

### 3.3 The OSAL `nos` platform port lagged upstream OSAL

OSAL v7.0.0 added portable implementation files that the
NOS3-specific `nos` platform port had never compiled in. Without the
sync, `core-cpu1` links failed with `undefined reference` for
`OS_GetMonotonicTime_Impl`, `OS_FileAllocate_Impl`, and the BSD
sockets DNS helpers, and the new `OSAL_CONFIG_RWLOCK` build option
went unhandled.

Fix is in `nos3/fsw/osal/src/os/nos/CMakeLists.txt`:

- Line 37: `../portable/os-impl-posix-gettime-monotonic.c`
- Line 38: `../portable/os-impl-posix-file-allocate.c`
- Line 70: `../portable/os-impl-bsd-sockets-dns.c`
- Lines 81-86: `if (OSAL_CONFIG_RWLOCK)` conditional block adding
  either `posix/src/os-impl-rwlock.c` or
  `portable/os-impl-no-rwlock.c`.

The diagnostic recipe for future OSAL upgrades is in
`docs/draco-upgrade-walkthrough.md:503-512`: `diff
fsw/osal/src/os/posix/CMakeLists.txt fsw/osal/src/os/nos/CMakeLists.txt`
and align the missing portable references. NEEDS SETUP 1 CROSS-CHECK
for whether the Setup 1 OSAL-5 port required any similar carry-on.

### 3.4 The cFE FS public-API include chain had a gap

`CFE_FS_FILE_CONTENT_ID` is declared in `cfe_fs_interface_cfg.h` in
v7.0.0 but not pulled in transitively by `cfe.h -> cfe_fs.h`. Anywhere
that depended on transitive resolution failed with
`undeclared identifier`. The local fix adds the missing include
directly to the public header
(`nos3/fsw/cfe/modules/core_api/fsw/inc/cfe_fs.h:40`), so all
consumers get it.

This is the only cFE-internal patch needed at HEAD. If upstream
plugs the gap in a future cFE release, the local edit collapses to a
no-op.

### 3.5 New mission-config macros required

`cfe_mission_cfg.h` previously relied on transitive resolution for a
few macros that became required-named in v7.0.0:

- `CFE_MISSION_MAX_NUM_FILES` (FM file monitor table size).
- `CFE_FS_HDR_DESC_MAX_LEN` (FS API + FM consumers).
- `CFE_MISSION_TIME_EPOCH_SECONDS` (the NOS3 `cfe_time_api.c` patch uses
  the plural form; v7.0.0 upstream only defines the singular
  `CFE_MISSION_TIME_EPOCH_SECOND`).

The added definitions are at
`nos3/cfg/nos3_defs/cfe_mission_cfg.h:191,579,593`. A separate
companion change adds `#include "cfe_mission_cfg.h"` to
`cpu1_platform_cfg.h` so the platform config can name
`CFE_MISSION_SB_MAX_SB_MSG_SIZE` directly instead of relying on
upstream's old transitive include path.

### 3.6 Build-system: `APPLICATION_PLATFORM_INC_LIST` and `iodriver`

Two CMake-level fixes were needed to keep `make fsw` working with the
full DTU app set.

`APPLICATION_PLATFORM_INC_LIST` is a NOS3-built variable that puts
every component's `platform_inc/` directory on the global include
path. Upstream LC, DS, and SC v7.0.0 dropped
`include_directories(${APPLICATION_PLATFORM_INC_LIST})` from their
`CMakeLists.txt`. The NOS3 carry-forward restores it. Additionally,
table-compile targets only see `MISSION_DEFS` on their include path;
without an explicit injection, `hk_cpy_tbl.c` and friends fail with
`generic_adcs_msgids.h: No such file or directory`. The fix is in
`nos3/cfg/nos3_defs/arch_build_custom.cmake` (commit `f8f7f64`),
which adds `include_directories(${APPLICATION_PLATFORM_INC_LIST})` so
table targets resolve the component headers.

`iodriver` was historically appended to `MISSION_GLOBAL_APPLIST`. In
Draco the supported PSP module lists already include it, so adding it
as an app produces a `CMP0002` duplicate-target error in the
`amd64-posix` unit-test build. The current `targets.cmake` simply
leaves it out (`nos3/cfg/nos3_defs/targets.cmake:90,138-140`); the
inline comment at line 138 explains why.

Both fixes are required for the unit-test build to even configure;
[`known-issues/build-and-config/msgid-topicid-macro-redefinition.md`](known-issues/build-and-config/msgid-topicid-macro-redefinition.md)
and [`known-issues/build-and-config/component-msgid-headers-include-path.md`](known-issues/build-and-config/component-msgid-headers-include-path.md)
walk the failure modes end to end.

### 3.7 New components (`generic_tt_c`, `generic_gnss`)

Added 2026-04-29 in commit `a385a18`, wired into the cFE startup
script and the 42 IPC port map in `d8e107f` the same day. Both
components were authored against the Draco computed-MID API from the
start; they do not exist in the pre-Draco baseline. The TT&C
component uses 42's IPC socket 4286 with a tight prefix invariant
(`SC[0].GPS[0].PosW`, `SC[0].GPS[0].VelW`); the GNSS component uses
4287 with one prefix. The bracket-stripping parser fix in the data
points (`generic_tt_c_data_point.cpp` line 28 and
`generic_gnss_data_point.cpp` line 28: `if (sP[i] == ',' || sP[i] ==
'[' || sP[i] == ']') sP[i] = ' '`) is load-bearing; it landed with
the components in commit `4e2022fb` and the rationale is encoded in
the inline comments of the `do_parsing` routines plus the per-port
comments at `nos3/cfg/InOut/Inp_IPC.txt:67,142,172,182`.

For the Setup 2 chapter, these can be characterised as: "Two new
component apps were added during the modernised baseline window;
both rely on Draco APIs that did not exist in Setup 1." They are not
strictly part of the Draco migration delta but they are part of the
Setup 2 snapshot the thesis takes.

## 4. cFE/cFS API and build deltas that mattered

Concentrated reference for the upstream-forced changes between 6.7.99
and Draco 7.0.0, with citations.

### 4.1 Forced by upstream API rename

- `CFE_SB_SUB_ENTRIES_PER_PKT -> CFE_MISSION_SB_SUB_ENTRIES_PER_PKT`
  (SBN). Renamed in cFE 7.0.0; NOS3 follows.
- `LC_WATCH_NOT_USED -> LC_DATA_WATCH_NOT_USED` (LC). Renamed in LC
  v7.0.0.
- `FM_FREE_SPACE_TLM_MID -> FM_MONITOR_TLM_MID` (FM). Removed and
  replaced in FM v7.0.0.
- SC command-type wholesale rename
  (`SC_NoArgsCmd_t`, `SC_RtsCmd_t`, `SC_RtsGrpCmd_t`; `.RtsId ->
  .Payload.RtsNum`). Renamed in SC v7.0.0.
- `CFE_MSG_Message_t.Byte` removed (`ci_lab`). Caller now casts the
  message pointer to `uint8 *`.

### 4.2 Forced by upstream type change (opaque `CFE_SB_MsgId_t`)

- Every direct integer assignment to `CFE_SB_MsgId_t` becomes a wrap
  through `CFE_SB_MSGID_WRAP_VALUE()`. NOS3 absorbs this in the
  computed-MID API headers (section 3.1).

### 4.3 Forced by upstream removal of transitive includes

- `CFE_FS_FILE_CONTENT_ID` no longer reachable through `cfe.h ->
  cfe_fs.h`. Local fix adds the missing include
  (`nos3/fsw/cfe/modules/core_api/fsw/inc/cfe_fs.h:40`).
- `CFE_TBL_Handle_t` no longer reachable through
  `cfe_tbl_extern_typedefs.h`. Local fix adds
  `cfe_tbl_api_typedefs.h` include in the app config header.
- `cpu1_platform_cfg.h` no longer gets `CFE_MISSION_SB_MAX_SB_MSG_SIZE`
  transitively. Local fix adds explicit `#include
  "cfe_mission_cfg.h"`.

### 4.4 Forced by upstream OSAL feature additions

- `OS_GetMonotonicTime_Impl`, `OS_FileAllocate_Impl`,
  `OS_SocketAddrToString_Impl` / `OS_SocketAddrFromString_Impl`,
  `OSAL_CONFIG_RWLOCK`. All require new portable sources that NOS3's
  `nos` port did not previously compile. Fix in
  `nos3/fsw/osal/src/os/nos/CMakeLists.txt:37,38,70,81-86`.

### 4.5 NOS3-specific build conventions that broke

- Upstream LC, DS, SC v7.0.0 dropped
  `include_directories(${APPLICATION_PLATFORM_INC_LIST})` from their
  `CMakeLists.txt`. NOS3 needs the directive because its tables
  include component-app headers. Restored locally per app and
  reinjected globally in `arch_build_custom.cmake`. UNVERIFIED -
  upstream forcing function not confirmed: the documentation
  characterises this as upstream removal, but I have not diffed
  upstream LC v7.0.0 against the previous release to confirm the
  removal was upstream-driven rather than chosen by an earlier
  maintainer.
- `iodriver` is in both upstream PSP module lists and the historic
  NOS3 `MISSION_GLOBAL_APPLIST`. Duplicate-target on
  `amd64-posix`. Local fix removes the `MISSION_GLOBAL_APPLIST`
  entry.

### 4.6 NOS3-specific design choices added during the migration

- The split between `cfe_msgid_api.h` (heritage `0x1800/0x0800` base)
  and `nos3_component_msgid_mapping.h` (DTU `0x1900/0x0900` base) is
  a NOS3 design choice, not forced by upstream. The motivation is
  that heritage and component apps must coexist in one Draco build
  without colliding. Commit `778f1ec` and the customisations doc
  section 3e capture this. NOS3-only.

### 4.7 What did not change at the API level

- The 42 dynamics IPC contract.
- NOS Engine bus URIs.
- The CCSDS framing on the GSW link.
- CryptoLib API. NEEDS SETUP 1 CROSS-CHECK for CryptoLib version.

## 5. Build and deploy deltas

Clone-to-running sequence (from `docs/thesis/01-reproducibility.md`)
is structurally identical to Setup 1: `git clone`, `make config`,
`make prep`, `make`, `make launch`. Differences a reproducer will
notice:

- The build image pin is the same string (`ivvitc/nos3-64:20251107`).
  No new toolchain, no new compiler. The Draco upgrade carried
  through inside the existing build container. NEEDS SETUP 1
  CROSS-CHECK for whether Setup 1 used a different image pin.
- `make config` regenerates `cfg/build/` from `cfg/nos3_defs/`. Under
  Draco, the regenerated `nos3_defs/` carries the new
  `cfe_msgid_api.h` and `nos3_component_msgid_mapping.h` headers; the
  `<name>_topicids.h` files in each component's `platform_inc/` must
  also be present or the build fails. Two-level config sync (source
  in `cfg/nos3_defs/`, generated in `cfg/build/nos3_defs/`) is
  unchanged in shape but more fragile under the Draco compile because
  table sources reference component headers through the include path
  injected by `arch_build_custom.cmake`.
- `make ci-launch` and the four background capture scripts
  (`god_view_capture.py`, `cfs_evs_capture.sh`,
  `sim_logs_capture.sh`, `cpu_monitor.sh`) are unchanged in role; the
  `ac912da` launch overhaul on 2026-04-16 hardened restart and OnAIR
  handling but the user-visible target names are stable. NEEDS SETUP 1
  CROSS-CHECK for whether the capture-script set was present in
  Setup 1 in the same form.
- ELK stack startup is `cd nos3/elk && docker compose up -d`; the
  recent `93131e3` change parameterises the project name, Elasticsearch
  port, Kibana port, and Docker network through `nos3/elk/.env`
  (`COMPOSE_PROJECT_NAME=nos3-draco`, `ES_PORT=9202`,
  `KIBANA_PORT=5603`, `NETWORK_NAME=nos3-draco-core`). This was
  explicitly to keep Setup 2's ELK from colliding with Setup 1's ELK
  when both are running on the same host.

The cold-start build time on a modern host is roughly 12 minutes
(FSW 5 + sim 3 + GSW 4) per `docs/thesis/01-reproducibility.md:131-138`.
This timing is taken from doc, not measured fresh, so UNVERIFIED.

## 6. Validation deltas

What proves Setup 2 still does what Setup 1 did:

- `make ci-launch` runs `scripts/system_tests.sh` and exits non-zero
  on failure. NEEDS SETUP 1 CROSS-CHECK for whether the same test
  harness exists in Setup 1.
- `make test-fsw` runs the cFS unit tests via `ctest`. With the
  Draco-era app set, the documentation reports `194/198 pass` on the
  unit-test build (`docs/draco-upgrade-walkthrough.md:445-468`); the
  four failures are characterised there as kernel-config limits on
  WSL2 (`osal-core-test`, `queue-test`) plus two upstream defects
  (`coverage-cs-cs_table_processing`, `coverage-mm-mm_cmds`) that are
  not regressions from this upgrade. UNVERIFIED - the 194/198 figure
  is from the upgrade walkthrough doc; I have not re-run ctest at
  HEAD to confirm the count is still correct.
- The two curated Kibana dashboards
  (`nos3-std-telemetry-overview` and `nos3-std-mission-validation`)
  load from `nos3/elk/dashboards/nos3-eo1-dashboards.ndjson` and
  surface non-zero traffic when `make launch` runs to completion.
  Documented in `docs/thesis/01-reproducibility.md:189-198`.

New capabilities that Setup 1 could not validate:

- Per-component freshness panels and spacecraft-mode context were
  added in `7afa010` 2026-05-03; the dashboards now distinguish stale
  vs. live telemetry per subsystem.
- Headless COSMOS plus the mirror socket (`f45ad87`, `c2a8c8d`) and
  the GS Hello-Flow loop (`c6c7914`, `bc6369c`) give the ground
  station an automatable validation path that Setup 1 did not have.
- The MGR app at HEAD enforces mode-based ADCS sensor enable through
  `b8da042`. This depends on Draco-era SB inter-app messaging and the
  computed-MID API.

## 7. Attack surface deltas

Modernisation alone (no zero-trust, no RTEMS) only moves a small
number of surface points. Full hardening is Setup 3.

What modernisation changed:

- Opaque `CFE_SB_MsgId_t` removes the trivial "synthesise a packet
  with hand-rolled MID" attack pattern at the source level. Any
  internal-FSW exploit that builds a packet now has to go through
  `CFE_SB_MSGID_WRAP_VALUE`, which compiles to the same wire bytes,
  so the attack surface on the wire is unchanged; the source-level
  shape is just more verbose.
- The OSAL portable rwlock entry adds primitives that were not in
  Setup 1. NEEDS SETUP 1 CROSS-CHECK for whether any DTU code paths
  rely on rwlock; if not, this is a surface expansion without a
  consumer.
- The new mission-config macros do not change the wire protocol or
  the SB topology; they fix include-chain gaps. No new surface.
- `iodriver` was previously double-registered (PSP module list plus
  the apps list). The double registration meant any code path that
  resolved by name could hit either copy. Single registration in
  Setup 2 removes that ambiguity. UNVERIFIED for exploitability of
  the previous double-registration; no incident is documented.
- The `f93b80c` `fix(cfe): widen EVS filter table and ES
  startup-sync timeout` and `f8f7f64` build-time fix close build-time
  attack vectors only in the sense that the build is now reproducible
  with `-Werror` cleanly; a maliciously crafted edit to a component
  msgid header now fails compilation instead of silently overriding
  a heritage MID.

What modernisation did not change:

- The GSW boundary (CryptoLib, CCSDS framing) is identical in shape.
- The 42 IPC port map is identical in shape; the load-bearing
  `Inp_IPC.txt` invariants (sections 3a and 3c of
  `docs/thesis/07-customizations-vs-upstream.md`) are NOS3-specific,
  not Draco-driven. NEEDS SETUP 1 CROSS-CHECK for whether the
  invariants were already discovered in Setup 1.
- The ELK ingest boundary, where an attacker who tampers with the
  Logstash filter set can silently filter attack telemetry, is
  identical in shape.

Anything fixed incidentally by upstream:

- The CS app include-chain gap on `CFE_TBL_Handle_t` is closed at
  the local level (added include) but probably needs an upstream
  patch in a future release; the local fix has zero blast radius.
- The cFE FS API gap on `CFE_FS_FILE_CONTENT_ID` is closed locally
  in the public header; same characterisation.

## 8. Code snippet candidates

Four snippets. Each shows a Setup 2 delta. Caption drafts are first
person past tense ("we wrapped..."); the thesis writer may rephrase
to fit voice.

### 8.1 Computed-MID API (heritage base)

- File: `nos3/cfg/nos3_defs/cfe_msgid_api.h:28-33` (6 lines including
  the guards).
- Setup 1 counterpart: per-component literal MID defines (verifiable
  in this repo's git history via `git show
  55ad214:nos3/components/generic_eps/fsw/cfs/platform_inc/generic_eps_msgids.h`).
- Point: Draco's opaque `CFE_SB_MsgId_t` forced a centralised
  topic-id to MID derivation. Heritage and component apps coexist in
  one build through the `0x1800`/`0x0800` vs `0x1900`/`0x0900` base
  split.
- Draft caption: "Centralised computed-MID API introduced in commit
  `778f1ec`. The guards at lines 28 and 31 prevent redefinition
  against Draco's own `default_cfe_core_api_msgid_mapping.h`, which
  declares the same macros through `CFE_PLATFORM_BASE_MIDVAL()`."

### 8.2 Component MID derivation

- File: `nos3/components/generic_eps/fsw/cfs/platform_inc/generic_eps_msgid_values.h:1-8`
  paired with `generic_eps_topicids.h:1-6`.
- Setup 1 counterpart: `nos3/components/generic_eps/fsw/cfs/platform_inc/generic_eps_msgids.h`
  at `git show 55ad214:...` (the raw `0x191A` literal form).
- Point: same numeric MIDs come out, declaration mechanism is
  Draco-shaped.
- Draft caption: "Same wire-level MIDs (`0x191A`, `0x191B`, `0x091A`)
  on both sides of the upgrade; declaration shape now derives the
  MID from a topic id through the platform macro, satisfying
  Draco's opaque type."

### 8.3 OSAL `nos` port catch-up

- File: `nos3/fsw/osal/src/os/nos/CMakeLists.txt:37-38, 70, 81-86`.
- Setup 1 counterpart: same file pre-Draco; verifiable via `git show
  55ad214:nos3/fsw/osal/src/os/nos/CMakeLists.txt`.
- Point: NOS3-added platform ports must stay in lockstep with OSAL's
  portable directory.
- Draft caption: "Four entries that the `nos` port did not previously
  compile against, plus the new `OSAL_CONFIG_RWLOCK` conditional.
  The posix port already had these; the NOS3 `nos` port had not been
  kept in sync."

### 8.4 The `iodriver` and `APPLICATION_PLATFORM_INC_LIST` fix

- File: `nos3/cfg/nos3_defs/targets.cmake:138-140` plus
  `nos3/cfg/nos3_defs/arch_build_custom.cmake` (7-line patch in
  commit `f8f7f64`).
- Setup 1 counterpart: pre-Draco `targets.cmake` had `iodriver`
  appended to `MISSION_GLOBAL_APPLIST` and the `arch_build_custom`
  injection was not needed.
- Point: a build-system invariant became necessary because Draco app
  releases stripped a NOS3-only CMake directive from their stock
  `CMakeLists.txt`.
- Draft caption: "Two-line build-system fix that closes a duplicate-
  target error and a missing-include-path failure simultaneously.
  The fix is documented end-to-end in
  `known-issues/build-and-config/` (msgid-topicid-macro-redefinition
  and component-msgid-headers-include-path)."

## 9. Diagram candidates

### 9.1 Setup 1 to Setup 2 delta overlay

- Title: "FSW stack delta from Setup 1 to Setup 2."
- Shows: the five-layer system overview from `docs/thesis/02-architecture.md`
  with each box marked: unchanged (grey), version-bumped (yellow),
  newly-introduced (blue). cFE / OSAL / PSP boxes get the
  yellow marker with the `6.7.99 -> 7.0.0` legend; the
  computed-MID API box (new) sits adjacent to cFE; ELK, NOS Engine,
  42, COSMOS, devcontainer all grey.
- Every box: cFE, OSAL, PSP, computed-MID API (new), cFS service apps
  (LC, SC, FM, DS, MD, MM, CS, CI, TO, SCH, SBN, CF, HK, HS),
  component apps (EPS, ADCS, IMU, MAG, CSS, FSS, torquer, RW, RADIO,
  arducam, novatel, sample, syn, thruster, ST, MGR, beacon, noisy),
  `generic_tt_c` (new), `generic_gnss` (new), 42 dynamics, NOS Engine,
  COSMOS, CryptoLib, ELK (Elasticsearch, Logstash, Kibana),
  devcontainer (Ubuntu 22.04), build container
  (ivvitc/nos3-64:20251107).
- Every arrow: SB pub/sub edges between FSW apps (unchanged); FSW to
  sim NOS Engine bus arrows (unchanged); 42 -> sim TCP IPC arrows
  per `Inp_IPC.txt` (unchanged in shape; tightened in prefix);
  CCSDS over RF arrows GSW <-> FSW (unchanged); Logstash file-tail
  arrows to `cfs_god_view.json` and `omni_logs/*.log` (unchanged).

### 9.2 Build-system before/after

- Title: "CMake include-path resolution for table compiles."
- Shows: the resolution chain that table targets in
  `cfg/nos3_defs/tables/` use to find component msgid headers. Two
  panels side by side. Left: Setup 1, where stock LC/DS/SC
  `CMakeLists.txt` carried the `APPLICATION_PLATFORM_INC_LIST`
  directive and table targets resolved through it. Right: Setup 2,
  where the directive is dropped from stock apps and reinjected
  globally through `arch_build_custom.cmake`.
- Every box: `cfg/nos3_defs/tables/<table>.c`, table CMake target,
  `MISSION_DEFS`, `APPLICATION_PLATFORM_INC_LIST`, component
  `platform_inc/` directories. Arrows: include-path additions and
  the directive deletion at the upstream-vendored app's
  `CMakeLists.txt`.

### 9.3 Migration-breakage map

- Title: "What broke during the cFS 6.7.99 -> Draco 7.0.0 migration."
- Shows: a horizontal timeline anchored at the import baseline
  `55ad214` (2026-03-18) through to the Draco-ready freeze
  (`54be962` 2026-04-08). Vertical bars at each commit that fixed a
  specific breakage class: the OSAL link failure (`cec5364`), the
  SBN macro rename (in `b6059c8`), the SC type rewrites (`b6059c8`,
  `54be962`), the LC watchpoint rename (`54be962`), the FM TLM MID
  rename (`54be962`), the MID-redefinition build break (`f8f7f64` on
  2026-04-23). Each bar is annotated with the originating upstream
  change.

## 10. Git history digest

### Import-baseline anchor

- Hash: `55ad214b0f52e5aac0a98cd4bb3b47ebe3e4410`
- Subject: `chore: imported and flattened NOS3 environment with all
  submodules`
- Author / date: Blackhawk27, 2026-03-18 16:32:31 +0000
- Stat: 13146 files / 4226621 insertions on the import.

### HEAD anchor

- Hash: `93131e3925afbfb07665eec307d488400bf7b6a9`
- Subject: `chore(elk): parameterize ports and container names via
  .env`
- Author / date: Blackhawk27, 2026-05-03.

### Top 8 design-decision commits (chronological)

| Hash | Date | Subject | Why this mattered |
|---|---|---|---|
| `08fe63c` | 2026-03-18 | `feat: integrated ELK stack and cFS god view logging` | Establishes the telemetry-analysis layer that distinguishes the DTU testbed from upstream NOS3. The Draco upgrade later happens beneath this layer without changing it. |
| `cec5364` | 2026-04-07 | `feat(osal): upgrade OS Abstraction Layer to cFS Draco release` | First of the three core-framework swaps. Triggers the `nos` port catch-up that fixes link failures. |
| `06f23e7` | 2026-04-07 | `feat(cfe): upgrade Core Flight Executive to cFS Draco release` | The opaque `CFE_SB_MsgId_t` change in this commit is the single biggest forcing function for everything that follows. |
| `b6059c8` | 2026-04-07 | `feat(apps): upgrade cFS flight apps and build tools to Draco release` | Pulls in the new app source trees with their renames and new types. |
| `54be962` | 2026-04-08 | `feat(cfg+apps): complete Draco v7.0.0 mission definitions and cFS app refactors` | Finishes the table refits and aligns the mission configuration so `make build-fsw` produces a runnable `core-cpu1`. |
| `778f1ec` | 2026-04-16 | `feat(msgids): introduce computed MID API for cFS Draco v7.0.0 compatibility` | The headline NOS3-only design point of the upgrade. Splits heritage and component bases through two short header files. |
| `9e22888` | 2026-04-16 | `build(cfg): expose centralized MID API headers to all cFS apps` | Makes the new API actually usable from every compiled app via `MISSION_DEFS`. |
| `f8f7f64` | 2026-04-23 | `fix(fsw-build): resolve cFE Draco MsgID redefinition and missing component headers` | Closes the last `-Werror` build break; after this, `make` is clean and reproducible. |

### Top 5 areas of churn by directory

Computed via `git diff --dirstat=files,0,cumulative 55ad214..HEAD`,
filtering to leaf directories that represent real subsystems
(excludes `debug/runs/` audit dumps):

1. `nos3/gsw/yamcs` (vendored upstream; not modified per
   `docs/thesis/07-customizations-vs-upstream.md` section 9).
2. `nos3/fsw/apps` (heritage cFS apps; majority is Draco-release pull-in).
3. `nos3/fsw/fprime` (vendored F'; not exercised in the EO1 mission).
4. `nos3/components/syn` (the synopsis component; large autogenerated
   surface).
5. `nos3/fsw/osal` (Draco release pull-in plus `nos` port edits).

Of these, only `nos3/fsw/apps` (2319 files) and `nos3/fsw/osal` (1657
files) carry deltas that matter for the thesis narrative; the rest is
vendored mass.

### Migration-failure commits worth a paragraph

- `b2947fe`, `9309e3a`, `449e904` (all 2026-03-26): MD/MM/CS apps were
  initially dropped in with Draco-era macros against the pre-Draco
  cFE, forcing a hardcoded-MID fallback. These commits are
  transitional and were superseded by the April-7 Draco upgrade and
  the April-16 computed-MID API. Worth a paragraph because they show
  why a piecemeal upgrade did not work, motivating the wholesale
  framework swap.
- `f8f7f64` (2026-04-23): the build break that landed last. Two
  failure modes, one fix, fully documented in
  `known-issues/build-and-config/` (msgid-topicid-macro-redefinition
  and component-msgid-headers-include-path). Worth a paragraph
  as the closing chord of the migration.

## 11. Open questions and gaps

- The 42 dynamics source tree under `~/.nos3/42/` is referenced but
  not in-tree. The thesis writer should confirm with the Setup 1
  repo whether the same 42 SHA is used; if it differs, that becomes a
  small Setup 2 delta.
- The CryptoLib version. The current build is wired through
  `nos3/components/cryptolib/CMakeLists.txt`; no Draco-driven
  CryptoLib API change was needed at HEAD, but the version is
  ambient.
- `ivvitc/nos3-64:20251107` is opaque from this repo's perspective.
  If Setup 1 used a different pin, the OS/toolchain question reopens.
- Whether the load-bearing `Inp_IPC.txt` invariants (ports 4280 OFF,
  4282 OFF, tight prefixes on 4286/4287) were already in Setup 1
  and carried over, or whether they were discovered during Setup 2's
  integration. Closed by the Setup 1 cross-check: the invariants are
  present in Setup 1's tree. The originating commits in this repo
  (`d16c89e3`, `eedab6e2`, `4e2022fb`) are dated late April 2026,
  which is after the Draco upgrade landed, but the invariant content
  is identical on both sides.
- Whether the DTU apps `mgr`, `beacon_app`, `noisy_app`,
  `generic_tt_c`, `generic_gnss` exist in Setup 1. Closed by the
  Setup 1 cross-check: all five exist in Setup 1's tree. `noisy_app`
  ships as `OFF_APP` in both setups
  (`nos3/cfg/nos3_defs/cpu1_cfe_es_startup.scr:30`).
- Whether `make test-fsw` still yields the 194/198 pass figure
  cited in the upgrade walkthrough. The doc is from 2026-05-01; this
  pass did not re-run ctest at HEAD (`93131e3`). The figure remains
  the historical one until re-measured.


## 12. Status and provenance

The migration is anchored in the git history above. Resolved issues from the
bring-up (build breaks, IPC invariants, NOS Engine timing, ELK pipeline) are
documented per-issue under
[`known-issues/`](known-issues/README.md). Items still open are listed there
with `Status: Open`.
