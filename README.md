# FlyRank Usage Metering & Billing Engine

> **FlyRank Backend AI Engineering Internship — Capstone Project**
> A production-grade metering, quota enforcement, and billing engine with guaranteed **no-double-count idempotency**, integer money math, and database-backed Stripe test-mode webhook synchronization.
> 
> 

---

## Overview

In multi-tenant SaaS platforms, backend billing engines must reliably answer three core questions: *How much has a customer used?*, *What does it cost?*, and *Have they reached their plan limits?*

This service acts as the central metering and billing gateway for FlyRank. It handles high-throughput token and API-call recording, enforces strict subscription quota boundaries, calculates granular token costs in micro-cents without floating-point errors, and keeps tenant plan states synchronized via signature-verified Stripe webhooks.

### Core Architectural Guarantees

* **Exactly-Once Metering:** Every billable event is deduplicated at the database layer using composite unique constraints `(tenant_id, idempotency_key)`. Retried network requests return the original result without duplicate billing records.


* **Honest Boundary Enforcement:** Quota checks prevent usage before compute resources are spent. Free plan exhaustion returns HTTP `402 Payment Required`, while Pro plan overages return HTTP `429 Too Many Requests`.


* **Integer Money Math:** All pricing calculations use micro-cents ($1.00 = 1,000,000$ micro-cents) to prevent floating-point rounding errors.


* **Durable Webhook Processing:** Stripe webhook event IDs are checked and persisted in PostgreSQL (`ProcessedStripeEvent`), guaranteeing replay protection across container restarts.



---

## System Architecture

```text
                                 +---------------------------------------+
                                 |          Client Request               |
                                 +---------------------------------------+
                                                     |
                                                     v
                                  +-------------------------------------+
                                  |     FastAPI Gateway (v1/generate)   |
                                  +-------------------------------------+
                                                     |
                                                     v
                                  +-------------------------------------+
                                  |            QuotaService             |
                                  |   (Check current vs plan limit)     |
                                  +-------------------------------------+
                                      /                             \
                       Exceeded      /                               \ Within Limit
                                    v                                 v
        +---------------------------------------+      +-----------------------------------+
        | HTTP 402 (Free) / HTTP 429 (Pro)      |      |           MeterService            |
        | Clear JSON Error & Limit Metrics      |      |   (Record granular usage events)  |
        +---------------------------------------+      +-----------------------------------+
                                                                      |
                                                                      v
                                                       +-----------------------------------+
                                                       |         PostgreSQL DB             |
                                                       |  - tenants                        |
                                                       |  - usage_events (unique key index)|
                                                       |  - subscriptions                  |
                                                       |  - processed_stripe_events        |
                                                       +-----------------------------------+
                                                                      ^
                                                                      |
+----------------------+     Stripe CLI / Webhook      +-----------------------------------+
| Stripe Checkout Flow |------------------------------>|  POST /v1/webhooks/stripe         |
| (Test Mode)          |  (Signed: Whsec_ secret)      |  - Verify signature & deduplicate |
+----------------------+                               +-----------------------------------+

```

---

## Tech Stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| **Language** | Python 3.11 | Modern asynchronous runtime

 |
| **Framework** | FastAPI + Uvicorn | High-performance ASGI framework with automatic OpenAPI docs

 |
| **ORM / Database** | SQLModel + PostgreSQL 15 | Type-safe SQL modeling and persistent multi-tenant data storage

 |
| **Payments** | Stripe Python SDK + Stripe CLI | Sandbox subscription checkout and local webhook event forwarding

 |
| **Containerization** | Docker & Docker Compose | Containerized application and database orchestration

 |
| **Testing** | Pytest + HTTPX | Automated unit, integration, and boundary test execution

 |

---

## Subscription Plans & Pricing Rules

### Plan Quotas

| Plan | Monthly API Call Quota | Monthly Token Quota | Overage Behavior |
| --- | --- | --- | --- |
| **Free** | 1,000 calls

 | 100,000 tokens

 | HTTP `402 Payment Required`<br> |
| **Pro** | 50,000 calls

 | 5,000,000 tokens

 | HTTP `429 Too Many Requests`<br> |

### AI Token Micro-Cent Pricing Strategy

Token costs are computed on a granular basis using fixed integer rates:

* **Input Tokens:** 1 micro-cent / token ($10 \text{ cents per } 100\text{k tokens}$)


* **Output Tokens:** 3 micro-cents / token ($30 \text{ cents per } 100\text{k tokens}$)


* **Cached Input Tokens:** 0 micro-cents / token (Discounted cached rate)


