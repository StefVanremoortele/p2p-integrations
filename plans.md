# PoC Plan: Hub-and-Spoke Integration Architecture

## Objective

Build a single, runnable Python script that demonstrates a Hub-and-Spoke data integration pattern — replacing N x M point-to-point integrations with a central canonical model.

---

## Architecture Overview

```
[SaaS A] ──┐                              ┌──> [Client Destination]
            ├──> [Raw Data Lake] ──> [Canonical Model (Hub)] ──┤
[SaaS B] ──┘                              └──> (future spokes)
```

**Flow:** Mock Sources --> Raw Ingestion --> Canonical Transform --> Client Egress

---

## Scope

### IN SCOPE (bare minimum for PoC)

- Two mock SaaS source functions returning hardcoded JSON
- Raw file ingestion to a local `datalake_raw/` folder
- A `StandardCustomer` Python dataclass as the canonical model
- Field normalization (`AccountName` / `Company_Name` --> `standard_name`)
- Client egress writing transformed JSON to `client_destination/` folder
- A `main()` that runs the full pipeline end-to-end
- Inline comments explaining architecture decisions and shortcuts

### OUT OF SCOPE (not needed for PoC)

- Real HTTP calls or API clients
- Database storage (Postgres, MongoDB, etc.)
- Error handling beyond basic file I/O
- Logging framework (print statements are fine)
- Unit tests (manual inspection of output folders is sufficient)
- Config files or environment variables
- Multiple client destinations (one is enough to prove the spoke pattern)
- Data validation or schema enforcement

---

## Implementation Plan

### Step 1: Project file setup

- Create `pipeline.py` in `p2p-integrations/`
- No external dependencies — stdlib only (`json`, `os`, `dataclasses`, `datetime`)

### Step 2: Mock Sources (SaaS APIs)

Create two functions:

- `fetch_from_saas_a()` — returns `{"AccountName": "Acme Corp", "id": 1}`
- `fetch_from_saas_b()` — returns `{"Company_Name": "Globex Inc", "id": 2}`

Each returns a Python dict simulating a JSON API response. Hardcoded data, no HTTP.

### Step 3: Raw Data Lake (Intercept & Store)

Create `ingest_raw(source_name: str, data: dict)`:

- Ensures `datalake_raw/` directory exists
- Writes raw JSON to file named `{timestamp}_{source_name}.json`
- Returns the file path for downstream use

This proves we can capture exact payloads before any transformation.

### Step 4: Canonical Model (The Hub)

Define:

```python
@dataclass
class StandardCustomer:
    source: str
    standard_name: str
    raw_id: int
```

Create `transform_to_canonical(file_path: str) -> StandardCustomer`:

- Reads raw JSON file
- Detects source from filename
- Maps `AccountName` or `Company_Name` --> `standard_name`
- Returns a `StandardCustomer` instance

### Step 5: Client Egress (The Spoke)

Create `push_to_client(customer: StandardCustomer)`:

- Ensures `client_destination/` directory exists
- Converts `StandardCustomer` to a client-specific JSON format
- Writes to `client_{standard_name}_{timestamp}.json`

This proves the canonical model can be re-shaped for any downstream consumer.

### Step 6: Main pipeline

```python
def main():
    # 1. Fetch from mock sources
    # 2. Ingest raw data to data lake
    # 3. Transform raw files to canonical model
    # 4. Push canonical data to client destination
```

Wire all steps together. Print progress to stdout so the user can follow the flow.

---

## How to Run

```bash
cd p2p-integrations
python pipeline.py
```

Then inspect:
- `datalake_raw/` — raw JSON files from each source
- `client_destination/` — transformed output for the client

---

## Expected Output

After running, two folders appear with files:

```
p2p-integrations/
├── pipeline.py
├── datalake_raw/
│   ├── 20260217_120000_saas_a.json    # raw from SaaS A
│   └── 20260217_120000_saas_b.json    # raw from SaaS B
└── client_destination/
    ├── client_Acme_Corp_20260217.json  # transformed for client
    └── client_Globex_Inc_20260217.json # transformed for client
```

---

## Intentional Technical Debt (PoC only)

| Shortcut | Why it's OK for now |
|---|---|
| Hardcoded mock data | Proves the pattern without needing real API credentials |
| Local filesystem as "data lake" | Validates ingestion flow; swap for S3/Blob later |
| No error handling | PoC runs in a controlled local environment |
| No tests | Output folders serve as manual verification |
| Single-file script | Keeps the PoC self-contained and easy to share |
| Print statements instead of logging | Sufficient for local demo |
