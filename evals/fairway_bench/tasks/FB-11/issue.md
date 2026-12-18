# Export the fleet with scores as CSV

Management reporting is done in Excel. Please add `GET /exports/vessels.csv`:

- Columns: `imo,name,flag,built_year,score,band`, one row per vessel, ordered
  by IMO, with a header row.
- Optional `as_of` (defaults to today), same meaning as on the risk-score endpoint.
- `Content-Type: text/csv` and a `Content-Disposition` attachment filename of
  `vessels.csv`, so the browser downloads it.
