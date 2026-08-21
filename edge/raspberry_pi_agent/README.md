# DPDP Privacy Sentinel Edge Gateway

Lightweight Raspberry Pi agent for telemetry ingestion and PII redaction.

## Setup

1. Create a virtual environment: `python3 -m venv venv`
2. Activate: `source venv/bin/activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Copy env: `cp .env.example .env` and edit.
5. Run: `uvicorn app.main:app --host 0.0.0.0 --port 8080`

## Tests

Run `pytest` to execute all tests.
