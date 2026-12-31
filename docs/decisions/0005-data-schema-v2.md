# ADR 0005: Data schema v2 and synthetic data generation

Date: 2026-12-01
Status: proposed (accepted when gate 2 passes)

## Context

Phase 2 needs synthetic data that makes identity resolution measurable. Schema v2 was validated on 2026-11-26. The phase budget is about 8 hours. The full v2 scope was estimated at about 13.5 hours, 13.75 with the latent engagement level.

## Decisions

- Three customer sources with different identifiers: web (email, cookie), POS (full name, phone), support (email, phone). Web and POS share no identifier. Support bridges them.
- Ground truth first, noise after. `raw.truth_identity` keeps the true person of every source row. `raw.truth_person` keeps the clean attributes.
- Noise rates live in `ingestion/config/noise.yml`. Measured rates are written next to the data and checked against the parameters.
- Duplicates: 5% of (person, source) pairs, flagged in the ground truth.
- Personal data kept to first name, last name, email, phone, city. No birth date, no customer address. Reason: fewer columns to classify and erase in the governance scope, and no signal that would make identity matching artificially easy.
- Order, order line, product and store columns are aligned on the public Salesforce Data 360 model where the field names were verified. See `docs/data/salesforce-mapping.md`.
- CSV only, UTF-8, ISO 8601 dates, loaded with `COPY` into typed tables. Types are declared in `schema.py`, never inferred.
- Each person has a latent engagement level (low, medium, high) stored in `truth_person`. It drives the volume of orders and web events so that segments can be scored against it.
- Consents are a log: a withdrawal adds a second row for the same customer and channel. This departs from "one row per customer" in the schema v2 note. It gives phase 3 the history it needs for the consent history table.
- Mail domains use the reserved `.example` top-level domain.

## Phase 2 scope arbitration (option B, 2026-12-01)

| Step | Content | Hours [H] |
|---|---|---|
| 2 (this ADR) | Core of the schema, noise, ground truth, consent, CSAT, web events (`identify`, `page`, `track`) | about 12 |
| 2b | Email events with consent test, mobile events, `utm_source` | about 1.75 |

The cut order from the roadmap was applied: `utm_source`, then mobile, then email. Lot A is untouched, noise on identifiers is untouched, ground truth is untouched. Phase 2 is extended by one week. Step 2b runs at the start of phase 3, because the lot B engagement metrics depend on it. The columns for step 2b already exist in `raw.events`, so no DDL change is needed.

## Consequences

- Gate 2 has one skipped check (C12, no email without consent) until step 2b.
- The lot B metrics for email and mobile engagement cannot be built before step 2b.
- A staging model must treat empty strings as NULL. The loader already does: an empty unquoted CSV field becomes NULL.
- `truth_*` tables must never be read by marts or by the agent role.
- Status and channel reference tables are in `raw` for now. They can move to dbt seeds in phase 3.
