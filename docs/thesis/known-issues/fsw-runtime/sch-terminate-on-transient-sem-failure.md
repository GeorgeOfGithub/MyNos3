# SCH app terminates on transient OS_SEM_FAILURE under host CPU contention

**Status:** Resolved

**Symptom:** `SCH 2 SCH App: terminating, err = 0xFFFFFFFA` at sim time
~T+2:55, preceded by three `SCH 18 Multiple slots processed` warnings. The
schedule table dies with the app. `0xFFFFFFFA` decodes as signed -6
(`OS_SEM_FAILURE`, `osapi-error.h:102`).

**Root cause:** `SCH_AppMain` in `nos3/fsw/apps/sch/fsw/src/sch_app.c` treated
any `OS_BinSemTake` return other than `OS_SUCCESS` as fatal: it set
`RunStatus = APP_ERROR`, exited the loop, and called `CFE_ES_ExitApp`. Under
host CPU contention (ELK re-ingesting ~380k docs while FSW and ~19 sims started),
the NOS Engine timer thread can briefly detach the major-frame semaphore,
returning `OS_SEM_FAILURE` for one or two ticks before recovery; the upstream
code did not absorb that transient.

**Fix:** Introduced a consecutive-failure counter
(`SCH_SEM_FAIL_TOLERANCE = 100`) inside `SCH_AppMain`. On
`OS_BinSemTake != OS_SUCCESS` under the threshold, it sleeps one nominal tick
(1000 ms `OS_TaskDelay`), resets `Status` to `OS_SUCCESS`, sets a skip flag so
`SCH_ProcessScheduleTable` is bypassed that iteration, and continues; a
successful take resets the counter. Only after 100 consecutive failures (~100 s
of total starvation) is the upstream APP_ERROR path taken. Contained to
`SCH_AppMain`; no public API change.

**Verification:** After rebuild and relaunch under the same cold-start
contention, zero `SCH App: terminating` events and zero SCH exit-app events; SCH
stayed alive across the validation window.
</content>
