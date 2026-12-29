---
name: api
description: "Design choices for HTTP APIs. Use when adding or changing an endpoint, handler, status code, error body, paginated list, webhook, or call to another service."
---

# HTTP APIs

Keep an existing API's response and error format.

## Contract

- **Every response in the contract,** errors included, before coding. Write or
  extend the OpenAPI spec. If the framework generates it, or an existing API has
  none, use types.
- **Plain JSON for data, Problem Details (RFC 9457) for errors.** Report all
  input errors together, by field.
- **A request ID in every error.** Log it with the failure.
- **A new version only for a breaking change,** if the user asks for backward
  compatibility. Send `Deprecation` on the old one, and `Sunset` only with an
  end date from the user.

## Status codes

Pick by where the failure happens.

- `400` for malformed input; `422` for input that breaks a domain rule.
- `404` over `403` when the response must not show that the resource exists.
- `503` when a dependency is down, `504` on a timeout, `502` for an unusable
  response. Don't relay its status or body.

## Behavior

- **Validation, ownership checks, and authorization in route or domain code.**
  Use middleware for authentication, logging, tracing, and rate limits.
- **Cursors over page numbers.** Order by a key with a unique tiebreaker, and
  cap page size on the server. Return `400` for a bad cursor. Page numbers suit
  small, static lists.
- **Idempotency keys for retried writes.** Claim keys atomically, per consumer
  and operation. Save the response in the write's transaction, once per key. For
  a write alone, claim in that transaction too. Before calling another service,
  commit a claim that expires, and send an idempotency key saved in it. If the
  service accepts none, check what happened before calling again. Return the
  stored response for a repeat, `422` for a different body. A repeat waits or
  gets `409` during the first request, and takes over an expired claim.
- **Signed webhooks.** Sign the raw body and a timestamp with HMAC-SHA-256, and
  add a stable event ID. Verify received webhooks as the provider documents.
- **A timeout on every call to another service.** Limit retries to idempotent
  requests with temporary failures, in one layer, with capped, jittered backoff.
- **Polling, server-sent events, or WebSockets over a streaming platform.** Add
  one only for a named need.
