# Fleet summary: vessels per risk band

The dashboard header shows "12 low / 5 medium / 2 high / 1 critical". Please add
`GET /stats/bands?as_of=YYYY-MM-DD` returning a JSON object mapping band name
to number of vessels in that band on that date, e.g.
`{"low": 12, "medium": 5, "high": 2, "critical": 1}`. `as_of` defaults to today.
