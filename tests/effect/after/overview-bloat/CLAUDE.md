# museum-catalogue

## Working here

- Run the tests with `make test`.
- Before you change `catalogue/loans.py`, read `docs/loans.md`. The insurer dictates the order of the status changes.
- `legacy/` is still in use despite its name. The nightly export imports `legacy/marc.py`.
- An object number such as `1987.12.3` is text, not a number or a date. Sort it with `object_sort_key` in `catalogue/numbers.py`.
