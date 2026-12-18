# X-Total-Count is wrong when filtering

`GET /vessels?flag=PA` returns 3 vessels but `X-Total-Count` says 240: the header
counts the whole fleet, not the vessels that match the filters. The UI shows 48
pages of Panama-flagged ships when there is one.

The header should be the number of vessels matching all the filters (`flag`,
`name`) before `limit`/`offset` are applied.
