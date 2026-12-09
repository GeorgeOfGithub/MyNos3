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
 *  The CFS Housekeeping (HK) Application Copy Table Definition
 */

/************************************************************************
** Includes
*************************************************************************/
#include "cfe.h"
#include "cfe_msgids.h"
#include "hk_mission_cfg.h"
#include "hk_msgids.h"
#include "hk_tbl.h"
#include "cfe_tbl_filedef.h"
#include "cfe_sb_extern_typedefs.h"

/* Component HK TLM MIDs */
#include "generic_adcs_msgids.h"
#include "generic_css_msgids.h"
#include "generic_eps_msgids.h"
#include "generic_fss_msgids.h"
#include "generic_imu_msgids.h"
#include "generic_mag_msgids.h"
#include "generic_radio_msgids.h"
#include "generic_reaction_wheel_msgids.h"
#include "generic_star_tracker_msgids.h"
#include "generic_torquer_msgids.h"
#include "mgr_msgids.h"
#include "novatel_oem615_msgids.h"
#include "sample_msgids.h"

HK_CopyTable_Array_t HK_CopyTable = {
    /*         inputMid        inputOffset     outputMid    outputOffset  numBytes*/

    /*   0 */ {
        CFE_SB_MSGID_WRAP_VALUE(CFE_EVS_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        12,
        4,
    },
    /*   1 */
    {
        CFE_SB_MSGID_WRAP_VALUE(CFE_TIME_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        16,
        4,
    },
    /*   2 */
    {
        CFE_SB_MSGID_WRAP_VALUE(CFE_SB_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        20,
        4,
    },
    /*   3 */
    {
        CFE_SB_MSGID_WRAP_VALUE(CFE_ES_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        24,
        4,
    },
    /*   4 */
    {
        CFE_SB_MSGID_WRAP_VALUE(CFE_TBL_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        28,
        4,
    },

    /* Component housekeeping aggregation: CommandError+CommandCount (2 bytes each), select payload fields */

    /*   5 */ /* EPS: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_EPS_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        32,
        2,
    },
    /*   6 */ /* EPS: BatteryVoltage (uint16) */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_EPS_HK_TLM_MID),
        16,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        34,
        2,
    },
    /*   7 */ /* GPS: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(NOVATEL_OEM615_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        36,
        2,
    },
    /*   8 */ /* ADCS: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_ADCS_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        38,
        2,
    },

    /*   9 */ /* IMU: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_IMU_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        40,
        2,
    },
    /*  10 */ /* CSS: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_CSS_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        42,
        2,
    },
    /*  11 */ /* FSS: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_FSS_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        44,
        2,
    },
    /*  12 */ /* MAG: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_MAG_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        46,
        2,
    },
    /*  13 */ /* RW: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_RW_APP_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        48,
        2,
    },
    /*  14 */ /* Radio: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_RADIO_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        50,
        2,
    },
    /*  15 */ /* StarTracker: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_STAR_TRACKER_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        52,
        2,
    },
    /*  16 */ /* Torquer: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(GENERIC_TORQUER_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        54,
        2,
    },
    /*  17 */ /* MGR: CommandErrorCount + CommandCount + SpacecraftMode */
    {
        CFE_SB_MSGID_WRAP_VALUE(MGR_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        56,
        3,
    },
    /*  18 */ /* MGR: SciPassCount (uint16 at offset 28 in MGR_Hk_tlm_t) */
    {
        CFE_SB_MSGID_WRAP_VALUE(MGR_HK_TLM_MID),
        28,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        59,
        2,
    },
    /*  19 */ /* Sample: CommandErrorCount + CommandCount */
    {
        CFE_SB_MSGID_WRAP_VALUE(SAMPLE_HK_TLM_MID),
        12,
        CFE_SB_MSGID_WRAP_VALUE(HK_COMBINED_PKT1_MID),
        61,
        2,
    },
    /*  20 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  21 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  22 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  23 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  24 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  25 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  26 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  27 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  28 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  29 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  30 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  31 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  32 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  33 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  34 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  35 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  36 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  37 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  38 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  39 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  40 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  41 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  42 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  43 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  44 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  45 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  46 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  47 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  48 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  49 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  50 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  51 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  52 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  53 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  54 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  55 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  56 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  57 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  58 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  59 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  60 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  61 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  62 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  63 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  64 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  65 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  66 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  67 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  68 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  69 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  70 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  71 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  72 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  73 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  74 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  75 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  76 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  77 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  78 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  79 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  80 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  81 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  82 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  83 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  84 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  85 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  86 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  87 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  88 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  89 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  90 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  91 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  92 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  93 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  94 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  95 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  96 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  97 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  98 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /*  99 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 100 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 101 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 102 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 103 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 104 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 105 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 106 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 107 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 108 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 109 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 110 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 111 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 112 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 113 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 114 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 115 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 116 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 117 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 118 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 119 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 120 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 121 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 122 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 123 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 124 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 125 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 126 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
    /* 127 */
    {
        CFE_SB_MSGID_RESERVED,
        0,
        CFE_SB_MSGID_RESERVED,
        0,
        0,
    },
};

/*
** Table file header
*/
CFE_TBL_FILEDEF(HK_CopyTable, HK.CopyTable, HK Copy Tbl, hk_cpy_tbl.tbl)

/************************/
/*  End of File Comment */
/************************/
