# Search vessels by name

Analysts often know a vessel's name but not its IMO number. Please add a
`name` query parameter to `GET /vessels`:

- Case-insensitive substring match: `name=star` finds "Moroni Star" and
  "Northern Star".
- Combines with the existing `flag` filter and pagination.
- At least 2 characters; shorter is a 422.
- Results keep the existing ordering (by IMO).
