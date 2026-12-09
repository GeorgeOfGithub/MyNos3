# GNSS GS responder ping timeouts under LEO latency jitter

**Status:** Resolved

**Symptom:** After the headless COSMOS fix, every dispatched ping logged `WARN:
timeout, seq=N not echoed within 2.0s`, even though FSW HK fields (`cmd_count`,
`last_ping_seq`, `ping_count`) were advancing, that is, the echo was happening
just outside the polling deadline.

**Root cause:** The responder's `ECHO_TIMEOUT_S = 2.0` in
`nos3/gsw/cosmos/COMPONENTS/GENERIC_GNSS/lib/gnss_gs_responder_task.rb` was below
the actual round-trip latency. Measured round-trips ranged 438-2931 ms, with
occasional missed mirror packets forcing a 2-cycle HK wait that pushed some
echoes past 3 s.

**Fix:** Raised `ECHO_TIMEOUT_S` to 5.0 (above the observed 90th-percentile
2931 ms, below the `POLL_INTERVAL_S = 5.0` so the ~6 s ping cadence is
preserved). Captured `send_time = Time.now` immediately after the `cmd(...)`
call, set `deadline = send_time + ECHO_TIMEOUT_S`, and added an `elapsed_ms`
measurement to both the success and timeout log lines.

**Verification:** After relaunch, the first pass closed all round-trips
(uplinks=3, round-trip closed=3, timeouts=0; latencies 1330/1419/2121 ms).
Elasticsearch `tags:gnss_gs_ping_roundtrip` and `cmd_count>1` both 11; `GS_PING`
EVS events = 4.
</content>
