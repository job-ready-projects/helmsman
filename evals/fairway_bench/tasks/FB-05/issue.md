# Expose the high-risk port list

The UI needs to flag high-risk ports on a vessel's port-call timeline without
duplicating our reference data. Please add:

- `GET /reference/ports/high-risk`: the high-risk UN/LOCODEs as a sorted JSON
  list of strings.
- `GET /reference/ports/{locode}`: `{"locode": "IRBND", "high_risk": true}`.

Same reference data the scoring rules use.
