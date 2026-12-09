# Two-level config sync: cfg/nos3_defs -> cfg/build/nos3_defs

**Status:** Constraint

**Symptom (what breaks if violated):** Edits made directly to
`cfg/build/nos3_defs/` (or `cfg/build/InOut/`) silently regress on the next
`make config`, which regenerates the build copy from the `cfg/nos3_defs/` (and
`cfg/InOut/`) sources. Conversely, edits to the source files do not take effect
until `make config` re-copies them into `cfg/build/`. A confirmed instance:
`Inp_IPC.txt` Thruster entry (port 4280) was hand-patched to `OFF` in the build
copy while the source still read `RX`; the next `make config` would have
reintroduced `RX` and resurrected the 42 accept-loop hang.

**Root cause:** The build consumes only `cfg/build/nos3_defs/`, which is a
generated copy. `make config` (via `scripts/cfg/config.sh` -> `configure.py`)
overwrites the build tree from the `cfg/` sources on every invocation.
Two-level divergence (source vs build copy) is the structural trap.

**Fix (rules):** Always edit the SOURCE under `cfg/nos3_defs/` (and
`cfg/InOut/`), then run `make config` to propagate to `cfg/build/`. Never
hand-patch only the build copy. After config-affecting edits, verify parity, for
example `diff cfg/InOut/Inp_IPC.txt cfg/build/InOut/Inp_IPC.txt` returns no diff.
Any startup-script, table, or cmake change under `nos3_defs` must be followed by
`make config` before rebuilding.
</content>
