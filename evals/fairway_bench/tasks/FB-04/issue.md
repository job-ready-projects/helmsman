# Total count for paginated vessel lists

The fleet table in the analyst UI pages through `GET /vessels` with `limit` and
`offset` but can't tell how many pages there are.

Please return the total number of vessels in an **`X-Total-Count`** response
header on `GET /vessels`, so the UI can render "page 2 of 7". It should be `0`
for an empty fleet. The response body stays a plain JSON list.
