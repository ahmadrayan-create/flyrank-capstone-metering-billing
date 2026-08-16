# System Design Document: FlyRank Metering & Billing Engine

## 1. Overview
The FlyRank Metering & Billing Engine is a high-availability, multi-tenant backend service designed to track high-frequency resource consumption (tokens/API calls), enforce hard quota boundaries, prevent double-counting via idempotency, and calculate exact costs down to integer-cent precision.

## 2. Core Architecture & Database Schema
* **Tenants Table:** Manages organization profiles, subscription plans (`free`, `pro`, `enterprise`), dynamic quota limits, and Stripe customer IDs.
* **Usage Events Table:** Stores raw metering events with a composite unique constraint on `(tenant_id, idempotency_key)` to guarantee atomic, double-write protection.

## 3. API Route Summary
* `POST /v1/generate` — Computes token usage, verifies organization quotas, and logs metering events idempotently.
* `GET /v1/usage` — Retrieves cumulative aggregate usage statistics and current billing metrics for a specific tenant.
* `POST /v1/checkout` — Generates Stripe Checkout session links to facilitate tier upgrades.
* `POST /v1/webhooks/stripe` — Synchronizes Stripe subscription updates securely via cryptographic signature validation.

## 4. Error Code Matrix
| HTTP Status | Condition | Description |
| :--- | :--- | :--- |
| **`400 Bad Request`** | Invalid Webhook Signature | Triggered when a Stripe event fails cryptographic verification. |
| **`402 Payment Required`** | Free Tier Quota Exhaustion | Triggered when a free tier user exceeds their hard usage ceiling. |
| **`429 Too Many Requests`** | Pro/Enterprise Rate Limit Exceeded | Triggered when paid tier limits or velocity thresholds are surpassed. |

## 5. Key Technical Decisions
* **Idempotency Strategy:** Enforcing a database-level unique index on tenant and idempotency keys to ensure network retries never inflate bills or usage metrics.
* **Money Representation:** All monetary values are handled using integer cents (e.g., `1050` for `$10.50`) to avoid floating-point rounding errors.
* **Quota Enforcement Middleware:** Intercepts requests to validate remaining quotas before compute resources are allocated, returning HTTP `402` or `429` as required.