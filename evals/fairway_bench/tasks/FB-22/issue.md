# Port lookup accepts anything and echoes it back

`GET /reference/ports/irbnd` returns `{"locode": "irbnd", "high_risk": true}`
(lower case, unlike everywhere else in the API), and `GET /reference/ports/12345`
or `/reference/ports/IRB` return `200` with `high_risk: false`, which reads as
"checked, safe".

Port codes should be validated like they are on port-call input (UN/LOCODE:
2-letter country + 3 alphanumerics, case-insensitive): malformed codes are a
422, and the returned `locode` is upper-case.
