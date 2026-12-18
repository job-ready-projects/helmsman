# Historical scores include flag changes that hadn't happened yet

Scoring a vessel as of 2026-06-30 gives it 10 "flag hopping" points because of
two re-flaggings recorded in August and September 2026. A score as of a date
must only use what was known on that date; the other factors already work this
way (detentions and port calls after `as_of` are ignored).

Expected: only flag changes in the 24 months up to and including `as_of` count.
