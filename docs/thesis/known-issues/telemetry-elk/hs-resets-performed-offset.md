# HS resets-performed decoded at wrong HK wire offset

**Status:** Resolved

**Symptom:** Panel `_exists_: "hs_resets_performed"` returned 0 hits because the
field had no producer; an initial decode attempt at wire offset 20 produced a
constant nonsense value of 257.

**Root cause:** No producer emitted `hs_resets_performed`. The dashboard
description claimed HS_HK_TLM wire offset 20, but the cFS `HS_HkTlm_Payload_t`
struct (`nos3/fsw/apps/hs/config/default_hs_msgstruct.h:198-221`) has 8 bytes of
u8 state fields (command counters + 6 monitor states + SpareBytes) before
`ResetsPerformed`, putting the real offset at 24. Offset 20 read 0x0101 =
CurrentAlivenessState | (CurrentCPUHogState << 8) = 257.

**Fix:** Decoded at the correct offset 24. Changes:
`nos3/scripts/god_view_capture.py` HS_HK_TLM_MID decode list added
`("resets_performed", 24, "<H")`; `nos3/elk/logstash.conf` hk_decoded section
renamed `resets_performed` to `hs_resets_performed` and converted to integer;
`nos3/elk/index_template.json` added `hs_resets_performed: long` and
`hs_failed_app: text+keyword`; `nos3/elk/build_kibana_dashboards.py:1178`
corrected the panel description to "wire offset 24 of HS_HK_TLM payload".

**Verification:** 304 docs now carry `hs_resets_performed = 0`, the correct
value for a healthy boot with no processor resets.
</content>
