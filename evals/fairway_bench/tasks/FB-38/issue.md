# Refactor: use TimeProvider in ais-ingest

`IngestPipeline` stamps `Stats.LastMessageAt` with `DateTimeOffset.UtcNow`, so
the health check that will read it ("no message for 10 minutes") can't be tested
without waiting in real time.

Please inject .NET 8's `TimeProvider` into `IngestPipeline` (constructor:
`IngestPipeline(PortCallDetector, IPortCallSink, TimeProvider)`), register
`TimeProvider.System` in `Program.cs`, and have tests use `FakeTimeProvider`
from `Microsoft.Extensions.TimeProvider.Testing`. No production code should read
the clock directly. No behaviour change.
