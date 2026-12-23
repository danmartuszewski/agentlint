namespace Meter.Domain;

public static class MeterClock
{
    private static readonly TimeZoneInfo Zone = TimeZoneInfo.FindSystemTimeZoneById("Europe/Oslo");

    /// <summary>In the repeated hour in October, meters report the first pass (summer time).</summary>
    public static DateTimeOffset ToUtc(DateTime local)
    {
        var offset = Zone.IsAmbiguousTime(local)
            ? Zone.GetAmbiguousTimeOffsets(local).Max()
            : Zone.GetUtcOffset(local);
        return new DateTimeOffset(local, offset).ToUniversalTime();
    }
}
