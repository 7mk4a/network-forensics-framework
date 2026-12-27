# tests

Backend tests, run by CI on every pull request:

    cd backend && pip install -e ".[dev]" && ruff check . && pytest -q

Owner: All
