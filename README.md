# Hub-and-Spoke Integration PoC

A proof-of-concept demonstrating the Hub-and-Spoke integration pattern. Instead of wiring every SaaS source directly to every client (N x M connectors), all data flows through a single canonical model — reducing the problem to N + M.

## How It Works

```
SaaS A ──┐                       ┌──> Client 1
         ├──> [ Canonical Hub ] ──┤
SaaS B ──┘                       └──> Client 2
```

The pipeline runs four stages:

1. **Fetch** — Pull raw data from mock SaaS APIs
2. **Ingest** — Store raw payloads verbatim in `datalake_raw/`
3. **Transform** — Normalize into a `StandardCustomer` canonical model
4. **Egress** — Reshape and write to `client_destination/`

## Quick Start

```bash
cd p2p-integrations
python pipeline.py
```

No dependencies beyond Python 3.7+ (stdlib only).

## Output

After running, two directories are created:

- `datalake_raw/` — Raw JSON snapshots from each source
- `client_destination/` — Transformed JSON files ready for the client

## Further Reading

See [architecture.md](architecture.md) for detailed schemas, field mappings, and extension guides.
# p2p-integrations
