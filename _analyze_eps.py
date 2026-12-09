#!/usr/bin/env python3
"""Parse nos3 sim log EPS_TLM lines and summarize solar/SoC by sun state."""
import re
import sys

LOG = sys.argv[1] if len(sys.argv) > 1 else "sims/build/bin/2026-12-09-nos3-sim-log.txt"
pat = re.compile(
    r"EPS_TLM solar=([-0-9.e+]+) used=([-0-9.e+]+) balance=([-0-9.e+]+) "
    r"wh=([-0-9.e+]+) mv=([0-9]+) soc=([-0-9.e+]+) sun=([0-9]+)"
)
recs = []
with open(LOG, "r", errors="replace") as f:
    for ln in f:
        if "EPS_TLM" not in ln:
            continue
        m = pat.search(ln)
        if m:
            recs.append((
                ln[:23],
                float(m.group(1)),  # solar W
                float(m.group(2)),  # used W
                float(m.group(3)),  # balance W
                float(m.group(4)),  # wh
                float(m.group(6)),  # soc %
                int(m.group(7)),   # sun flag
            ))

print("total EPS_TLM records:", len(recs))
if not recs:
    sys.exit(0)
print("t0:", recs[0][0])
print("t1:", recs[-1][0])

sun1 = [r for r in recs if r[6] == 1]
sun0 = [r for r in recs if r[6] == 0]
print(f"sun=1 samples: {len(sun1)}   sun=0 samples: {len(sun0)}")

if sun1:
    s = [r[1] for r in sun1]
    soc = [r[5] for r in sun1]
    nz = [r for r in sun1 if r[1] > 0]
    z = [r for r in sun1 if r[1] == 0]
    print(f"IN SUN solar: min={min(s):.3f} max={max(s):.3f} mean={sum(s)/len(s):.3f} W")
    print(f"IN SUN solar>0: {len(nz)}/{len(sun1)} samples")
    if nz:
        print(f"  first solar>0: {nz[0][0]}  solar={nz[0][1]:.3f} W  soc={nz[0][5]:.2f}%")
        print(f"  last  solar>0: {nz[-1][0]}  solar={nz[-1][1]:.3f} W  soc={nz[-1][5]:.2f}%")
    if z:
        print(f"  first zero-solar-in-sun: {z[0][0]}")
    print(f"IN SUN soc: {soc[0]:.2f} -> {soc[-1]:.2f}  ({soc[-1]-soc[0]:+.2f}%)")

if sun0:
    soc0 = [r[5] for r in sun0]
    print(f"ECLIPSE soc: {soc0[0]:.2f} -> {soc0[-1]:.2f}  ({soc0[-1]-soc0[0]:+.2f}%)")

# sun transitions
tr = []
prev = recs[0][6]
for r in recs:
    if r[6] != prev:
        tr.append((r[0], prev, r[6]))
        prev = r[6]
print("sun transitions (time, from->to):")
for t in tr[:30]:
    print("  ", t[0], f"{t[1]}->{t[2]}")

# SoC trajectory samples
print("\nSoC trajectory (every 1/12 of run):")
step = max(1, len(recs) // 12)
for i in range(0, len(recs), step):
    r = recs[i]
    print(f"  {r[0]}  sun={r[6]} solar={r[1]:7.3f} W used={r[2]:6.3f} W soc={r[5]:6.2f}% wh={r[3]:7.3f}")
r = recs[-1]
print(f"  {r[0]}  sun={r[6]} solar={r[1]:7.3f} W used={r[2]:6.3f} W soc={r[5]:6.2f}% wh={r[3]:7.3f}")
