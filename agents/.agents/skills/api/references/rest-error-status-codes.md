# REST Error Status Codes

Use this file to decide which status codes each REST endpoint documents, and
how to report several failures in one response. `api` Rule 3 says which code
a given failure returns.

## Codes Each Endpoint Documents

- Document every status code the endpoint can return, and no others. A code
  listed on an endpoint that cannot produce it hides the codes that matter.
- A `401` carries a `WWW-Authenticate` header.
- An idempotency key reused with a different body is a `409`.
- Define `500` once for the whole API, as the OpenAPI `default` response or
  a shared entry in `components/responses`, instead of repeating it on every
  endpoint. Do the same for codes a gateway or platform can return on any
  route.

## Several Failures in One Request

- Return all actionable request errors together, each pointing at the input
  it rejects.
- When those errors carry different `4xx` statuses, follow the operation's
  documented choice: the most specific status, or `400` with per-field
  details.
- Never report a client failure and a service or upstream failure together
  as a client error.
