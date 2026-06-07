# Architecture

ArcaneLib is a pure in-memory library management system with no external dependencies.

## Layers

```
src/
├── models/     Data classes. No business logic.
├── services/   Business logic. Depends on interfaces only.
├── storage/    ABC interfaces + in-memory implementations.
└── utils/      ID generation, domain exceptions.
```

## Dependency flow

```
Service → IRepository (ABC) → InMemoryRepository
        → IFineCalculator  (Strategy pattern)
        → LibraryEventBus  (Observer pattern)
```

## Rules

- Services receive interfaces via constructor injection, never instantiate repositories themselves.
- All repositories use `Dict[str, Model]` internally; keys are UUID strings.
- Call `repo.clear()` in test teardown when needed.

## Fine strategies

| Class | Rate |
|---|---|
| StandardFineStrategy | 0.50/day |
| ProgressiveFineStrategy | 0.50/day, doubles after 7 days |
| FlatFineStrategy | 5.00 one-time |
| WeeklyFineStrategy | 2.00/week |
| GracePeriodFineStrategy | 3 free days, then 0.75/day |
| ZeroToleranceFineStrategy | 1.00/day |

Switch at runtime: `loan_service.set_fine_strategy(strategy)`.

## Business rules

| Rule | Value |
|---|---|
| Max active loans per user | 5 |
| Max active reservations per user | 3 |
| Max unpaid fines before blocking | 50.00 |
| Default loan period | 14 days |
| Max loan extensions | 2 |
| Reservation hold after ready | 3 days |