* **Reasoning Tokens:** 2 micro-cents / token (Billed as specialized generation)



---

## Repository Structure

```text
flyrank-capstone-metering-billing/
├── app/
│   ├── api/
│   │   ├── checkout.py        # Stripe checkout session creation
│   │   ├── deps.py            # Dependency injection (session, tenant header)
│   │   ├── generate.py        # Billable generation endpoint & metering trigger
│   │   ├── usage.py           # Cumulative usage rollup & projections API
│   │   └── webhooks.py        # Signature-verified Stripe webhook handler
│   ├── services/
│   │   ├── cost.py            # Micro-cent token pricing & base fee engine
│   │   ├── meter.py           # Idempotent event recorder
│   │   ├── quota.py           # Quota boundary checking & HTTP status handling
│   │   └── stripe_service.py  # Stripe SDK wrapper
│   ├── config.py              # Pydantic Settings & environment variables
│   ├── database.py            # DB engine & session generators
│   ├── main.py                # FastAPI initialization & lifespan configuration
│   ├── models.py              # SQLModel schema definitions
│   └── schemas.py             # Pydantic request & response models
├── tests/
│   ├── conftest.py            # Test fixture setup & SQLite memory session
│   ├── test_cost.py           # Micro-cent pricing unit tests
│   ├── test_metering.py       # Idempotency & duplicate event prevention tests
│   ├── test_quota.py          # 402/429 boundary condition tests
│   └── test_webhooks.py       # Signature verification & event replay tests
├── .env.example               # Environment variables template
├── BUILDLOG.md                # Engineering decision log & AI usage disclosure
├── capstone.yaml              # Evaluation manifest & probe configuration
├── docker-compose.yml         # Local database & app orchestration
├── EVIDENCE.md                # Verification evidence & test output proof
├── LICENSE.md                 # Project license
├── README.md                  # Comprehensive documentation
└── requirements.txt           # Locked dependency list

```

---

## Getting Started & Local Setup

### Prerequisites

* **Docker & Docker Compose**
* **Python 3.11+**
* **Stripe CLI** (for local webhook forwarding)



### 1. Environment Configuration

Clone the repository and copy the example environment file:

```bash
git clone https://github.com/your-username/flyrank-capstone-metering-billing.git
cd flyrank-capstone-metering-billing
cp .env.example .env

```

Ensure your `.env` contains valid test credentials:

```env
DATABASE_URL=postgresql+psycopg://billing:billing@localhost:5432/billing
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRO_PRICE_ID=price_...

```

### 2. Run with Docker Compose

Spin up the PostgreSQL database and FastAPI backend:

```bash
docker compose up -d --build

```

The service will boot on `http://localhost:8000`. Interactive API documentation is available at `http://localhost:8000/docs`.

### 3. Local Webhook Forwarding (Stripe CLI)

To forward Stripe events to your local instance:

```bash
stripe listen --forward-to localhost:8000/v1/webhooks/stripe

```

Copy the webhook signing secret printed by the CLI (`whsec_...`) into your `.env` file.

---

## Tests

### Pre-flight Checklist

Before testing, confirm the following:

1. Docker Desktop is running.
2. PostgreSQL and the FastAPI container are started and healthy:

  ```powershell
  docker compose ps
  ```
<img width="804" height="113" alt="image" src="https://github.com/user-attachments/assets/7d0ee94a-dac6-4b30-95c6-5674e16019c1" />

  The `billing_postgres` service should show `healthy`, and `billing_app` should show `Up`.
3. A `.env` file exists in the project root. The local test setup uses the configured database URL for webhook tests.
4. The project virtual environment exists. If it does not, create it and install dependencies:

  ```powershell
  py -3.11 -m venv venv
  .\venv\Scripts\python.exe -m pip install -r requirements.txt
  ```

### Run All Tests

Run the complete suite from the project root:

```powershell
.\venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```
<img width="808" height="109" alt="image" src="https://github.com/user-attachments/assets/5ec1292f-8134-46e5-be10-6c0b7a94fd8a" />

Verified output in the current project state: **4 passed, 1 failed**. The remaining failure is `tests/test_cost.py::test_cost_calculation`, because the test expects an integer while `CostService` returns a detailed cost dictionary. The metering, quota, and webhook tests pass.

### Run Individual Test Groups

