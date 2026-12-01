# Idempotency

Use this file when a public mutation must be safe to retry.

## Contract

Document, for every retryable mutation, the key's scope, how long the server
keeps the keyed response, what a repeat of the same key and body returns,
and what the same key with a different body or a still-running first
request returns.

## Server Floor

- Store the key with a hash of the request, the response, and the status,
  within its scope.
- Claim the key atomically before running the mutation, so two concurrent
  requests with one key cannot both run it.
- Compare the request hash before replaying, and reject a mismatch with the
  documented conflict status.

## Client Floor

- Generate the key once per logical operation, before the first attempt,
  and reuse it on every retry of that operation.
- Log the key so duplicate attempts can be traced.
