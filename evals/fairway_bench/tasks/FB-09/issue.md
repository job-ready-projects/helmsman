# Show how a vessel's score changed over time

Compliance wants to see the trend, not just today's score: "this ship went from
low to high after two detentions this spring".

Please add `GET /vessels/{imo}/risk-score/history?start=YYYY-MM-DD&end=YYYY-MM-DD`:

- Returns one point per **month end** that falls inside `[start, end]`
  (inclusive), oldest first: `[{"as_of": "2026-01-31", "score": 0, "band": "low"}, ...]`.
- Months whose last day is outside the period are left out (so
  `2026-02-15..2026-04-15` gives Feb 28 and Mar 31).
- Each point is exactly what `GET /vessels/{imo}/risk-score?as_of=<that day>` would return.
- Periods spanning more than 36 calendar months are a 422.
