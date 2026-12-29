---
name: background-jobs
description: "Choices for jobs, queues, workers, scheduled tasks, and retries. Use when adding or changing work that runs outside a request."
---

# Background jobs

## Before adding a job

- **In the request first.** Do fast work there when the user waits for it. Use a job
  for slow work or retries after the request ends.
- **The existing database over a message broker.** Store the queue in a database
  table until you can name a need it can't meet.

## Jobs

- **Safe to run twice.** A queue can deliver a job twice, even simultaneously. Make a
  database write the job's last step, and save the job's ID under a unique constraint
  in the same transaction. Queue any later call to another service as a second job in
  that transaction. Then a duplicate ID means finished, not failed. Every attempt at
  a call sends the same idempotency key. If the service accepts none, lock the job to
  one worker, and check what happened before calling.
- **IDs over objects.** Put record IDs in the job, not whole records, sessions, or
  requests, and load current data when it runs. To reproduce a past event, such as a
  sale on a receipt, save its values when it happens, and load those.
- **Queue the job with the data it needs.** Write both in one transaction. For a
  separate queue system, write an outbox row in that transaction, and queue the job
  from it under the row's ID.
- **One small piece of work per job.** Split a large batch, so a retry repeats only
  the failed part.
- **Old jobs after a deploy.** If the job format changes, let old jobs finish first,
  or read both formats until they are gone, then delete the old path.

## Failures

- **A limit on retries.** Wait longer after each attempt. Don't retry an error that
  will happen again, such as invalid input.
- **A list of failed jobs.** After the last attempt, store the job and its error
  where someone can read and rerun it. Don't catch the error and continue.
- **A time limit on every job.** Stop a job at its limit, and count it as failed.

## Queues

- **Separate queues for urgent and slow work,** such as password resets and imports.
- **One run at a time for scheduled tasks.** Use a lock across servers.
