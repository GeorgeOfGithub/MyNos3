# DS FILE CREATE error on cold boot (destination dir race)

**Status:** Resolved

**Symptom:** Shortly after a cold boot: `DS 15: FILE CREATE error: result = -1,
dest = 0, name = '/data/evs/...'` (EID 15 = `DS_CREATE_FILE_ERR_EID`,
`ds_file.c:502`). DS then silently drops event packets for that destination
until a later retry succeeds.

**Root cause:** DS destination 0 uses `Pathname = "/data/evs"`
(`ds_file_tbl.c:66-80`), mapped to `./data/evs` via
`OS_FileSysAddFixedMap("./data", "/data")` in PSP startup. `ci_launch.sh:47`
runs `sudo mkdir -p $FSW_DIR/data/{cam,evs,hk,inst}` on the host before
`docker run`. On a cold boot the host-side mkdir and the container's first DS
file create can race: if `core-cpu1` starts before the mkdir settles in the
bind-mounted tree, the first `OS_creat` returns -1. Self-healing on retry but
still surfaces an error in Kibana.

**Fix:** Add an in-container mkdir to `nos3/scripts/fsw/fsw_respawn.sh` just
before the respawn loop (CWD is `$FSW_DIR`; container runs as root, no sudo):
```bash
mkdir -p ./data/cam ./data/evs ./data/hk ./data/inst
```
Belt-and-suspenders: also runs on every FSW respawn (mid-sim restarts) where the
host-side mkdir is not re-run.

**Verification:** Cold-boot test
(`rm -rf fsw/build/exe/cpu1/data/evs; make launch; sleep 30`): `FILE CREATE
error` count 0; `data/evs/*.ds` files present.
</content>
