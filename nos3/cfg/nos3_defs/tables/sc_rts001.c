/************************************************************************
 * NASA Docket No. GSC-19,200-1, and identified as "cFS Draco"
 *
 * Copyright (c) 2023 United States Government as represented by the
 * Administrator of the National Aeronautics and Space Administration.
 * All Rights Reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License"); you may
 * not use this file except in compliance with the License. You may obtain
 * a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 ************************************************************************/

/**
 * @file
 *   RTS 001 -- Enter SAFE Mode
 *
 * Triggered by LC AP0 (BATTERY_LOW) or SC auto-start at power-on.
 * Sends MGR SET_MODE command with SAFE_MODE value.
 */

#include "cfe.h"
#include "cfe_tbl_filedef.h"

#include "sc_tbldefs.h"
#include "sc_platform_cfg.h"
#include "sc_msgdefs.h"
#include "sc_msgids.h"
#include "sc_msg.h"

#include "mgr_msgids.h"
#include "mgr_msg.h"
#include "mgr_app.h"

/* DTU continuous-telemetry sensor enables (see revertible block below) */
#include "generic_mag_msgids.h"
#include "generic_mag_msg.h"
#include "generic_imu_msgids.h"
#include "generic_imu_msg.h"
#include "generic_fss_msgids.h"
#include "generic_fss_msg.h"
#include "generic_css_msgids.h"
#include "generic_css_msg.h"

typedef struct
{
    SC_RtsEntryHeader_t hdr1;
    MGR_U8_cmd_t        cmd1;
    /* DTU: enable RTS 002, 003, 004, 005 so LC-AP-driven RTSs can start when
       their AP fires. SC defaults all RTSs to disabled; RTS 001 runs at boot
       because AP0 BATTERY_LOW fires immediately on a zero-init EPS packet,
       so we piggyback RTS-enable commands here.
       SC_NUMBER_OF_RTS bumped to 5 to make room for RTS 005 (FOV-exit
       Recovery: SAFE entry + AP3 rearm). AP4 SCIENCE_EXIT now targets
       RTS 005, while AP0 BATTERY_LOW continues to fire RTS 001 (no AP
       rearm), preventing a SCIENCE -> SAFE -> SCIENCE flap if battery
       drains while the spacecraft is still inside the Denmark FOV. */
    SC_RtsEntryHeader_t hdr2;
    SC_EnableRtsCmd_t   cmd2;
    SC_RtsEntryHeader_t hdr3;
    SC_EnableRtsCmd_t   cmd3;
    SC_RtsEntryHeader_t hdr4;
    SC_EnableRtsCmd_t   cmd4;
    SC_RtsEntryHeader_t hdr5;
    SC_EnableRtsCmd_t   cmd5;
    /* ===== DTU CONTINUOUS-TELEMETRY sensor enables (boot-time) =================
       Enables MAG/IMU/FSS/CSS at power-on so device/HK telemetry flows from
       boot (matches the old god_view_capture.py behavior; keeps the Kibana
       Sensor Ground Truth panels populated end to end without waiting for a
       science overpass). SCH slots 41-44 then drive REQ_DATA at 1 Hz.

       To return to MISSION-TRUTH (sensors only enabled during a science
       overpass), delete cmd6..cmd9 + hdr6..hdr9 here AND their initializers
       below, and drop the four generic_*_msg(ids).h includes above. The same
       enables already live in sc_rts031.c (science mode), which fires on the
       Denmark/CONUS pass, so mission-truth is the no-op fallback.
       Do NOT add THRUSTER (disabled in sc-mission-config.xml).
       ========================================================================= */
    SC_RtsEntryHeader_t       hdr6;
    GENERIC_MAG_NoArgs_cmd_t  cmd6;
    SC_RtsEntryHeader_t       hdr7;
    GENERIC_IMU_NoArgs_cmd_t  cmd7;
    SC_RtsEntryHeader_t       hdr8;
    GENERIC_FSS_NoArgs_cmd_t  cmd8;
    SC_RtsEntryHeader_t       hdr9;
    GENERIC_CSS_NoArgs_cmd_t  cmd9;
} SC_RtsStruct001_t;

typedef union
{
    SC_RtsStruct001_t rts;
    uint16            buf[SC_RTS_BUFF_SIZE];
} SC_RtsTable001_t;

#define SC_MEMBER_SIZE(member) (sizeof(((SC_RtsStruct001_t *)0)->member))

