# WSL2 POSIX mqueue EAGAIN misclassified as fatal OS error

**Status:** Resolved

**Symptom:** Every app polling a cFS pipe saw a fatal OS error on each empty
check cycle; the TO app crashed on the first main-loop iteration, taking down
all telemetry output.

**Root cause:** WSL2's kernel returns `errno = EAGAIN` (not POSIX `ETIMEDOUT`)
from `mq_timedreceive()` on empty non-blocking polls. `OS_QueueGet_Impl()` in
`nos3/fsw/osal/src/os/nos/src/os-impl-queues.c` only checked for `ETIMEDOUT`, so
`EAGAIN` fell through to the generic error path returning `OS_ERROR` instead of
`OS_QUEUE_EMPTY`. In `nos3/fsw/apps/to/fsw/src/to_app.c`, `TO_App_Main()`
treated any `CFE_SB_ReceiveBuffer()` failure as fatal
(`CFE_ES_RunStatus_APP_ERROR`).

**Fix:**
- `os-impl-queues.c`: in non-blocking (`OS_CHECK`) mode map both `EAGAIN` and
  `ETIMEDOUT` to `OS_QUEUE_EMPTY`; for timed waits map `ETIMEDOUT` to
  `OS_QUEUE_TIMEOUT` and other errno to `OS_ERROR`.
- `to_app.c`: log pipe-read failures at `DEBUG` (not `ERROR`), and replace the
  fatal `APP_ERROR` exit with a recovery cycle (`TO_ProcessNewCmds` /
  `TO_ProcessTlmPipes` / `TO_SendOutData`) that continues the loop.

**Verification:** TO app survives transient empty-queue polls on WSL2; telemetry
output stays up; behavior matches native Linux.
</content>
