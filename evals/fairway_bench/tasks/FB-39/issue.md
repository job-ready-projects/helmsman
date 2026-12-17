# Untrusted AIS payloads: no size limit, MMSI not validated

AIS data reaches the queue from third-party feeds, so every payload is
untrusted. Two problems:

1. There's no size limit. A multi-megabyte "message" is fully deserialised
   before we look at it (memory and CPU cost per message; an easy way to stall
   the worker).
2. `mmsi` is accepted as any non-empty string. We've seen `"24412345"` (8
   digits), full-width digits and embedded spaces; these later end up in logs
   and downstream records.

Please make `MessageParser.TryParse`:

- reject payloads larger than **4096 bytes (UTF-8)** before deserialising,
  exposed as `MessageParser.MaxMessageBytes`;
- accept only an MMSI of **exactly nine ASCII digits** (`0`-`9`).

Rejected payloads count as rejected like any other invalid message.
