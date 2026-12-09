#ifndef _DS_INDICES_H_
#define _DS_INDICES_H_

/*
** cFS Includes
*/
#include "cfe_msgids.h"
/* cf_msgids.h: CF app not in default NOS3 Draco build - commented out */
/* ci_msgids.h: CI app does not generate per-CPU msgids - commented out */
//#include "cs_msgids.h"
#include "ds_msgids.h"
#include "fm_msgids.h"
//#include "hk_msgids.h"
//#include "hs_msgids.h"
#include "lc_msgids.h"
//#include "md_msgids.h"
//#include "mm_msgids.h"
#include "sc_msgids.h"
/* sch_msgids.h: SCH app does not generate per-CPU msgids - commented out */
/* to_msgids.h: TO app does not generate per-CPU msgids - commented out */

/*
** Component Include Files
*/
#include "cam_msgids.h"
#include "generic_reaction_wheel_msgids.h"
#include "novatel_oem615_msgids.h"
#include "sample_msgids.h"
#include "generic_css_msgids.h"
#include "generic_mag_msgids.h"

/**********************
*     DS Index IDs
***********************/
#define FILE_ALL_EVENTS 0
#define FILE_ALL_APP_HK_PKTS  1
#define FILE_ALL_APP_TLM_PKTS 2
#define FILE_ALL_HW_TLM_PKTS 3
#define FILE_CFE_APP_HK_PKTS  4
#define FILE_CFE_APP_TLM_PKTS 5
#define FILE_ALL_SAMPLE_INST_DATA  6

#endif /* _DS_INDICES_H_ */
