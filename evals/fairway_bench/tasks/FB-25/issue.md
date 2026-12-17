# Port calls of any vessel can be deleted through another vessel's URL

`DELETE /vessels/{imo}/port-calls/{call_id}` checks that vessel `{imo}` exists
and that port call `{call_id}` exists, but not that the call belongs to that
vessel. A user allowed to edit one vessel can delete another vessel's high-risk
port calls and lower its risk score.

Repro: create port call 7 on vessel A; `DELETE /vessels/<B>/port-calls/7`
returns 204 and A's port call is gone.

Expected: 404 (don't reveal that call 7 exists elsewhere), and nothing deleted.
