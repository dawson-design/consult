---
name: api
description: "Design choices for HTTP APIs. Use when adding or changing an endpoint, handler, status code, error body, paginated list, webhook, or call to another service."
---

# HTTP APIs

Keep an existing API's response and error format.

## Contract

- **Every response in the contract,** errors included. Use the OpenAPI spec, or
  types if the framework generates it or an existing API has none.
- **Plain JSON for data, Problem Details for errors.** Report all input errors
  by field.
- **A request ID in every error and its log entry.**
- **A new version only for a breaking change,** if the user asks for backward
  compatibility. Send `Deprecation` on the old one, and `Sunset` only with the
  user's end date.
- `400` for malformed input; `422` for input breaking a domain rule; `404` over
  `403` when the response must not show that the resource exists.
- `503` when a dependency is down, `504` on a timeout, `502` for an unusable
  response. Don't relay its status or body.

## Behavior

- **Validation, ownership checks, and authorization in route or domain code, not
  middleware.** Authenticate in middleware.
- **Cursors over page numbers, except small, static lists.** Order by a key
  with a unique tiebreaker; cap page size. Return `400` for a bad cursor, not
  the first page.
- **Idempotency keys for retried writes.** Claim keys atomically, per consumer
  and operation. A repeat gets the stored response, or `422` for a different
  body. During the first request, it waits or gets `409`.
- **One transaction for a write alone:** claim, write, and response.
- **A claim, and any write as pending, committed before a call to another
  service.** The claim outlasts any request. Every attempt sends the same
  idempotency key. Then save the result and final response in one transaction.
  Don't store temporary failures; expire the claim. When a claim expires, a
  repeat or scheduled job continues its pending write. Without key support,
  first check what happened.
- **A job for a call the response doesn't need,** queued in the write's
  transaction.
- **Signed webhooks.** Sign the raw body and a timestamp with HMAC-SHA-256; add
  a stable event ID. Verify received webhooks as the provider documents.
- **A timeout on every call to another service.** Limit retries to idempotent
  requests with temporary failures, in one layer, with capped, jittered backoff.
- **Polling, SSE, or WebSockets over a streaming platform.**
