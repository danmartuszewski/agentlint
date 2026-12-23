---
applyTo: "src/Meter.Import/**/*.cs"
---

- Read CSV files as Windows-1252, not UTF-8. The export tool of the oldest meters can't be changed.
- Keep the row number in each error message. The support team looks up readings by row, not by meter id.
