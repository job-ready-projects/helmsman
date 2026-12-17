# Score history returns 500 for any period that includes December

`GET /vessels/9074729/risk-score/history?start=2025-11-01&end=2026-01-31`
returns **500 Internal Server Error**. Any period that contains a December fails;
January to November works.

Expected: points for 2025-11-30, 2025-12-31 and 2026-01-31.
