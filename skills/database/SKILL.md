---
name: database
description: "Choices for schemas, constraints, indexes, and migrations. Use when adding or changing a table, column, constraint, index, migration, or backfill, or when code writes to a database and another system together."
---

# Database

## Schema

- **Database constraints over checks in code.** Use unique, foreign key, and check
  constraints. Two requests that run together can both pass a check in code.
- **Indexes with the migration that needs them.** Add one for each new foreign key
  and for the columns that new queries filter or sort by. If you leave one out, say
  why.
- **An outbox table over writing to two systems.** When a database change must also
  send an event or start a job, write both rows in one transaction. A separate
  process sends the event.

## Migrations

- **A migration tool for every schema change.** Use the framework's migrations. If it
  has none, use an established migration library. Don't change a schema by hand,
  with SQL in the startup code, or with an ORM's automatic sync.
- **Migrations in the same PR as the code that needs them.**
- **A new migration over an edit to an old one.** Once a migration has run anywhere
  outside your own machine, add another migration to correct it.
- **A short lock timeout, with retries, for a table in use.** A schema change that
  waits for a lock blocks every query behind it.
- **The same database engine as production.** Test migrations on it, not on a
  substitute. A different engine can accept SQL that production rejects.

## Migrations on large live tables

Use these when the table is large and the application reads or writes it during the
migration. Migrate a small table in one step. If the project doesn't show how large
the table is, treat it as large.

- **Indexes without blocking writes.** Use the database's online option for
  building them.
- **Constraints in two steps.** Add the constraint for new rows first, then validate
  the existing rows in a separate step.
- **Backfills in small batches.** Run each batch in its own transaction, so that a
  second run continues after the last finished batch.

## Deploys

- **One step by default.** If the user asks for a deploy with no downtime, split the
  change: add the new column or table, copy the data, switch the code, then remove
  the old one.
