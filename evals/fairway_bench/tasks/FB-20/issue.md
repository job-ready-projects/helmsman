# CSV export breaks on vessel names containing commas

A vessel called `Star, "Big" One` comes out of `GET /exports/vessels.csv` as
seven columns instead of six, and every column after the name shifts left in
Excel. Names with quotes are also mangled.

Fields need proper CSV quoting so the file parses back into exactly the stored
values.
