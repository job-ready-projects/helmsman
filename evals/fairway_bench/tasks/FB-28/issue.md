# Refactor: stop copying the snapshot-and-score code into every router

Six routers (`scores`, `batch`, `history`, `watchlist`, `exports`, `stats`) each
import `snapshot_of` from the `scores` router and repeat the "build a snapshot,
call `score_vessel`, convert factors to the response model" steps. Adding the
flag-changes factor meant touching several of them, and one was nearly missed.

Please introduce a service module **`risk_api/services/scoring.py`** with:

- `snapshot_of(vessel) -> VesselSnapshot` (moved from `api/scores.py`)
- `score_for(vessel, as_of) -> RiskScore`
- `to_response(imo, result, *, include_zero=True) -> RiskScoreOut`

and make all routers use it. These functions must work on plain `Vessel`
objects without a database session. No API behaviour changes: the existing
tests and `openapi.json` must stay as they are.
