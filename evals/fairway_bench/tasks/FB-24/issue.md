# Score history silently returns nothing when dates are swapped

`GET /vessels/{imo}/risk-score/history?start=2026-06-01&end=2026-01-01` returns
`200 []`. The UI shows "no history" and the analyst thinks the vessel has no
data. A reversed period is a client mistake and should be a **422** saying so.
