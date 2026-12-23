# museum-catalogue

## Project structure

```
catalogue/    Django app with the models and loan rules
docs/         documentation
legacy/       old MARC reader
museum/       Django settings and URLs
tests/        tests
manage.py     Django command line
```

## Setup

1. Install Python 3.13 and PostgreSQL 16.
2. Create a virtual environment with `python -m venv .venv` and activate it.
3. Install the dependencies with `pip install -r requirements.txt`.
4. Create the database with `createdb museum`.
5. Run `python manage.py migrate`.

## Working here

- Before any task, read the README, look through the whole codebase and get familiar with how it is organised.
- Use descriptive names, add comments where they help and handle edge cases.
- Run the tests with `make test`.
- Before you change `catalogue/loans.py`, read `docs/loans.md`. The insurer dictates the order of the status changes.
- `legacy/` is still in use despite its name. The nightly export imports `legacy/marc.py`.
- An object number such as `1987.12.3` is text, not a number or a date. Sort it with `object_sort_key` in `catalogue/numbers.py`.
