# Batch scoring has no size limit

`POST /risk-scores/batch` accepts any number of IMOs and scores them one by one
inside a single request. A client sent 200,000 IMOs, the request ran for minutes
and the API stopped answering anyone else (denial of service by a single call).

Limit a batch to **100 IMOs**; more is a 422. Exactly 100 is fine. Repeated IMOs
count towards the limit as sent.
