# Testing strategy

## Stack
- pytest — test runner
- pytest-cov — coverage

## Running

```bash
pip install -r requirements.txt
mkdir -p reports
pytest
```

## Layout

```
tests/
├── conftest.py          shared fixtures
├── unit/                one file per source module
└── integration/         cross-service scenarios
```

## Reports

After each run:
- `reports/junit.xml`    — for SonarQube
- `reports/coverage.xml` — for SonarQube
- `reports/htmlcov/`     — visual line-by-line report

## Guidelines for new tests

1. Write the test file first.
2. Each method needs at least three cases: happy path, edge case, error path.
3. Use fixtures from `conftest.py`; do not instantiate repositories directly in tests.
4. Prefer real InMemory repositories over mocks.
5. Do not use unittest.mock unless testing the observer bus in isolation.
