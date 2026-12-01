---
name: api
description: "House rules for HTTP APIs and service calls: contracts first, compatibility, status codes, errors with correlation ids, retries, live updates, pagination, webhooks. Use when changing an endpoint, contract, error body, or a call to another service."
---

# API

## Iron law

Write the OpenAPI spec first, keep shipped consumers working, and pick the
status by where the failure starts.

## Rules

1. Sketch the consumer-visible behavior in the OpenAPI spec (or the repo's
   API spec) before writing the handler, then build from it. List every
   response: success, errors, empty results, pagination, and auth failures.
   A fix that restores existing behavior follows the current contract.
2. Keep shipped contracts working for consumers you can't update in the same
   release, such as installed apps and open browser tabs. A rename, removal,
   required addition, status change, or change in meaning needs a successor
   (new field, endpoint, or version) or a deprecation window announced with
   `Deprecation` (RFC 9745) and `Sunset` (RFC 8594) headers. Optional
   additions old consumers can ignore change in place. Use one versioning
   scheme per service, and don't bump it for compatible additions.
3. Pick the status by where the failure starts. Map dependency failures into
   this API's own error shape; don't pass an upstream status or body through.
   Well-formed input that breaks a domain rule is `422`, not `400`. Return
   `404` instead of `403` when the caller shouldn't learn the resource
   exists, and `200` with an empty list for an empty collection. A
   dependency that is down is `503`, one that timed out is `504`, and one
   that answered with something unusable is `502`.
4. Keep an existing service's representation and error contract. A new REST
   resource API with no established format defaults to JSON:API, unless a
   domain standard or client need favors another documented choice. Errors
   use the chosen format's native shape, else RFC 9457 Problem Details.
   Don't claim conformance to a standard the API doesn't meet.
5. Middleware is for transport-wide concerns: logging, tracing, rate limits.
   Endpoint validation, ownership checks, authorization, and domain
   invariants stay at the route or domain boundary.
6. An endpoint that accepts retried mutations, returns a paginated list, or
   sends webhooks meets the floor in the matching reference below. Read it
   before writing the handler.
7. The same order holds for any contract, not only HTTP: write the contract
   (OpenAPI spec, types, or schema) before the code that implements it.
8. For live updates, use polling, SSE, or WebSockets. Adopt Kafka or another
   stream only after naming a need they can't meet, such as replay or
   fan-out.
9. For each call to another service, declare timeout, retry, and failure
   behavior together. Retry only idempotent transient failures, in one
   layer, with capped, jittered backoff.
10. Give every error response a correlation id that also appears in the log
    line for that failure.

## Workflow

1. Write or update the spec with every response the change adds (Rules 1
   and 7).
2. Check the spec change against shipped consumers (Rule 2), and stop for
   approval before a breaking change.
3. Implement the handler from the spec, reading the matching reference for
   retries, pagination, or webhooks (Rule 6). Give each outgoing call its
   timeout, retry, and failure behavior (Rule 9).
4. Add contract tests that call the endpoint and assert the documented
   status, body, and headers.

## Done when

- Every response the code can return is in the spec, and no other.
- No shipped consumer breaks without a successor or deprecation headers.
- Errors share one shape, and no upstream status leaks through.

## References

- `references/idempotency.md`: read before writing a mutation clients retry.
- `references/pagination.md`: read before writing a paginated list.
- `references/webhooks.md`: read before sending or receiving webhooks.
- `references/rest-error-status-codes.md`: read when deciding which statuses
  an endpoint documents, or when one response must report several failures.
