# Vessel name search treats % and _ as wildcards

Searching `GET /vessels?name=a_w` returns "SeaXWolf" as well as "Sea_Wolf", and
`name=%%` returns every vessel in the database. The search term is passed into a
SQL `LIKE` pattern unescaped.

The name filter should be a plain case-insensitive substring match: `%` and `_`
in the search term should only match those literal characters.
