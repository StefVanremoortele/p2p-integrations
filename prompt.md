Act as a Senior Python Data Engineer. I need to build a Proof of Concept (PoC) for a "Hub-and-Spoke" integration architecture to solve an N x M integration problem. 

Instead of Point-to-Point integrations, I want a central "Data Lake" model where data is ingested, stored raw, transformed into a canonical model, and then pushed to a client.

Please write a clean, runnable Python script that does the following:

1. MOCK SOURCES (The SaaS APIs):
Create two mock functions that return JSON data simulating two different SaaS providers. 
- SaaS A returns a customer with the field "AccountName".
- SaaS B returns a customer with the field "Company_Name".

2. THE "RAW" DATA LAKE (Intercept & Store):
Create an ingestion function that takes the raw JSON from the mock sources and saves it to a local folder called `/datalake_raw`. The files should be named with a timestamp and the source name. This proves we can intercept and store the exact payloads.

3. THE CANONICAL MODEL (The Hub):
Create a Python dataclass called `StandardCustomer`. 
Write a transformation function that reads the raw JSON files from `/datalake_raw`, normalizes both "AccountName" and "Company_Name" into a single field called `standard_name`, and creates a `StandardCustomer` object.

4. THE CLIENT EGRESS (The Spoke):
Create a mock client destination function. It should accept the `StandardCustomer` object, convert it to a client-specific JSON format, and save it to a local folder called `/client_destination`.

Ensure the code includes a `main()` block that runs the entire pipeline end-to-end so I can run it locally and inspect the generated folders and files. Include comments explaining the architecture.