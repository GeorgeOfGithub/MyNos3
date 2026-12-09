/*
 * NOS3 / cFS Draco v7.0.0: Component MID mapping header
 *
 * Provides topic-ID-to-MsgId conversion macros for NOS3 generic hardware
 * component apps (0x1900/0x0900 base).  These are separate from the heritage
 * NASA apps which use the 0x1800/0x0800 base defined in cfe_msgid_api.h.
 *
 * Usage in each component's *_msgid_values.h:
 *   #include "nos3_component_msgid_mapping.h"
 *   #define GENERIC_EPS_CMD_TOPICID   0x1A
 *   #define GENERIC_EPS_CMD_MID  CFE_SB_MSGID_WRAP_VALUE( \
 *       CFE_PLATFORM_COMPONENT_CMD_TOPICID_TO_MIDV(GENERIC_EPS_CMD_TOPICID))
 */

#ifndef NOS3_COMPONENT_MSGID_MAPPING_H
#define NOS3_COMPONENT_MSGID_MAPPING_H

/*
 * NOS3 generic component apps: 0x1900/0x0900 base
 *   CMD  MID = 0x1900 | topic_id
 *   TLM  MID = 0x0900 | topic_id
 */
#define CFE_PLATFORM_COMPONENT_CMD_TOPICID_TO_MIDV(topic)  (0x1900 | (topic))
#define CFE_PLATFORM_COMPONENT_TLM_TOPICID_TO_MIDV(topic)  (0x0900 | (topic))

#endif /* NOS3_COMPONENT_MSGID_MAPPING_H */
