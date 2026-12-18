# Anyone who can reach risk-api can change risk data

risk-api has no authentication. Anyone on the network can add or delete
detentions, port calls, sanctions hits and vessels, and so change any vessel's
risk score. Reads are fine to leave open for now (internal dashboards).

Please protect every write:

- Requests other than `GET`, `HEAD` and `OPTIONS` must carry an `X-API-Key`
  header equal to the key configured in the `FAIRWAY_API_KEY` environment
  variable. `create_app(engine, api_key=...)` should also accept the key
  directly (tests, embedding).
- Missing or wrong key: **401** with `WWW-Authenticate: ApiKey`, and nothing changes.
- No key configured: writes are refused with **503** (fail closed); reads still work.
- Compare keys in constant time.
- Document the header in the OpenAPI spec and the README.
