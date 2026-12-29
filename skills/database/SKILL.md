---
name: database
description: "Choices for schemas, constraints, indexes, and migrations. Use when adding or changing a table, column, constraint, index, migration, or backfill, or when code writes to a database and another system together."
---

# Database

## Schema

- **Database constraints over checks in code.** Use unique, foreign key, and check
  constraints. Two concurrent requests can both pass a check in code.
- **Indexes with the migration that needs them.** Add one for each new foreign key
  and for columns that new queries filter or sort by, unless an existing index, such
  as a composite one, already covers them. If you leave one out, say why.
- **An outbox table over writing to two systems.** When a database change must also
  send an event or start a job, write both rows in one transaction. A separate
  process sends the event.

## Migrations

- **A migration tool for every schema change.** Use the framework's migrations, or an
  established library if it has none. Don't change a schema by hand, with SQL in
  startup code, or with an ORM's automatic sync.
- **Migrations in the same PR as the code that needs them.**
- **A new migration over an edit to an old one.** Once a migration has run outside
  your own machine, correct it with another.
- **A short lock timeout, with retries, for a table in use.** A schema change that
  waits for a lock can block later queries on the table.
- **The same database engine as production.** Test migrations on it. A substitute can
  accept SQL that production rejects.

## Migrations on large live tables

Use these for a large table that the application uses during the migration. Migrate a
small table in one step. Treat an unknown size as large.

- **Indexes without blocking writes.** Build them with the database's online option.
- **Constraints in two steps.** Add the constraint for new rows first, then validate
  existing rows.
- **Backfills in small batches.** Run each batch in its own transaction. Save
  progress in that transaction, or select only rows that still need the change, so a
  second run can continue.

## Deploys

- **One step by default.** If the user asks for no downtime, split the change: add
  the new column or table, send all new writes to both, copy the data, switch reads,
  then remove the old one once no running code uses it.
