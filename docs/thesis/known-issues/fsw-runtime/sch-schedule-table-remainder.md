# SCH schedule table verify error: remainder >= frequency

**Status:** Resolved

**Symptom:** `SCH 30: Schedule tbl verify error - idx[54] ena[1] typ[1] fre[4]
rem[4] msg[23]` then `SCH 9: Error (RC=0xFFFFFFFD) Loading SDT`. SCH schedules
nothing; cascade: all app telemetry (HK/HS/LC/etc.) absent from Kibana.

**Root cause:** `nos3/cfg/nos3_defs/tables/sch_def_schtbl.c:111` had Remainder=4
equal to Frequency=4. SCH validation requires `Remainder < Frequency` strictly.

**Fix:** Change Remainder from 4 to 3 at line 111 (`4, 4, 23` -> `4, 3, 23`).
Slot 10 sub-entries already use Remainders 0, 1, 2, so 3 is the correct next
offset.

**Verification:** SDT loads without verify error; SCH schedules messages and
downstream HK telemetry flows.
</content>
