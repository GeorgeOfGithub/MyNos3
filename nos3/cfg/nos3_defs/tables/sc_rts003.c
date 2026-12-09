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
 *   RTS 003: Reaction Wheel Desaturation
 *
 * Triggered by LC AP2 (RW_OFFLINE: DeviceEnabled_RW0 == 0).
 * Enables the magnetic torquer to dump wheel momentum, waits 10 SCH
 * wakeup ticks (~10 s at 1 Hz), then disables the torquer.
 */

#include "cfe.h"
#include "cfe_tbl_filedef.h"

#include "sc_tbldefs.h"
#include "sc_platform_cfg.h"
#include "sc_msgdefs.h"
#include "sc_msgids.h"
#include "sc_msg.h"

#include "generic_torquer_msgids.h"
#include "generic_torquer_msg.h"

typedef struct
{
    SC_RtsEntryHeader_t           hdr1;
    GENERIC_TORQUER_NoArgs_cmd_t  cmd1; /* ENABLE torquer */
    SC_RtsEntryHeader_t           hdr2;
    GENERIC_TORQUER_NoArgs_cmd_t  cmd2; /* DISABLE torquer */
} SC_RtsStruct003_t;

typedef union
{
    SC_RtsStruct003_t rts;
    uint16            buf[SC_RTS_BUFF_SIZE];
} SC_RtsTable003_t;

#define SC_MEMBER_SIZE(member) (sizeof(((SC_RtsStruct003_t *)0)->member))

SC_RtsTable003_t SC_Rts003 = {
    .rts = {
        /* Enable torquer at wakeup 0 */
        .hdr1.WakeupCount = 0,
        .cmd1.CmdHeader   = CFE_MSG_CMD_HDR_INIT(GENERIC_TORQUER_CMD_MID, SC_MEMBER_SIZE(cmd1), GENERIC_TORQUER_ENABLE_CC, 0x00),

        /* Disable torquer after 10 wakeup ticks (~10 s at 1 Hz SCH) */
        .hdr2.WakeupCount = 10,
        .cmd2.CmdHeader   = CFE_MSG_CMD_HDR_INIT(GENERIC_TORQUER_CMD_MID, SC_MEMBER_SIZE(cmd2), GENERIC_TORQUER_DISABLE_CC, 0x00),
    }
};

CFE_TBL_FILEDEF(SC_Rts003, SC.RTS_TBL003, SC RTS003 RW Desaturation, sc_rts003.tbl)