Run the cost test:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_cost.py -v --tb=short
```
<img width="710" height="122" alt="image" src="https://github.com/user-attachments/assets/44b033e1-8cfe-418f-94dc-3b3fdc164d06" />

Run the metering test:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_meter.py -v --tb=short
```
<img width="806" height="118" alt="image" src="https://github.com/user-attachments/assets/da6cf329-98e9-4b54-85c2-4d13b515e55c" />

Run the quota test:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_quota.py -v --tb=short
```
<img width="800" height="108" alt="image" src="https://github.com/user-attachments/assets/959a374a-20ed-45cb-b5f7-a98c116d6bec" />

Run the webhook tests:

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_webhooks.py -v --tb=short
```
<img width="799" height="127" alt="image" src="https://github.com/user-attachments/assets/722fbfdd-61d2-447e-9f72-5cfd4499e73f" />

### Capture Test Results in VS Code

Repeat these steps after each test command above:

1. Open **Terminal > New Terminal** in VS Code.
2. Run the command and wait until pytest displays its final summary.
3. Expand the terminal panel so the command, test names, and summary are visible.
4. Press `Win + Shift + S` and select the terminal output area.
5. Save the screenshot with a name matching the test group, such as `tests-all.png`, `test-cost.png`, `test-meter.png`, `test-quota.png`, or `test-webhooks.png`.

For the full-suite screenshot, include the final line showing `4 passed, 1 failed`. For passing groups, include the final line showing the relevant number of passed tests. For the cost screenshot, keep the assertion traceback visible so the reason for the failure is recorded.

---

## API Reference & Examples

### 1. Execute Billable Generation (`POST /v1/generate`)

Simulates a billable action, meters token usage idempotently, and calculates costs.

**Request:**

```bash
curl -X POST "http://localhost:8000/v1/generate" \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: 1" \
  -H "Idempotency-Key: req_unique_001" \
  -d '{
    "prompt": "Analyze market trends",
    "input_tokens": 100,
    "output_tokens": 200,
    "cached_input_tokens": 50,
    "reasoning_tokens": 25
  }'

```

**Response (HTTP 200 OK):**

```json
{
  "status": "success",
  "tenant_id": 1,
  "processed_tokens": 375,
  "response": "Simulated response for: 'Analyze market trends'"
}

```

---

### 2. Retrieve Tenant Usage & Cost Rollup (`GET /v1/usage`)

Returns aggregate token usage, limit progress, percentage utilization, and calculated costs.

**Request:**

```bash
curl -X GET "http://localhost:8000/v1/usage" \
  -H "X-Tenant-ID: 1"

```

**Response (HTTP 200 OK):**

```json
{
  "tenant_id": 1,
  "plan": "free",
  "used_tokens": 375,
  "token_limit": 100000,
  "usage_percentage": 0.38,
  "cost": {
    "tenant_id": 1,
    "total_micro_cents": 750,
    "token_cost_cents": 0,
    "base_fee_cents": 0,
    "total_cost_cents": 0
  }
}

```

---

### 3. Quota Exhaustion Handlers (`HTTP 402` / `HTTP 429`)

When a Free tenant exceeds their limit (e.g., $100,000$ tokens):

```json
{
  "detail": {
    "error": "quota_exceeded",
    "message": "Free plan limit of 100000 tokens reached. Upgrade to Pro.",
    "used": 100000,
    "limit": 100000
  }
}

```

---

## Terminal Output & Verification

> **Note for Contributors / Reviewers:** Use the commands below to capture live execution logs for evidence submission.
> 
> 

### Test Suite Execution

```bash
python -m pytest tests/ -v

```

```text
<img width="1914" height="743" alt="image" src="https://github.com/user-attachments/assets/dfdb1308-b1ba-4e63-afbf-eef6e0fb293d" />


```

### Stripe Webhook Trigger

```bash
stripe trigger checkout.session.completed

```

```text
<img width="814" height="138" alt="image" src="https://github.com/user-attachments/assets/7fa93dfc-d344-4b33-a316-6f90d4473dd2" />


```

---

## Known Limitations & Trade-Offs

As required by the capstone specification, the following scope boundaries are maintained in this release:

1. **Simulated Generation Execution:** The `/v1/generate` route simulates AI token output and cost accounting without incurring third-party LLM provider API charges.


2. **Simplified Subscription Tiers:** Features two distinct plan tiers (`free` and `pro`). Enterprise custom billing and mid-cycle tier proration calculations are reserved as stretch expansions.


3. **Billing Cycle Anchoring:** Usage rollups calculate cumulative usage across the global event store. Periodic monthly reset schedules require an asynchronous cron worker or billing cycle timestamp filter.



---

## License

Distributed under the [MIT License](LICENSE.md).
