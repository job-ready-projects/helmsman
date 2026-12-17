# ais-ingest records port calls for ships that are well outside the port

We're seeing port calls at Rotterdam for vessels anchored about 8 km offshore,
waiting for a berth. Port geofences are supposed to be 5 km around the port
centre.

Checking by hand, `Geo.DistanceKm` gives about 48 for Rotterdam to Antwerp,
which is roughly 77 km. Distances look like they're in the wrong unit.
