# Skip redelivered AIS messages

The queue delivers messages at least once. When an old "moored in Rotterdam"
message is redelivered after the vessel has left, ais-ingest treats it as a new
arrival and we end up with a phantom second port call.

Please make `IngestPipeline` skip messages whose `messageId` it has already
processed:

- Count skipped messages in a new `IngestStats.Duplicates`.
- Memory must stay bounded: remember only the most recent
  `IngestPipeline.SeenIdCapacity` ids (public constant, 10,000). An id older
  than that is treated as new.
