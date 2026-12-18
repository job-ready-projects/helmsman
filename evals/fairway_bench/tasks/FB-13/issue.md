# Score "flag hopping"

Vessels that change flag repeatedly in a short time are a known
sanctions-evasion pattern, and we don't capture it at all.

1. Let us record re-flaggings:
   - `POST /vessels/{imo}/flag-changes` with
     `{"changed_on": "2026-02-01", "from_flag": "PA", "to_flag": "KM"}` (flag
     codes validated and upper-cased like elsewhere). This only records history;
     it doesn't change the vessel's current flag.
   - `GET /vessels/{imo}/flag-changes`, oldest first.
2. Add a scoring factor named `flag_changes`: **2 or more flag changes in the 24
   months before `as_of` add 10 points**, otherwise 0. It sits between
   `port_calls` and `sanctions` in the factor list. Update the README table.
