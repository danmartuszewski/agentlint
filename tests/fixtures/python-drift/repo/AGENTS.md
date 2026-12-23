# tide-forecast

## Commands

- Install with `uv sync`. Run the tests with `uv run pytest -q`.
- Lint with `uv run ruff check src tests`.

## Forecasts

- Heights are centimetres above chart datum, not above mean sea level. Mixing the two shifts a forecast by 1 to 4 metres.
- Use `print` only in `scripts/`. Everywhere else use `logging`, because the service's standard output is the forecast stream.
- Handle all dates and times with `pendulum`, not the standard library.
- Commit the regenerated `src/tide/tables/constants.json` in the same pull request as the change that caused it.

## Pull requests

- Give the harbour code in the title, for example `[KVH] Correct spring tide offset`.
- Leave `src/tide/tables/constants.json` out of pull requests, even when it changes.
