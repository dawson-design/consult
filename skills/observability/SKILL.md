---
name: observability
description: "Choices for logs, request IDs, health checks, metrics, traces, and alerts. Use when adding or changing any of these, or when building or deploying a service."
---

# Observability

## How much to add

Choose the level by who depends on the project, not its code size:

| Project | Needs |
|---|---|
| Script, library, or prototype | Clear error messages |
| Deployed service | Structured logs, a request ID, and health checks |
| Service that real users rely on, or several services | Also metrics, traces, and alerts |

If the project lacks something in its row, suggest it. Add it only when the user
asks.

## Logs

- **Structured events over text messages.** Give each event a fixed name, such as
  `payment.failed`, and put details in typed fields. Don't put values in the name or
  a sentence.
- **One event per request or job.** Record the result, duration, and request or job
  ID. Add other events only for a decision or state change.
- **One log entry per error.** Log it where the code handles it, not in every
  function that passes it on.
- **`error` only for a failure that someone must fix.** Log invalid input and
  ordinary `404` responses at a lower level.
- **A list of allowed fields.** Log only those. Don't log whole requests or objects
  and then remove private data.

## Request IDs

- **One ID from start to finish.** Create it when the request arrives. Send it with
  every call to another service and every job, and add it to each log event. In a
  job, log its ID too. A scheduled job has no request ID.

## Health checks

- **Separate checks for "running" and "ready".** The "running" check doesn't call the
  database or other services, because a database outage would restart every healthy
  server. The "ready" check calls what the service needs to answer requests.

## Metrics and alerts

- **Request count, errors, and duration first.** Record them for each endpoint and
  each service that the code calls.
- **IDs in logs and traces, not in metric labels.** Use labels with few possible
  values, such as the status or a route pattern like `/orders/{id}`. Each new value
  adds cost.
- **Alerts for effects on users.** Send one when requests fail or are slow, not for
  every error. Say in it what to do.
