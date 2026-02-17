"""
Hub-and-Spoke Integration PoC
==============================
This script demonstrates a central "Data Lake" integration pattern.
Instead of N x M point-to-point integrations between SaaS providers and clients,
all data flows through a single canonical model (the Hub), which can then be
reshaped for any downstream consumer (the Spokes).

Flow: Mock Sources --> Raw Ingestion --> Canonical Transform --> Client Egress

Run: python pipeline.py
"""

import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime


# ---------------------------------------------------------------------------
# Step 1: MOCK SOURCES (The SaaS APIs)
# ---------------------------------------------------------------------------
# In production these would be real HTTP calls to external APIs.
# For the PoC, hardcoded dicts prove the pattern without credentials.

def fetch_from_saas_a() -> dict:
    """Simulates an API response from SaaS Provider A."""
    return {"AccountName": "Acme Corp", "id": 1}


def fetch_from_saas_b() -> dict:
    """Simulates an API response from SaaS Provider B."""
    return {"Company_Name": "Globex Inc", "id": 2}


# ---------------------------------------------------------------------------
# Step 2: THE "RAW" DATA LAKE (Intercept & Store)
# ---------------------------------------------------------------------------
# Stores the exact payload from each source before any transformation.
# This lets us replay or debug integrations without hitting the source again.
# PoC shortcut: local filesystem instead of S3/Blob storage.

RAW_LAKE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datalake_raw")


def ingest_raw(source_name: str, data: dict) -> str:
    """Saves raw JSON to the data lake and returns the file path."""
    os.makedirs(RAW_LAKE_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{source_name}.json"
    filepath = os.path.join(RAW_LAKE_DIR, filename)
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)
    print(f"  [RAW LAKE] Stored {source_name} payload -> {filename}")
    return filepath


# ---------------------------------------------------------------------------
# Step 3: THE CANONICAL MODEL (The Hub)
# ---------------------------------------------------------------------------
# This is the single source of truth that all sources map INTO
# and all clients map OUT OF. Adding a new SaaS source only requires
# one new mapping function — not one per client.

@dataclass
class StandardCustomer:
    source: str
    standard_name: str
    raw_id: int


# Field mapping: tells the transformer which raw field holds the customer name
# for each source. Adding a new source = adding one entry here.
FIELD_MAP = {
    "saas_a": "AccountName",
    "saas_b": "Company_Name",
}


def transform_to_canonical(filepath: str, source: str) -> StandardCustomer:
    """Reads a raw JSON file and normalises it into a StandardCustomer."""
    with open(filepath, "r") as f:
        raw = json.load(f)

    name_field = FIELD_MAP[source]
    return StandardCustomer(
        source=source,
        standard_name=raw[name_field],
        raw_id=raw["id"],
    )


# ---------------------------------------------------------------------------
# Step 4: THE CLIENT EGRESS (The Spoke)
# ---------------------------------------------------------------------------
# Converts the canonical model to whatever format the client expects.
# PoC shortcut: writes to a local folder instead of calling a real API.

CLIENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "client_destination")


def push_to_client(customer: StandardCustomer) -> str:
    """Transforms a StandardCustomer into client-specific JSON and saves it."""
    os.makedirs(CLIENT_DIR, exist_ok=True)

    # The client wants a specific shape — this is where you'd customise per-client.
    client_payload = {
        "clientCustomerName": customer.standard_name,
        "originSystem": customer.source,
        "internalId": customer.raw_id,
        "exportedAt": datetime.now().isoformat(),
    }

    safe_name = customer.standard_name.replace(" ", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"client_{safe_name}_{timestamp}.json"
    filepath = os.path.join(CLIENT_DIR, filename)
    with open(filepath, "w") as f:
        json.dump(client_payload, f, indent=2)
    print(f"  [EGRESS]   Pushed {customer.standard_name} -> {filename}")
    return filepath


# ---------------------------------------------------------------------------
# Step 5: MAIN PIPELINE
# ---------------------------------------------------------------------------

def main():
    print("=" * 60)
    print("Hub-and-Spoke Integration PoC")
    print("=" * 60)

    # --- Fetch from mock sources ---
    print("\n1. Fetching from mock SaaS sources...")
    sources = {
        "saas_a": fetch_from_saas_a(),
        "saas_b": fetch_from_saas_b(),
    }

    # --- Ingest raw payloads into the data lake ---
    print("\n2. Ingesting raw data into the data lake...")
    raw_files = []
    for source_name, payload in sources.items():
        filepath = ingest_raw(source_name, payload)
        raw_files.append((filepath, source_name))

    # --- Transform raw data into canonical model ---
    print("\n3. Transforming raw data into canonical model...")
    customers = []
    for filepath, source_name in raw_files:
        customer = transform_to_canonical(filepath, source_name)
        print(f"  [TRANSFORM] {customer.source} -> StandardCustomer(standard_name='{customer.standard_name}')")
        customers.append(customer)

    # --- Push canonical data to client destination ---
    print("\n4. Pushing canonical data to client destination...")
    for customer in customers:
        push_to_client(customer)

    print("\n" + "=" * 60)
    print("Pipeline complete. Inspect these folders:")
    print(f"  Raw data lake:      {RAW_LAKE_DIR}")
    print(f"  Client destination: {CLIENT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
