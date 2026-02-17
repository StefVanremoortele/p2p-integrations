# Hub-and-Spoke Integration PoC — Architecture

## 1. Problem Statement

Enterprise environments accumulate SaaS tools over time. Each tool stores customer data in its own proprietary schema. When a downstream client needs a unified view, the naive approach is **point-to-point integration**: every source connects directly to every destination.

This creates an **N x M** wiring problem. Adding one new source means writing a new connector for *every* client, and vice versa.

```
BEFORE: Point-to-Point (N x M connectors)
──────────────────────────────────────────

  SaaS A ──────┬──────> Client 1
               └──────> Client 2

  SaaS B ──────┬──────> Client 1
               └──────> Client 2

  SaaS C ──────┬──────> Client 1
               └──────> Client 2

  Total connectors: 3 sources x 2 clients = 6
  Add 1 source   → +2 connectors
  Add 1 client   → +3 connectors
```

The **Hub-and-Spoke** pattern collapses this to **N + M**. Every source maps into a single canonical model (the Hub), and every client maps out of it.

```
AFTER: Hub-and-Spoke (N + M connectors)
────────────────────────────────────────

  SaaS A ──┐
            │
  SaaS B ──┼──> [ Canonical Hub ] ──┬──> Client 1
            │                       │
  SaaS C ──┘                       └──> Client 2

  Total connectors: 3 sources + 2 clients = 5
  Add 1 source   → +1 connector
  Add 1 client   → +1 connector
```

---

## 2. Architecture Overview

The pipeline executes four sequential stages:

```
┌─────────────┐    ┌─────────────┐    ┌─────────────────┐    ┌──────────────┐
│  Stage 1    │    │  Stage 2    │    │    Stage 3      │    │   Stage 4    │
│ Mock Sources│───>│ Raw Data    │───>│   Canonical     │───>│ Client       │
│ (SaaS APIs) │    │ Lake        │    │   Transform     │    │ Egress       │
└─────────────┘    └─────────────┘    └─────────────────┘    └──────────────┘
 fetch_from_*()     ingest_raw()      transform_to_          push_to_client()
                                      canonical()
```

| Stage | Responsibility | Input | Output |
|-------|---------------|-------|--------|
| 1 — Mock Sources | Simulate SaaS API responses | None (hardcoded) | `dict` per source |
| 2 — Raw Data Lake | Persist raw payloads verbatim | Source name + `dict` | JSON file on disk |
| 3 — Canonical Transform | Normalize into a standard model | Raw JSON filepath + source key | `StandardCustomer` dataclass |
| 4 — Client Egress | Reshape for downstream consumer | `StandardCustomer` | Client-specific JSON file |

---

## 3. Pipeline Stages

### Stage 1: Mock Sources

Simulate external SaaS API calls. In production these would be HTTP requests; here they return hardcoded dicts.

```python
def fetch_from_saas_a() -> dict:
    """Simulates an API response from SaaS Provider A."""
    return {"AccountName": "Acme Corp", "id": 1}

def fetch_from_saas_b() -> dict:
    """Simulates an API response from SaaS Provider B."""
    return {"Company_Name": "Globex Inc", "id": 2}
```

### Stage 2: Raw Data Lake

Stores the exact payload received from each source before any transformation. This enables replay and debugging without calling the source again. The PoC uses the local filesystem; in production this would be S3/Blob storage.

```python
def ingest_raw(source_name: str, data: dict) -> str:
    """Saves raw JSON to the data lake and returns the file path."""
```

Writes to `datalake_raw/` with timestamped filenames.

### Stage 3: Canonical Transform

Reads a raw JSON file and normalizes it into the `StandardCustomer` dataclass — the Hub of the pattern. A `FIELD_MAP` dictionary drives the per-source mapping logic.

```python
@dataclass
class StandardCustomer:
    source: str         # e.g. "saas_a"
    standard_name: str  # normalized customer name
    raw_id: int         # original record ID

FIELD_MAP = {
    "saas_a": "AccountName",
    "saas_b": "Company_Name",
}

def transform_to_canonical(filepath: str, source: str) -> StandardCustomer:
    """Reads a raw JSON file and normalises it into a StandardCustomer."""
```

### Stage 4: Client Egress

Converts the canonical model into whatever format the downstream client expects and persists it. This is the Spoke of the pattern.

```python
def push_to_client(customer: StandardCustomer) -> str:
    """Transforms a StandardCustomer into client-specific JSON and saves it."""
```

Writes to `client_destination/` with filenames based on customer name and timestamp.

---

## 4. Data Schemas

### SaaS A — Raw Payload

```json
{
  "AccountName": "Acme Corp",
  "id": 1
}
```

| Field | Type | Description |
|-------|------|-------------|
| `AccountName` | `str` | Customer name as stored in SaaS A |
| `id` | `int` | SaaS A's internal record identifier |

### SaaS B — Raw Payload

```json
{
  "Company_Name": "Globex Inc",
  "id": 2
}
```

| Field | Type | Description |
|-------|------|-------------|
| `Company_Name` | `str` | Customer name as stored in SaaS B |
| `id` | `int` | SaaS B's internal record identifier |

### Canonical Model — `StandardCustomer`

```python
StandardCustomer(source="saas_a", standard_name="Acme Corp", raw_id=1)
```

| Field | Type | Description |
|-------|------|-------------|
| `source` | `str` | Identifier for the originating SaaS system |
| `standard_name` | `str` | Normalized customer name |
| `raw_id` | `int` | Original record ID from the source |

