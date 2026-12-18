---
name: background-jobs
description: "Choices for jobs, queues, workers, scheduled tasks, and retries. Use when adding or changing work that runs outside a request."
---

# Background jobs

## Before adding a job

- **In the request first.** Do the work in the request when it is fast and the user
  waits for the result. Use a job for slow work, or for work that must be retried
  after the request ends.
- **The existing database over a message broker.** Store the queue in a database
  table until you can name a need that it can't meet, such as more jobs per second
  than the database can process.

## Jobs

- **Safe to run twice.** A queue can deliver the same job more than once. Check
  whether the work is already done, or use a unique key, before doing it again.
- **IDs over objects.** Put record IDs in the job and load the current data when it
  runs. Don't store whole records, sessions, or requests in the job.
- **Queue the job with the data it needs.** Write the job and its data in one
  transaction, so the job can't run before the data exists. If the queue is a
  separate system, write a row to an outbox table in that transaction, and queue the
  job from that row.
- **One small piece of work per job.** Split a large batch into many jobs, so that a
  retry repeats only the part that failed.

## Failures

- **A limit on retries.** Wait longer after each attempt. Don't retry an error that
  will happen again, such as invalid input.
- **A list of failed jobs.** After the last attempt, store the job and its error
  where someone can read it and run the job again. Don't catch the error and continue.
- **A time limit on every job.** Stop a job that runs longer than its limit, and count
  it as failed.

## Queues

- **Separate queues for urgent and slow work.** Don't let a large import delay a
  password reset email.
- **One run at a time for scheduled tasks.** Use a lock, so that two servers don't
  start the same task.
