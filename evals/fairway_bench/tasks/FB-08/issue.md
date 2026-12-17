# Only accept sanctions hits from lists we actually screen against

`list_name` on `POST /vessels/{imo}/sanctions-hits` is free text, so the data
has "OFAC", "ofac-sdn", "SDN list" and "test" in it, and reporting by list is
impossible.

We screen against four lists. Please restrict `list_name` to exactly these
values: `OFAC SDN`, `EU`, `UK OFSI`, `UN`. Anything else is a 422 whose message
lists the accepted values. The stored value is returned as is.
