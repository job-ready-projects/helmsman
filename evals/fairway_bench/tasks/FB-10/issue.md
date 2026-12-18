# Watchlist of vessels we're keeping an eye on

Analysts keep a spreadsheet of "vessels to watch" and re-score them by hand
each morning. Please add a watchlist:

- `POST /watchlist` with `{"imo": 9321483, "note": "KM flag"}` adds a vessel
  (note optional, max 500 chars). `201`; `404` if the vessel doesn't exist.
- `GET /watchlist?as_of=YYYY-MM-DD` lists watched vessels with `imo`, `name`,
  `note`, `score` and `band`, highest score first (ties by IMO). `as_of`
  defaults to today.
- `DELETE /watchlist/{imo}` removes it (`204`; `404` if it wasn't watched).
