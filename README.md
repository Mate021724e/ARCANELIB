# ArcaneLib

Library management system with in-memory storage, Strategy and Observer design patterns, and full test coverage.

[![CI](https://github.com/YOUR_USERNAME/arcanelib/actions/workflows/ci-pipeline.yml/badge.svg)](https://github.com/YOUR_USERNAME/arcanelib/actions/workflows/ci-pipeline.yml)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=arcanelib&metric=coverage)](https://sonarcloud.io/project/overview?id=arcanelib)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=arcanelib&metric=alert_status)](https://sonarcloud.io/project/overview?id=arcanelib)

> Replace `YOUR_USERNAME` and `YOUR_ORG_KEY` with your actual GitHub username and SonarCloud organization key.

## Quick start

```bash
pip install -r requirements.txt
mkdir -p reports
pytest
open reports/htmlcov/index.html
```

## Docker

```bash
docker build -t arcanelib .
docker run --rm -v $(pwd)/reports:/app/reports arcanelib
```

## Project structure

```
arcanelib/
├── src/
│   ├── models/         Book, User, Loan, Reservation
│   ├── services/       BookService, UserService, LoanService, ReservationService
│   │   ├── fine_strategies.py   Strategy pattern — 6 fine algorithms
│   │   └── observer.py          Observer pattern — event bus
│   ├── storage/        Repository interfaces + in-memory implementations
│   └── utils/          ID generation, domain exceptions
├── tests/
│   ├── unit/           266 unit tests, 100% coverage
│   └── integration/    cross-service workflow tests
├── docs/diagrams/      UML (PlantUML: use_case.puml, domain_model.puml, class_diagram.puml)
├── .cursor/rules/      architecture and testing guides
├── .github/workflows/  CI pipeline
├── .cursorrules        project rules
├── Dockerfile
├── pytest.ini
└── sonar-project.properties
```

## Design patterns

**Strategy** — fine calculation algorithms, switchable at runtime:

```python
loan_service.set_fine_strategy(ProgressiveFineStrategy())
```

**Observer** — event bus for domain events:

```python
bus.subscribe(LibraryEvent.RESERVATION_READY, my_observer)
bus.subscribe(LibraryEvent.BOOK_AVAILABLE, notifier)
```

## Business rules

| Rule | Value |
|---|---|
| Max active loans per user | 5 |
| Max active reservations per user | 3 |
| Max unpaid fines before blocking | 50.00 |
| Default loan period | 14 days |
| Max loan extensions | 2 |
| Reservation hold when ready | 3 days |

## Fine strategies

| Strategy | Rate |
|---|---|
| StandardFineStrategy | 0.50/day |
| ProgressiveFineStrategy | 0.50/day, doubles after 7 days |
| FlatFineStrategy | 5.00 one-time |
| WeeklyFineStrategy | 2.00/week |
| GracePeriodFineStrategy | 3 free days, then 0.75/day |
| ZeroToleranceFineStrategy | 1.00/day |

## Test coverage

| Metric | Value |
|---|---|
| Tests | 266 |
| Coverage | 100% |
| Quality Gate | Passing |

## CI/CD

The pipeline runs on every push and pull request:

1. Install dependencies
2. Run tests, generate `reports/junit.xml` and `reports/coverage.xml`
3. Upload HTML and XML reports as downloadable artifacts (retained 30 days)
4. Send results to SonarCloud

To enable SonarCloud, add a `SONAR_TOKEN` secret in repository settings and set the correct `sonar.organization` in `sonar-project.properties`.

## Branch protection

Configure in GitHub → Settings → Branches → Branch protection rules for `main`:

- Require status checks to pass: `Test & Coverage`, `SonarCloud Analysis`
- Require branches to be up to date before merging
- Do not allow bypassing the above settings

This ensures no pull request can be merged if tests fail or coverage drops below 70%.

## SonarCloud setup

1. Create an account at [sonarcloud.io](https://sonarcloud.io)
2. Import your GitHub repository
3. Copy your organization key and update `sonar-project.properties`:
   ```
   sonar.organization=YOUR_ORG_KEY
   ```
4. Add the `SONAR_TOKEN` secret to your GitHub repository secrets
