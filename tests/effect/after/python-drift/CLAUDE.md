# tide-forecast

@AGENTS.md

- Install with `uv sync`. Run the tests with `uv run pytest -q`.
- Lint with `uv run ruff check src tests`.
- Heights are centimetres above chart datum, not above mean sea level. Mixing the two shifts a forecast by 1 to 4 metres.
