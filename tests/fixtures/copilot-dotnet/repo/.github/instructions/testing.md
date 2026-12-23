---
applyTo: "tests/**/*.cs"
---

- Mark a test that opens a serial port with `[Trait("Category", "Hardware")]`. Without it, the build server hangs until its one-hour limit.
- Take sample readings from `tests/Meter.Tests/Samples/`. They cover the three firmware versions still in use.
