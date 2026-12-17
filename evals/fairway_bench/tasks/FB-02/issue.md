# Batch risk scoring endpoint

The screening team scores a whole fleet list at once and today makes one
`GET /vessels/{imo}/risk-score` call per vessel.

Please add **`POST /risk-scores/batch`**:

- Body: `{"imos": [9321483, 9074729], "as_of": "2026-06-30"}`. `as_of` is
  optional and defaults to today (UTC), like the single-vessel endpoint.
- Response: `{"scores": [...], "not_found": [...]}`. Each entry in `scores` has
  the same shape as the single-vessel risk score, in the same order as the
  request. IMOs that are not in the database go in `not_found` instead of
  failing the whole call.
- An empty `imos` list is a validation error (422).
