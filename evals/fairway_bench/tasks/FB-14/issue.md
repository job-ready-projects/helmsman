# Batch scoring returns the same vessel several times

Our fleet lists come from several sources merged together and often contain the
same IMO twice. `POST /risk-scores/batch` then returns that vessel twice in
`scores` (and an unknown IMO twice in `not_found`), so our "vessels screened"
count is inflated.

Each IMO should appear at most once in the response, in the position of its
first occurrence in the request.
