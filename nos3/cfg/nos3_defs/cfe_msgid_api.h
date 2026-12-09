/*
 * NOS3 / cFS Draco v7.0.0: Mission MID API header
 *
 * Provides the topic-ID-to-MsgId conversion macros used by all heritage
 * cFS apps (0x1800/0x0800 base) when compiling under cFE Draco.
 *
 * The Draco API replaces raw integer MID defines with opaque CFE_SB_MsgId_t
 * values.  Each component's *_msgid_values.h uses these macros to compute
 * its MIDs at compile time.
 */

#ifndef CFE_MSGID_API_H
#define CFE_MSGID_API_H

#include "cfe_core_api_base_msgids.h"

/*
 * Heritage NASA apps: 0x1800/0x0800 base
 *   CMD  MID = 0x1800 | topic_id
 *   TLM  MID = 0x0800 | topic_id
 *
 * Guards prevent redefinition: cfe_core_api_base_msgids.h (included above)
 * pulls in default_cfe_core_api_msgid_mapping.h which defines these same
 * macros with equivalent values via CFE_PLATFORM_BASE_MIDVAL(). Without the
 * guards, -Werror causes a fatal "redefined" error for every TU that includes
 * both this header and any cFE core header.
 */
#ifndef CFE_PLATFORM_CMD_TOPICID_TO_MIDV
#define CFE_PLATFORM_CMD_TOPICID_TO_MIDV(topic)  (0x1800 | (topic))
#endif
#ifndef CFE_PLATFORM_TLM_TOPICID_TO_MIDV
#define CFE_PLATFORM_TLM_TOPICID_TO_MIDV(topic)  (0x0800 | (topic))
#endif

#endif /* CFE_MSGID_API_H */
