# SB sequence-gap detector emitting wrap-around false positives

**Status:** Resolved

**Symptom:** A replay produced 652 `sb_sequence_gap` tags, 268 of which carried
`sb_gap_size >= 16000`, near the 14-bit counter range of 0x3FFE. These are
counter wrap-arounds, not dropped packets.

**Root cause:** The per-MID Software Bus sequence-gap detector (a ruby filter in
`nos3/elk/logstash.conf`) computed the raw difference between consecutive
sequence counts without accounting for the 14-bit counter wrapping back to 0.

**Fix:** Refined the per-MID gap detector to treat any gap `>= 8192` (more than
half the wrap range) as a wrap: set `sb_seq_wrap=true` and skip the
`sb_sequence_gap` tag. Real publisher overruns produce small forward gaps.

**Verification:** Tag count fell from 652 to 321, with the remaining 321
clustered in `sb_gap_size = 1..41`, matching plausible UDP/pipe drops; no
monotonic climb.
</content>