SC_RtsTable001_t SC_Rts001 = {
    /* Send MGR SET_MODE SAFE at wakeup 0 */
    .rts.hdr1.WakeupCount = 0,
    .rts.cmd1.CmdHeader   = CFE_MSG_CMD_HDR_INIT(MGR_CMD_MID, SC_MEMBER_SIZE(cmd1), MGR_SET_MODE_CC, 0x00),
    .rts.cmd1.U8          = MGR_SAFE_MODE,

    /* Enable RTS 004 (force-SAFE) FIRST so it is armed before LC begins sampling
       the fault/SAFE actionpoints. AP0 (battery-low), AP5 (HS reset), AP6
       (orbit-low) and AP7 (solar-off) all target RTS 4; if RTS 4 is not yet
       enabled when one of them first trips at cold start, SC replies "Start RTS
       004 Rejected: RTS Disabled" and LC latches that AP to passive (one-shot),
       which then blocks the autonomous SAFE chain. Enabling RTS 4 at the first
       wakeup (before RTS 2/3/5) closes that boot race. In SC builds with
       NUMBER_OF_RTS = 5, AP6 and AP7 also target RTS 4 (see lc_def_adt.c) since
       dedicated RTS 006/007 would be Invalid RTS ID at this build's limit. */
    .rts.hdr2.WakeupCount = 1,
    .rts.cmd2             = {CFE_MSG_CMD_HDR_INIT(SC_CMD_MID, SC_MEMBER_SIZE(cmd2), SC_ENABLE_RTS_CC, 0x00)},
    .rts.cmd2.Payload.RtsNum = SC_RTS_NUM_INITIALIZER(4),

    /* Enable RTS 003 (RW desaturation) so LC AP2 RW-offline can start it */
    .rts.hdr3.WakeupCount = 1,
    .rts.cmd3             = {CFE_MSG_CMD_HDR_INIT(SC_CMD_MID, SC_MEMBER_SIZE(cmd3), SC_ENABLE_RTS_CC, 0x00)},
    .rts.cmd3.Payload.RtsNum = SC_RTS_NUM_INITIALIZER(3),

    /* Enable RTS 002 (SCIENCE) so LC AP3 Denmark-entry can start it (not boot-
       critical: AP3 only trips over the geographic FOV, never at cold start). */
    .rts.hdr4.WakeupCount = 1,
    .rts.cmd4             = {CFE_MSG_CMD_HDR_INIT(SC_CMD_MID, SC_MEMBER_SIZE(cmd4), SC_ENABLE_RTS_CC, 0x00)},
    .rts.cmd4.Payload.RtsNum = SC_RTS_NUM_INITIALIZER(2),

    /* Enable RTS 005 (FOV-exit Recovery: SAFE entry + AP3 rearm) so LC AP4
       SCIENCE_EXIT can start it. RTS 005 is the rearm-aware counterpart to
       RTS 001 specifically for the geographic FOV-exit transition. */
    .rts.hdr5.WakeupCount = 1,
    .rts.cmd5             = {CFE_MSG_CMD_HDR_INIT(SC_CMD_MID, SC_MEMBER_SIZE(cmd5), SC_ENABLE_RTS_CC, 0x00)},
    .rts.cmd5.Payload.RtsNum = SC_RTS_NUM_INITIALIZER(5),

    /* ===== DTU CONTINUOUS-TELEMETRY sensor enables (boot-time) =====
       Delete this whole block (and the matching struct members + includes) to
       return to mission-truth (sensors only enabled by sc_rts031.c science). */
    .rts.hdr6.WakeupCount = 1,
    .rts.cmd6.CmdHeader   = CFE_MSG_CMD_HDR_INIT(GENERIC_MAG_CMD_MID, SC_MEMBER_SIZE(cmd6), GENERIC_MAG_ENABLE_CC, 0x00),
    .rts.hdr7.WakeupCount = 1,
    .rts.cmd7.CmdHeader   = CFE_MSG_CMD_HDR_INIT(GENERIC_IMU_CMD_MID, SC_MEMBER_SIZE(cmd7), GENERIC_IMU_ENABLE_CC, 0x00),
    .rts.hdr8.WakeupCount = 1,
    .rts.cmd8.CmdHeader   = CFE_MSG_CMD_HDR_INIT(GENERIC_FSS_CMD_MID, SC_MEMBER_SIZE(cmd8), GENERIC_FSS_ENABLE_CC, 0x00),
    .rts.hdr9.WakeupCount = 1,
    .rts.cmd9.CmdHeader   = CFE_MSG_CMD_HDR_INIT(GENERIC_CSS_CMD_MID, SC_MEMBER_SIZE(cmd9), GENERIC_CSS_ENABLE_CC, 0x00),
};

CFE_TBL_FILEDEF(SC_Rts001, SC.RTS_TBL001, SC RTS001 Enter SAFE Mode, sc_rts001.tbl)
