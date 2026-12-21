---
name: money-and-dates
description: "Choices for storing, calculating, and sending money, dates, and times. Use when code stores, compares, formats, or calculates amounts of money, dates, times, or time zones."
---

# Money and dates

## Money

- **Decimals or integer minor units over floats.** This applies in code, in JSON,
  and in the database. Send a decimal amount in JSON as a string.
- **A currency with every amount.** Store the ISO 4217 code, such as `USD`, next to
  the amount. Return an error when code adds or compares two currencies.
- **Decimal places from currency data.** Don't multiply by 100 for every currency:
  JPY has no decimal places, and KWD has three.
- **One rounding rule.** Use the same one in the whole project. If the spec doesn't
  say whether to round each line or the total, and the results can differ, ask.
- **Convert once.** Store the exchange rate and its time with the converted amount,
  and keep the original amount.

## Dates and times

- **Separate types for a moment and a local date.** Store a moment, such as a
  payment time, in UTC with a type that includes the time zone. Store a birthday
  or opening hours as a local date or time, not as midnight UTC.
- **Repeating events as local time plus a time zone.** Store "Tuesdays at 09:00"
  with a zone name such as `Europe/London`. A stored UTC time is an hour wrong
  after the clocks change.
- **Calendar math over seconds.** Add one day with a date library. Don't add 86,400
  seconds, because some days have 23 or 25 hours.
- **RFC 3339 with an offset in APIs.** Reject a time with no offset, or document
  the zone that the API uses for it.
