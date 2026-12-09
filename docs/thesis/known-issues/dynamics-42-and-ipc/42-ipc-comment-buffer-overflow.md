# 42 crash on long Inp_IPC.txt comment (junk buffer overflow)

**Status:** Resolved

**Symptom:** 42 exits at startup with `Bogus input <garbled> in DecodeString
(42init.c:249)` after a verbose comment was added to a line in `Inp_IPC.txt`.

**Root cause:** 42's `InitInterProcessComm`
(`.../42/Source/42ipc.c:43`) reads each line's trailing comment into
`char junk[120]` using an unbounded `%[^\n]` `fscanf`. A comment longer than
~119 characters overflows the buffer and corrupts the next `fscanf` token.

**Fix:** Keep inline comments in `nos3/cfg/InOut/Inp_IPC.txt` short (under ~100
characters). The offending comment was shortened to ~85 characters.

**Verification:** 42 started cleanly after the comment was shortened. This is a
standing constraint for all edits to `Inp_IPC.txt`.
</content>
