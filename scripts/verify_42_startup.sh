#!/usr/bin/env bash
# verify_42_startup.sh
#
# Cold-restart the NOS3 sim and check that sc01-fortytwo exceeds 5% CPU
# within 90 s of becoming RUNNING.
#
# Exit codes:
#   0  PASS  - 42 reached >5% CPU within the polling window.
#   1  FAIL  - 42 stayed at <=5% CPU (the hang we are debugging) or the
#              container never came up, or make launch failed.
#   2  SETUP - infra failure (cannot cd, sudo missing, etc.)
#
# Logs written to /tmp/verify_42_*.log so that successive runs are
# overwritten and do not pollute the workspace.

set -u

REPO=/workspaces/dtu-satellite-supply-chain-NOS3-Draco
NOS3="$REPO/nos3"
RUN_LABEL="${1:-$(date +%H%M%S)}"
RESULT_DIR="$REPO/debug/runs/$RUN_LABEL"
mkdir -p "$RESULT_DIR" || { echo "FAIL: cannot create $RESULT_DIR"; exit 2; }

stamp() { date "+%Y-%m-%dT%H:%M:%S"; }

echo "[verify $(stamp)] === run label=$RUN_LABEL ==="
cd "$NOS3" || { echo "FAIL: cannot cd to $NOS3"; exit 2; }

# ----- COLD STOP --------------------------------------------------------
echo "[verify $(stamp)] cold-stop ..."
make stop >"$RESULT_DIR/stop.log" 2>&1 || true

# Belt-and-suspenders: kill remaining sim/sat containers (stop.sh has known
# filter bugs - it filters name=sc_* / nos_* but real names use hyphens).
docker ps -aq --filter "name=^sc[0-9]+-" 2>/dev/null | xargs -r docker rm -f >/dev/null 2>&1 || true
docker ps -aq --filter "name=^nos-" 2>/dev/null | xargs -r docker rm -f >/dev/null 2>&1 || true
docker ps -aq --filter "name=^cosmos-openc3-operator" 2>/dev/null | xargs -r docker rm -f >/dev/null 2>&1 || true

# Drop the per-spacecraft network so each launch gets a fresh bridge.
# Keep nos3-core (ELK/Cosmos shared network). ci_launch.sh recreates as needed.
docker network ls --format '{{.Name}}' 2>/dev/null \
    | grep -E '^nos3-sc[0-9]+$' \
    | xargs -r docker network rm >/dev/null 2>&1 || true

# ----- COLD LAUNCH ------------------------------------------------------
echo "[verify $(stamp)] make launch (background) ..."
( cd "$NOS3" && make launch ) >"$RESULT_DIR/launch.log" 2>&1 &
LAUNCH_PID=$!

# Wait up to 240 s for sc01-fortytwo to be 'running'.
state=""
for i in $(seq 1 240); do
    state=$(docker inspect -f '{{.State.Running}}' sc01-fortytwo 2>/dev/null || true)
    if [ "$state" = "true" ]; then
        echo "[verify $(stamp)] sc01-fortytwo running (waited ${i}s)"
        break
    fi
    sleep 1
done

if [ "$state" != "true" ]; then
    echo "[verify $(stamp)] FAIL: sc01-fortytwo not running within 240 s"
    wait $LAUNCH_PID 2>/dev/null
    docker ps -a > "$RESULT_DIR/docker_ps_fail.txt" 2>&1 || true
    exit 1
fi

# ----- POLL CPU ---------------------------------------------------------
# 42 always bursts to ~25% CPU during its 18-socket bind/accept walk in the
# first ~5 s. We must measure SUSTAINED load: 42 doing real dynamics work
# means the CPU stays elevated. A hung accept() drops CPU to 0.00%.
#
# Strategy: poll every 2 s for 90 s. PASS when, in the last 30 s of the
# window, at least 5 of ~15 samples exceed 5%.
START_TS=$(date +%s)
DEADLINE=$((START_TS + 90))
> "$RESULT_DIR/cpu_samples.tsv"
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
    CPU=$(docker stats --no-stream --format '{{.CPUPerc}}' sc01-fortytwo 2>/dev/null | tr -d '%' | head -n1)
    NOW=$(date +%s)
    printf "%s\t%s\n" "$NOW" "${CPU:-NA}" >>"$RESULT_DIR/cpu_samples.tsv"
    sleep 2
done

# Tail-window evaluation: how many samples in the last 30 s exceeded 5%?
TAIL_CUTOFF=$(($(date +%s) - 30))
HOT=$(awk -v cut="$TAIL_CUTOFF" '
    $1 != "" && $2 != "NA" && $1 >= cut && ($2+0) > 5.0 { c++ }
    END { print c+0 }
' "$RESULT_DIR/cpu_samples.tsv")
TAIL_TOTAL=$(awk -v cut="$TAIL_CUTOFF" '
    $1 != "" && $1 >= cut { c++ }
    END { print c+0 }
' "$RESULT_DIR/cpu_samples.tsv")
TAIL_MAX=$(awk -v cut="$TAIL_CUTOFF" '
    $1 != "" && $2 != "NA" && $1 >= cut && ($2+0) > m { m = $2+0 }
    END { printf "%.2f\n", m+0 }
' "$RESULT_DIR/cpu_samples.tsv")

if [ "${HOT:-0}" -ge 5 ]; then
    echo "[verify $(stamp)] PASS: sustained CPU ${HOT}/${TAIL_TOTAL} samples > 5%% in last 30 s (peak=${TAIL_MAX}%%)"
    wait $LAUNCH_PID 2>/dev/null
    exit 0
fi

echo "[verify $(stamp)] FAIL: only ${HOT}/${TAIL_TOTAL} samples > 5%% in last 30 s (peak=${TAIL_MAX}%%)"

# Capture forensic snapshot for failed runs - cheap and crucial.
{
    echo "=== docker stats sc01-fortytwo ==="
    docker stats --no-stream sc01-fortytwo 2>&1 || true
    echo
    echo "=== docker top sc01-fortytwo ==="
    docker top sc01-fortytwo 2>&1 || true
    echo
    PID=$(docker top sc01-fortytwo -o pid 2>/dev/null | awk 'NR==2 {print $1}')
    echo "=== /proc/$PID/wchan ==="
    sudo cat "/proc/$PID/wchan" 2>&1 || true
    echo
    echo "=== /proc/$PID/stack ==="
    sudo cat "/proc/$PID/stack" 2>&1 || true
    echo
    echo "=== inside container TCP (state, port) ==="
    docker exec sc01-fortytwo bash -c '
        awk "NR>1 {
            split(\$2, a, \":\")
            split(\$3, b, \":\")
            printf \"st=%s lport=%d rport=%d inode=%s\n\", \$4, strtonum(\"0x\"a[2]), strtonum(\"0x\"b[2]), \$10
        }" /proc/net/tcp
    ' 2>&1 || true
    echo
    echo "=== sc01-* container statuses ==="
    docker ps -a --filter "name=sc01-" 2>&1 || true
} > "$RESULT_DIR/hang_snapshot.txt" 2>&1

wait $LAUNCH_PID 2>/dev/null
exit 1
