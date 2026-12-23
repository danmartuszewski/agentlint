namespace Meter.Domain;

public sealed record Reading(string MeterId, DateTimeOffset At, decimal CubicMetres)
{
    public static Result<Reading> Create(string meterId, DateTimeOffset at, decimal value) =>
        value < 0
            ? Result<Reading>.Fail($"negative reading for {meterId}")
            : Result<Reading>.Ok(new Reading(meterId, at, value));
}
