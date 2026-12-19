---
name: api
description: "Design choices for HTTP APIs. Use when adding or changing an endpoint, handler, status code, error body, paginated list, webhook, or call to another service."
---

# HTTP APIs

In an existing API, keep its response and error format.

## Contract

- **Every response in the spec.** Before writing the handler, list them all in
  the OpenAPI spec, errors included. Where the framework generates the spec from
  code, list them in its types and annotations.
- **Plain JSON for data, Problem Details (RFC 9457) for errors.** Report all
  input errors together, and name each field.
- **A correlation ID in every error.** Log the same ID with the failure.
- **A new version only when asked.** If the user asks for backward
  compatibility, add one and mark the old one with `Deprecation` and `Sunset`
  headers.

## Status codes

Pick the status by where the failure happens.

- `422` for well-formed input that breaks a domain rule; `400` for input that
  can't be parsed.
- `404` over `403` when the response must not show that the resource exists.
- `200` with an empty list for an empty collection.
- `503` when a dependency is down, `504` when it times out, and `502` when its
  response is unusable. Don't pass its status or body through.

## Behavior

- **Checks at the route, not in middleware.** Use middleware for
  authentication, logging, tracing, and rate limits. Put validation, ownership
  checks, and authorization in the route or the domain code.
- **Cursors over page numbers.** Order by a key with a unique tiebreaker, and cap
  the page size on the server. Return `400` for a bad cursor, not the first
  page. Page numbers suit small, static lists.
- **Idempotency keys for writes that consumers retry.** Store the key
  atomically before the work, and return the stored response for a repeat. Return
  `422` for the same key with a different body, and `409` while the first request
  is still running.
- **Signed webhooks.** Sign the raw body and a timestamp with HMAC-SHA-256. Send
  a stable event ID for dropping repeats.
- **A timeout on every call to another service.** If you add retries, retry only
  idempotent requests that failed for a temporary reason, in one layer, with
  capped, jittered backoff.
- **Polling, server-sent events, or WebSockets over a streaming platform.** Add
  one only for a named need, such as replay or fan-out.
