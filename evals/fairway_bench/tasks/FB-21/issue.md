# Band counts leave out bands with no vessels

When no vessel is critical, `GET /stats/bands` returns
`{"low": 12, "medium": 5, "high": 2}` with no `critical` key, and the dashboard
shows "undefined critical". With an empty database it returns `{}`.

All four bands should always be present, with 0 where there are no vessels, in
the order low, medium, high, critical.
