using Microsoft.Extensions.Time.Testing;
using static AisIngest.Tests.Fixtures;

namespace AisIngest.Tests;

public class IngestPipelineTests
{
    private readonly RecordingSink _sink = new();
    private readonly FakeTimeProvider _time = new(new DateTimeOffset(2026, 5, 1, 12, 0, 0, TimeSpan.Zero));
    private readonly IngestPipeline _pipeline;

    public IngestPipelineTests() => _pipeline = new(new PortCallDetector(PortCatalog.Default), _sink, _time);

    [Fact]
    public async Task Last_message_time_comes_from_the_injected_clock()
    {
        Assert.Null(_pipeline.Stats.LastMessageAt);
        await _pipeline.ProcessAsync("garbage", default);
        Assert.Equal(_time.GetUtcNow(), _pipeline.Stats.LastMessageAt);

        _time.Advance(TimeSpan.FromMinutes(5));
        await _pipeline.ProcessAsync("garbage", default);
        Assert.Equal(new DateTimeOffset(2026, 5, 1, 12, 5, 0, TimeSpan.Zero), _pipeline.Stats.LastMessageAt);
    }

    [Fact]
    public async Task Records_finished_port_calls_and_counts_rejects()
    {
        await _pipeline.ProcessAsync(Json(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z", "a"), default);
        await _pipeline.ProcessAsync("garbage", default);
        await _pipeline.ProcessAsync(Json(SeaLat, SeaLon, 11, "2026-05-02T10:00:00Z", "b"), default);

        Assert.Single(_sink.Calls);
        Assert.Equal(3, _pipeline.Stats.Received);
        Assert.Equal(1, _pipeline.Stats.Rejected);
        Assert.Equal(1, _pipeline.Stats.PortCallsRecorded);
    }

    [Fact]
    public async Task Position_not_available_does_not_end_a_port_call()
    {
        await _pipeline.ProcessAsync(Json(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z", "a"), default);
        await _pipeline.ProcessAsync(Json(91, 181, 0.1, "2026-05-01T11:00:00Z", "b"), default);

        Assert.Empty(_sink.Calls);
        Assert.Equal(1, _pipeline.Stats.Rejected);
    }

    [Fact]
    public async Task Redelivered_messages_are_skipped()
    {
        var inPort = Json(RtmLat, RtmLon, 0.1, "2026-05-01T10:00:00Z", "a");
        await _pipeline.ProcessAsync(inPort, default);
        await _pipeline.ProcessAsync(Json(SeaLat, SeaLon, 11, "2026-05-02T10:00:00Z", "b"), default);
        await _pipeline.ProcessAsync(inPort, default);
        await _pipeline.ProcessAsync(Json(SeaLat, SeaLon, 11, "2026-05-02T12:00:00Z", "c"), default);

        Assert.Single(_sink.Calls);
        Assert.Equal(1, _pipeline.Stats.Duplicates);
    }

    [Fact]
    public async Task Only_recent_ids_are_remembered()
    {
        await _pipeline.ProcessAsync(Json(SeaLat, SeaLon, 11, "2026-05-01T00:00:00Z", "first"), default);
        for (var i = 0; i < IngestPipeline.SeenIdCapacity; i++)
        {
            await _pipeline.ProcessAsync(Json(SeaLat, SeaLon, 11, "2026-05-01T00:00:00Z", $"x{i}"), default);
        }

        await _pipeline.ProcessAsync(Json(SeaLat, SeaLon, 11, "2026-05-01T00:00:00Z", "first"), default);

        Assert.Equal(0, _pipeline.Stats.Duplicates);
    }
}
