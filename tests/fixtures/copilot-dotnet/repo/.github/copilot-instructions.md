# Meter readings

- Write clean, readable and maintainable code.
- Follow SOLID principles and use meaningful variable names.
- Code in `src/Meter.Domain/` never throws for an invalid reading. Return a `Result<T>` from `src/Meter.Domain/Result.cs`. The importer treats an exception as a crash and stops the whole batch.
- Run the tests with `dotnet test --filter "Category!=Hardware"`. The others need a meter on a serial port and hang without one.
- Meters send local time without an offset. Convert it with `MeterClock.ToUtc`, which handles the repeated hour in October.
