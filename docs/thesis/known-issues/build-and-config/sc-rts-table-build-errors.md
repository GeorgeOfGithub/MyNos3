# SC RTS table build errors and Draco type renames

**Status:** Resolved

**Symptom:** `make fsw` fails on SC RTS tables under `-Werror`:
```
sc_rts001.c: error: 'MGR_U8_cmd_t' has no member named 'Payload'
sc_rts001.c: error: missing braces around initializer
```
(same for `sc_rts002.c`), plus RTS/ATS sources written against pre-Draco SC
headers fail to build after the Draco SC app update.

**Root cause:**
- A) `MGR_U8_cmd_t` (`components/mgr/fsw/cfs/src/mgr_msg.h`) is a flat struct
  (`CmdHeader` + `U8`); there is no `Payload` wrapper. Tables were written
  against a hypothetical nested `Payload.U8` layout.
- B) `SC_RtsTable001_t` is a union whose single struct member `rts` must be
  brace-wrapped (`.rts = { ... }`). The original used flat cross-level
  designators mixed with a block initializer, tripping `-Wmissing-braces`.
- C) Draco renamed SC command structure types and payload fields:

  | Pre-Draco | Draco 7.0.0 |
  |---|---|
  | `SC_RtsCmd_t` | `SC_StartRtsCmd_t` / `SC_EnableRtsCmd_t` |
  | `SC_RtsGrpCmd_t` | `SC_StartRtsGrpCmd_t` / `SC_EnableRtsGrpCmd_t` |
  | `.RtsId` | `.Payload.RtsNum` |

**Fix:** In `cfg/nos3_defs/tables/sc_rts001.c` and `sc_rts002.c`, use the nested
form matching the convention in `sc_rts025.c` / `sc_rts026.c`:
```c
SC_RtsTable001_t SC_Rts001 = {
    .rts = {
        .hdr1.WakeupCount = 0,
        .cmd1.CmdHeader   = CFE_MSG_CMD_HDR_INIT(MGR_CMD_MID, SC_MEMBER_SIZE(cmd1), MGR_SET_MODE_CC, 0x00),
        .cmd1.U8          = MGR_SAFE_MODE,
    }
};
```
(sc_rts002 identical with `MGR_SCIENCE_MODE`.) NOS3 mission RTS/ATS tables
(`sc_rts001.c`, `sc_ats1.c`, `sc_rts003.c`) were replaced with minimal SC v7.0.0
reference tables; reference examples live under `fsw/apps/sc/fsw/tables/`.

**Verification:** `make config && make fsw`; confirm absence of `has no member
named 'Payload'` and `missing braces around initializer`. SC table objects
compile under the Draco SC headers.
</content>
