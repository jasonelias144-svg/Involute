# PR87 and ret-rescheduling composition evidence

**Current result: passed.** The serialized `run-002` completed the existing
tower round-trip test over all five syndrome fixtures and three outcome
policies: fifteen traces, including retain round 19. It verified width
1,828, 322,578 Toffoli-class gates, preserved syndromes, zero residual phase
and clear ancillary registers for every trace.

Read `summary_002.md` and the validated evidence under `run-002/` for the
successful scope. The original unsuccessful concurrent attempt is preserved
under `run-001/`, with its historical report in `summary.md`. No production
or test changes were made between attempts.
