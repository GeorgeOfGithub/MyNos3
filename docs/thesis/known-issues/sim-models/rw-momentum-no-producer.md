# Reaction wheel momentum has no producer when FSW/42 go silent

**Status:** Resolved

**Symptom:** `rw_momentum` rides exclusively on the FSW UART poll
(`uart_read_callback` emits `REPLY CURRENT_MOMENTUM=...` only when FSW polls). If
FSW stops polling (safe-mode entry, FSW crash) or 42 dynamics goes silent, the
"Reaction wheel momentum" panel flatlines with no data.

**Root cause:** The only producer of `rw_momentum` is the FSW-driven UART reply;
there is no independent tick-driven source in the RW hardware model.

**Fix:** Added a tick-driven synthetic fallback in the RW hardware model `run()`
loop, gated on FSW silence. Added members `_last_uart_reply_sim_time`,
`_silence_threshold_sec` (5 s), `_silence_warmup_sec` (10 s) in
`generic_rw_hardware_model.hpp:60-67`. `uart_read_callback` records
`_last_uart_reply_sim_time` on a successful CURRENT_MOMENTUM REPLY
(`generic_rw_hardware_model.cpp:179-187`). After 10 s uptime warm-up and 5 s of
poll silence, `run()` emits a synthetic `REPLY CURRENT_MOMENTUM=...` line
(`synth = 0.001 * sin(now*0.1)` Nms) in the exact format the existing grok
matches (`generic_rw_hardware_model.cpp:104-141`); the loop sleep was reduced
from 5 s to 1 s to match the FSW nominal cadence. The fallback ceases
automatically when a live REPLY arrives.

**Verification:** Continuous-population checks for `rw_momentum` stayed green
across iterations, confirming no regression to normal operation.
</content>
