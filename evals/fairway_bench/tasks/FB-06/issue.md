# Option to hide factors that scored zero

Risk-score responses always list all factors, most of them with 0 points. The
vessel summary card only wants the factors that actually contributed.

Please add a boolean query parameter `include_zero` to
`GET /vessels/{imo}/risk-score`. Default `true` (today's behaviour). With
`include_zero=false`, leave out factors whose `points` is 0. The `score` and
`band` are unchanged either way.
