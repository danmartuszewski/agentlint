# museum-catalogue

Django application that keeps track of the objects in a regional museum and their loans.

## Setup

1. Install Python 3.13 and PostgreSQL 16.
2. Create a virtual environment with `python -m venv .venv` and activate it.
3. Install the dependencies with `pip install -r requirements.txt`.
4. Create the database with `createdb museum`.
5. Run `python manage.py migrate`.

## Tests

Run `make test`.
