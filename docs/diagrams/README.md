# UML diagrams

PlantUML source files are in this directory. Render them with the [PlantUML VSCode extension](https://marketplace.visualstudio.com/items?itemName=jebbs.plantuml) or at [plantuml.com/plantuml](https://www.plantuml.com/plantuml).

| File | Contents |
|---|---|
| `use_case.puml` | Actors (Reader, Librarian) and 13 use cases |
| `domain_model.puml` | Entities, attributes, enums and relationships |
| `class_diagram.puml` | Interfaces, implementations, services and pattern structure |

## Actors

**Reader** — search, borrow, return, extend, reserve, cancel, pay fines, view history.

**Librarian** — everything a Reader can do, plus: add books, block/unblock users, process overdue fines, switch fine strategy, view statistics.

## Fine calculation algorithms

| Strategy | Formula |
|---|---|
| Standard | `days_overdue × 0.50` |
| Progressive | `days ≤ 7: days × 0.50`; `days > 7: 3.50 + (days − 7) × 1.00` |
| Grace period | `max(0, days − 3) × 0.75` |
| Flat | 5.00 one-time |
| Weekly | `ceil(days / 7) × 2.00` |
| Zero tolerance | `days × 1.00` |

## Reservation queue algorithm

Queue is sorted by `(priority ASC, created_at ASC)`. When a loan is returned or a reservation is cancelled, `_notify_next_in_queue` runs automatically and promotes the first PENDING entry to READY.
