# Geofence radius should be configurable per port

All ports use the same 5 km radius. That's too small for Singapore, where
vessels routinely wait and bunker at anchorages 10+ km from the port centre, and
we miss those port calls entirely.

Please give each `Port` its own `RadiusKm` (optional, defaulting to a public
`PortCatalog.DefaultRadiusKm` of 5) and use it when matching positions. Set
Singapore (SGSIN) to 15 km in the default catalogue. When geofences overlap,
the nearest port still wins.
