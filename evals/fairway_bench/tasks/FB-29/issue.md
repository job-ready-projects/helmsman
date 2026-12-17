# Refactor: make scoring weights a policy object instead of module constants

The scoring weights, time windows and band thresholds are a dozen module-level
constants in `rules/scoring.py` (and the age bands and band thresholds are
hard-coded `if` chains). The risk committee wants to trial a stricter weighting
side by side with the current one, which today means editing constants.

Please introduce a frozen dataclass **`ScoringPolicy`** in
`risk_api.rules.scoring` holding every weight, window and threshold, with
`DEFAULT_POLICY = ScoringPolicy()` equal to today's values (field names:
`flag_points`, `age_bands`, `detention_window`, `points_per_detention`,
`detention_cap`, `port_call_window`, `points_per_high_risk_call`,
`port_call_cap`, `flag_change_window`, `flag_hopping_changes`,
`flag_hopping_points`, `sanctions_points`, `max_score`, `band_thresholds`).

- `score_vessel(vessel, as_of, policy=DEFAULT_POLICY)`.
- `band_thresholds` is a tuple of `(minimum score, RiskBand)` from highest down.
- An active sanctions listing must still force `critical` under any policy,
  even one that gives sanctions 0 points.
- Default behaviour, existing function signatures and the API are unchanged.
