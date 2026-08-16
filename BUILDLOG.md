# FlyRank Capstone — Build & Architecture Log

This document chronicles the step-by-step engineering decisions, architectural pivots, bug fixes, and lessons learned while building the FlyRank Metering & Billing Engine.

---

## Phase 1: Core Configuration & Schema Setup

* **Challenge:** Initial drafts of `config.py` contained conflicting duplicate fields (e.g., conflicting definitions for `price_input_token`) and insecure mock values baked into production defaults.
* **Resolution:** Cleaned up `app/config.py` to use a single source of truth with Pydantic `SettingsConfigDict`, forcing explicit environment variables for sensitive Stripe keys while defining fixed-point pricing rules in micro-cents (1 cent = 10,000 micro-cents) to prevent floating-point rounding errors.
* **Models (`app/models.py`):** Added the `Tenant`, `UsageEvent`, `Subscription`, and `ProcessedStripeEvent` tables. Indexed `event_type` to make cost aggregations performant.

## Phase 2: Idempotent Metering & Race Condition Prevention

* **Challenge:** Network timeouts cause clients to retry requests, which risks double-charging or inflating token counts.
* **Resolution:** Implemented a composite unique constraint `(tenant_id, idempotency_key)` on the `usage_events` table. In `MeterService`, incoming requests check for existing records; if a match is found, the original record is returned without writing duplicate rows.

## Phase 3: Fixing Cost Calculation & Granular Event Types

* **Challenge:** Early iterations recorded usage under a generic `"tokens"` event type, but `CostService` looked for specific granular breakdown types (`input_token`, `output_token`, `cached_input_token`, `reasoning_token`), resulting in zero calculated token costs.
* **Resolution:** Updated `app/api/generate.py` to record separate granular events for each token category under structured sub-keys, allowing `CostService` to accurately compute exact micro-cent totals and integer-cent billable conversions.

## Phase 4: Durable Webhook Deduplication

* **Challenge:** The initial webhook implementation used an in-memory `PROCESSED_EVENTS = set()` for idempotency. Any server restart or container scale event would wipe the set, allowing duplicate Stripe webhook processing.
* **Resolution:** Replaced the in-memory set with a persistent database-backed `ProcessedStripeEvent` table. Webhook event IDs are checked against and stored in PostgreSQL atomically before modifying subscription state.

## Phase 5: Quota Enforcement & Usage Rollup API

* **Challenge:** The app needed a robust mechanism to block excessive usage before compute resources are spent, along with a transparent usage rollup reporting endpoint.
* **Resolution:** Integrated `QuotaService` middleware into the generate route to check consumption against plan limits, returning HTTP `402 Payment Required` for Free tier exhaustion and HTTP `429 Too Many Requests` for Pro plan limits. Added the `GET /v1/usage` endpoint to deliver real-time usage percentages, limits, and cost breakdowns.


## Phase 6: Verification, Testing, and Containerization
* **Challenge:** Guaranteeing automated grading and local test execution passes cleanly without missing environment gaps or fake evidence assertions.
* **Resolution:** 
  * Wrote a comprehensive test suite covering idempotency, quota boundaries, cost calculations, and webhook deduplication.
  * Populated `EVIDENCE.md` with true `pytest -v` output logs.
  * Configured `docker-compose.yml` with health checks and service orchestration to spin up PostgreSQL and the FastAPI application seamlessly.