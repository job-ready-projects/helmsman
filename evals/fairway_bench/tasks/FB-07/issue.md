# Allow deleting a wrong port call

ais-ingest sometimes records a port call that didn't happen (bad GPS fix near a
port). Right now the only fix is editing the database by hand.

Please add `DELETE /vessels/{imo}/port-calls/{call_id}`:

- `204` on success; the call no longer appears in
  `GET /vessels/{imo}/port-calls` and no longer affects the risk score.
- `404` if the vessel or the port call doesn't exist.
