# Adding a vessel to the watchlist twice gives a 500

Two analysts added the same vessel at the same time; the second got **500
Internal Server Error** (database integrity error).

Adding a vessel that is already watched should return **409 Conflict** and
leave the existing entry (and its note) unchanged.
