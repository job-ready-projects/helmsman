# PATCH /vessels/{imo} returns 500 when a field is null

Our data-cleaning script sends `{"name": null}` when it has no better name for a
vessel. Instead of a validation error the API returns **500 Internal Server
Error** (the database rejects the null).

**Steps**

1. `POST /vessels` with a valid vessel.
2. `PATCH /vessels/9074729` with body `{"name": null}`.

**Expected:** `422`, and the vessel is unchanged.
**Actual:** `500`.

Leaving a field out of the PATCH body should still mean "don't change it".