### Client Egress Payload

```json
{
  "clientCustomerName": "Acme Corp",
  "originSystem": "saas_a",
  "internalId": 1,
  "exportedAt": "2026-02-17T19:03:11.375492"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `clientCustomerName` | `str` | Maps from `StandardCustomer.standard_name` |
| `originSystem` | `str` | Maps from `StandardCustomer.source` |
| `internalId` | `int` | Maps from `StandardCustomer.raw_id` |
| `exportedAt` | `str` | ISO 8601 timestamp of when the record was exported |

---

## 5. Field Mapping Reference

This table traces how a single customer name field flows from each source through the canonical model and out to the client.

| Source | Raw Field | Canonical Field | Client Egress Field |
|--------|-----------|-----------------|---------------------|
| `saas_a` | `AccountName` | `standard_name` | `clientCustomerName` |
| `saas_b` | `Company_Name` | `standard_name` | `clientCustomerName` |
| (all) | `id` | `raw_id` | `internalId` |
| (derived) | — | `source` | `originSystem` |
| (generated) | — | — | `exportedAt` |

The mapping from raw field to canonical field is driven by the `FIELD_MAP` dictionary:

```python
FIELD_MAP = {
    "saas_a": "AccountName",   # SaaS A calls it "AccountName"
    "saas_b": "Company_Name",  # SaaS B calls it "Company_Name"
}
```

---

## 6. File Naming Conventions

### Raw Data Lake

```
Pattern:  {YYYYMMDD}_{HHMMSS}_{source_name}.json
Example:  20260217_190311_saas_a.json
```

- Timestamp comes from `datetime.now().strftime("%Y%m%d_%H%M%S")`
- `source_name` is the key used in the pipeline (e.g. `saas_a`, `saas_b`)

### Client Destination

```
Pattern:  client_{sanitized_name}_{YYYYMMDD}_{HHMMSS}.json
Example:  client_Acme_Corp_20260217_190311.json
```

- `sanitized_name` replaces spaces with underscores: `"Acme Corp"` becomes `"Acme_Corp"`
- Timestamp format is the same as raw lake files

---

## 7. Directory Structure

After a pipeline run the project looks like this:

```
p2p-integrations/
├── pipeline.py                  # Main pipeline script
├── architecture.md              # This document
├── CLAUDE.md                    # Agent persona instructions
├── plans.md                     # Planning notes
├── prompt.md                    # Original prompt
├── datalake_raw/                # Stage 2 output
│   ├── 20260217_190311_saas_a.json
│   └── 20260217_190311_saas_b.json
└── client_destination/          # Stage 4 output
    ├── client_Acme_Corp_20260217_190311.json
    └── client_Globex_Inc_20260217_190311.json
```

---

## 8. Data Flow Trace

End-to-end walkthrough of a single record — SaaS A's "Acme Corp" — through all four stages.

### Stage 1: Fetch

`fetch_from_saas_a()` returns the raw dict:

```json
{"AccountName": "Acme Corp", "id": 1}
```

### Stage 2: Ingest

`ingest_raw("saas_a", {"AccountName": "Acme Corp", "id": 1})` writes the payload verbatim to:

```
datalake_raw/20260217_190311_saas_a.json
```

File contents are identical to the input dict.

### Stage 3: Transform

`transform_to_canonical("datalake_raw/20260217_190311_saas_a.json", "saas_a")`:

1. Reads the raw JSON file from disk.
2. Looks up `FIELD_MAP["saas_a"]` → `"AccountName"`.
3. Extracts `raw["AccountName"]` → `"Acme Corp"` and `raw["id"]` → `1`.
4. Returns:

```python
StandardCustomer(source="saas_a", standard_name="Acme Corp", raw_id=1)
```

### Stage 4: Egress

`push_to_client(customer)` reshapes the canonical model into the client's expected format:

```json
{
  "clientCustomerName": "Acme Corp",
  "originSystem": "saas_a",
  "internalId": 1,
  "exportedAt": "2026-02-17T19:03:11.375492"
}
```

Writes to:

```
client_destination/client_Acme_Corp_20260217_190311.json
```

---

## 9. How to Extend

### Adding a New Source (e.g. SaaS C)

1. **Write a fetch function** that returns the source's raw payload:

```python
def fetch_from_saas_c() -> dict:
    return {"customer_name": "Wayne Enterprises", "id": 3}
```

2. **Add an entry to `FIELD_MAP`** mapping the source key to its customer-name field:

```python
FIELD_MAP = {
    "saas_a": "AccountName",
    "saas_b": "Company_Name",
    "saas_c": "customer_name",  # <-- new
}
```

3. **Register it in `main()`**:

```python
sources = {
    "saas_a": fetch_from_saas_a(),
    "saas_b": fetch_from_saas_b(),
    "saas_c": fetch_from_saas_c(),  # <-- new
}
```

No changes to the transform or egress stages are needed — this is the core benefit of Hub-and-Spoke.

### Adding a New Client Destination

1. **Write a new egress function** that accepts a `StandardCustomer` and outputs whatever the new client needs:

```python
def push_to_client_b(customer: StandardCustomer) -> str:
    payload = {
        "name": customer.standard_name,
        "src": customer.source,
    }
    # Write to a different directory or call a different API
    ...
```

2. **Call it from `main()`** alongside or instead of the existing `push_to_client`:

```python
for customer in customers:
    push_to_client(customer)
    push_to_client_b(customer)  # <-- new destination
```

No changes to the source or transform stages are needed.
