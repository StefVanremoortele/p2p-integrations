# Q&A

## What does this system do?

It takes customer data from multiple SaaS providers (each with their own schema), normalizes it into a single canonical format, and delivers it to downstream clients in whatever shape they need.

The PoC proves this with two mock sources (SaaS A and SaaS B) and one client destination, all running locally with JSON files on disk.

## What problem does it solve?

When you have N sources and M clients, connecting them directly creates N x M integrations. Every new source means writing a connector for every client, and every new client means writing a connector for every source.

This system reduces that to N + M by routing everything through one canonical model in the middle.

## What pattern does it use?

**Hub-and-Spoke** (also called a mediated integration or message broker pattern).

- Sources are the spokes on the inbound side — each maps _into_ the canonical model
- Clients are the spokes on the outbound side — each maps _out of_ the canonical model
- The canonical model (`StandardCustomer`) is the hub

This is a well-established Enterprise Integration Pattern (EIP). Further reading:

- [Enterprise Integration Patterns — Message Broker](https://www.enterpriseintegrationpatterns.com/patterns/messaging/MessageBroker.html)
- [Microsoft — Hub-and-Spoke integration topology](https://learn.microsoft.com/en-us/biztalk/core/hub-and-spoke-architecture)
- [Wikipedia — Enterprise Application Integration](https://en.wikipedia.org/wiki/Enterprise_application_integration)

## How do I run it?

```bash
cd p2p-integrations
python pipeline.py
```

After running, inspect `datalake_raw/` for raw payloads and `client_destination/` for egress files.

## What is the canonical model?

A Python dataclass called `StandardCustomer` with three fields:

| Field | Type | Purpose |
|-------|------|---------|
| `source` | `str` | Which SaaS system the record came from |
| `standard_name` | `str` | The normalized customer name |
| `raw_id` | `int` | The original record ID from the source |

Every source maps into this shape. Every client maps out of it.

## How do I add a new source?

1. Write a fetch function that returns the source's raw payload
2. Add one entry to `FIELD_MAP` mapping the source key to its customer-name field
3. Register it in the `sources` dict inside `main()`

No changes to transform or egress code are needed.

## How do I add a new client?

1. Write a new egress function that accepts a `StandardCustomer` and outputs whatever the client needs
2. Call it from `main()` alongside the existing `push_to_client`

No changes to source or transform code are needed.

## What does this system NOT do?

- **No real API calls** — sources are hardcoded mocks, not live HTTP requests
- **No authentication or secrets management** — no OAuth, API keys, or vaults
- **No error handling or retries** — if something fails, the pipeline stops
- **No scheduling** — there is no cron, queue, or event trigger; you run it manually
- **No cloud storage** — raw lake and egress files are local JSON, not S3/Blob/GCS
- **No database** — there is no persistent datastore or deduplication
- **No schema validation** — incoming payloads are trusted without checks
- **No logging or monitoring** — just `print()` statements to stdout
- **No multi-tenant support** — one pipeline, one client shape
- **No incremental or delta sync** — every run processes all sources from scratch
- **No tests** — there are no unit or integration tests

These are intentional trade-offs for a PoC. See `CLAUDE.md` for the project's stance on scope and technical debt.
