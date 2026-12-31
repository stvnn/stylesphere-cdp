<p align="center">
  <img src="docs/assets/banner.png" alt="StyleSphere CDP: a composable customer data platform for a fictional fashion retailer" width="100%">
</p>

<p align="center">
  <a href="https://github.com/stvnn/stylesphere-cdp/actions/workflows/ci.yml"><img src="https://github.com/stvnn/stylesphere-cdp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/license-MIT-2DD4BF" alt="License MIT">
  <img src="https://img.shields.io/badge/data-100%25%20synthetic-818CF8" alt="Synthetic data only">
  <img src="https://img.shields.io/badge/status-work%20in%20progress-F472B6" alt="Work in progress">
</p>

**StyleSphere** is a fictional B2C fashion retailer with a web store and physical shops. This repository builds a composable customer data platform (CDP) around its CRM, in public, with open source tools: a Postgres warehouse, dbt for transformation and identity, and Twenty as the CRM that receives the results. B2C only. All data is synthetic. No evidence, no progress.

## Why this project

- **Reproducible.** A third party can run it locally with Docker, without a vendor license.
- **Measured.** Identity resolution will be scored against a ground truth table (precision and recall). Claims in this repository come with a number or a link.
- **Comparable.** The same data model is later mirrored in a Salesforce Developer Edition org (Data 360, Agentforce), to compare the two approaches on the same questions.

## Architecture

Solid lines exist today. Dashed lines are planned in later phases.

```mermaid
flowchart LR
  subgraph local["Docker, local machine only (127.0.0.1)"]
    subgraph wh["Warehouse: Postgres 16, port 5433"]
      raw["raw"] --> staging["staging"] --> core["core"] --> marts["marts"]
    end
    subgraph tw["Twenty CRM, port 3000"]
      server["server"]
      worker["worker"]
      tdb[("db")]
      redis[("redis")]
      server --> tdb
      server --> redis
      worker --> tdb
      worker --> redis
    end
  end
  gen["Python generator<br/>(phase 2)"] -.->|"CSV, COPY, role writer"| raw
  dbt["dbt<br/>(phase 3)"] -.->|"role writer"| wh
  rev["Reverse ETL, Python<br/>(phase 4)"] -.->|"scores only, REST"| server
  marts -.-> rev
  pbi["Power BI<br/>(phase 4)"] -.->|"role reader"| marts
  agent["MCP server and Claude agent<br/>(phase 5)"] -.->|"role reader"| marts
```

Two Postgres roles on the warehouse. The **writer** owns the four schemas and is used by the generator and dbt. The **reader** can only select from `marts` and is used by Power BI and the agent.

## Status

| Phase | Content | Status |
|---|---|---|
| 0 | Repository, CI, secrets hygiene | ✅ Gate 0 passed |
| 1 | Docker: Postgres warehouse and Twenty CRM, REST API collection | ✅ Gate 1 passed |
| 2 | Synthetic data with ground truth, loaded into `raw` | ✅ Gate 2 passed with reservations |
| 3 | dbt models, identity resolution, marts, tests | ⏭️ Next |
| 4 | Reverse ETL to the CRM, Power BI report | ⬜ Planned |
| 5 | Salesforce org mirror, MCP server and AI agent | ⬜ Planned |

## Proof, not promises

| Gate | What was checked | Evidence |
|---|---|---|
| 0 | Public repository, MIT license, CI green, no `.env` file tracked, secret scanning and push protection on | [CI run](https://github.com/stvnn/stylesphere-cdp/actions/runs/46707134786) |
| 1 | Reader role cannot insert or read `raw`. Twenty REST call returns 200 with an API key and 403 without. Bruno collection: 4 requests, 5 tests passed | [CI run](https://github.com/stvnn/stylesphere-cdp/actions/runs/46707134786) |
| 2 | Same seed gives the same row counts and file hashes on three profiles (500, 5,000 and 10,000 people). 12 to 14 checks passed, 0 failed, 1 skipped (email consent test, step 2b). Rows loaded into `raw` equal the CSV rows, 0 orphan rows in SQL. CI runs the 500-person profile on every pull request | [Pull request #3](https://github.com/stvnn/stylesphere-cdp/pull/3), [CI run](https://github.com/stvnn/stylesphere-cdp/actions/runs/52942212586) |

Gate 2 reservations: email events, mobile device and `utm_source` are moved to step 2b, at the start of phase 3. The 5,000 and 10,000-person results come from a local run on Windows, reported in the pull request.

## What phase 2 generates

The generator produces three customer sources with **different identifiers** for the same person, then degrades them with realistic noise. A ground truth table keeps the real identity of every row.

| Source | Identifiers | Table |
|---|---|---|
| Web store | email, cookie | `raw.web_customers` |
| Shops (POS) | full name, phone | `raw.pos_customers` |
| Support | email, phone | `raw.support_contacts` |

- **Noise:** mixed case, extra spaces, one-character typos, five phone formats, empty fields. Rates live in a versioned config file.
- **Link between sources:** web and POS share no identifier. Support bridges them, so some people only match through a chain or a fuzzy name comparison.
- **Ground truth:** `raw.truth_identity` links every source row to its real person and flags injected duplicates. `raw.truth_person` holds the clean record and a latent engagement level (low, medium, high).
- **Also generated:** orders, order lines, products, stores, consents, support tickets and web events in Segment format (identify, page, track).
- **Coming in step 2b:** email events with a consent test, mobile device and `utm_source`. The columns exist in `raw.events` and are empty for now.
- **Planned marts:** spend, RFM buckets, observed customer lifetime value, category affinity, engagement scores, satisfaction.

## Closest Salesforce Data 360 equivalents

Working assumption, to be checked against the Salesforce documentation in phase 5.

| Composable layer here | Closest Data 360 concept |
|---|---|
| `raw` loads from CSV and events | Data streams, Ingestion API |
| `staging` and `core` models | Mapping of data lake objects to data model objects |
| SQL identity rules | Identity resolution |
| Loyalty score in `marts` | Calculated insights |
| SQL segments | Segments |
| Reverse ETL to Twenty | Activations, data actions |
| Claude agent over MCP | Agentforce agent |

## Decisions and rejected alternatives

| Topic | Chosen | Rejected or deferred, and why |
|---|---|---|
| Event collection | Python generator now, Jitsu as an optional later step | Snowplow: Limited Use License since 2024. RudderStack server: Elastic License 2.0, not OSI approved |
| Identity | SQL rules with `pg_trgm` and `levenshtein`, scored against ground truth | Splink kept for an optional comparison |
| Data exchange | CSV, loaded with `COPY` into typed `raw` tables | Parquet only for exports to Power BI or DuckDB |
| CRM | Twenty, self-hosted | Official Compose file is downloaded by a script, not committed (AGPL) |

Architecture decision records live in [`docs/decisions/`](docs/decisions/).

## Quick start (phase 1)

Requirements: Docker Desktop. Commands below are for Windows PowerShell, from the repository root.

**1. Warehouse**

```powershell
Copy-Item .env.example .env
# fill the values in .env, then:
docker compose --env-file .env -f infra/warehouse/docker-compose.yml up -d
docker compose --env-file .env -f infra/warehouse/docker-compose.yml ps
```

**2. Twenty CRM**

```powershell
powershell -ExecutionPolicy Bypass -File infra/twenty/fetch-twenty.ps1
# edit infra/twenty/.env: TAG, PG_DATABASE_PASSWORD, ENCRYPTION_KEY, SERVER_URL
docker compose --env-file infra/twenty/.env -f infra/twenty/docker-compose.yml -f infra/twenty/docker-compose.override.yml up -d
curl.exe -s -o NUL -w "%{http_code}" http://localhost:3000/healthz
```

- Set `PG_DATABASE_PASSWORD` yourself: Twenty falls back to `postgres` when it is empty.
- The first start can take several minutes. If the server is reported unhealthy, run the same `up -d` again once it is healthy so the worker starts.
- Twenty is bound to `127.0.0.1` by the override file.

**3. REST collection**

Create an API key in Twenty (Settings, Developers, API). It is shown once. Then run the [Bruno](https://www.usebruno.com/) collection in `api/twenty/`.

## Quick start (phase 2)

Requirements: Python 3.10 or newer. Loading data into the warehouse also needs the phase 1 warehouse running. Commands are for Windows PowerShell, from the repository root.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phase2/setup.ps1
powershell -ExecutionPolicy Bypass -File scripts/phase2/generate.ps1 -DataProfile ci
powershell -ExecutionPolicy Bypass -File scripts/phase2/verify.ps1 -DataProfile ci
```

Generated files go to `data/out/`, which Git ignores. To load a profile into the warehouse and run the full gate, see [`docs/data/phase2-commands.md`](docs/data/phase2-commands.md).

A 10-minute start for a third party is the last gate of the project. It is not there yet.

## Repository layout

| Path | Content |
|---|---|
| `infra/warehouse/` | Postgres warehouse: Docker Compose and init script |
| `infra/twenty/` | Twenty CRM: override file and fetch script |
| `api/twenty/` | Bruno collection for the Twenty REST API |
| `ingestion/` | Synthetic data generator (phase 2) |
| `dbt/` | dbt project (phase 3) |
| `reverse_etl/` | Scripts that push aggregates to the CRM (phase 4) |
| `bi/` | Power BI project (phase 4) |
| `agents/` | AI agent code (phase 5) |
| `docs/` | Roadmap, decisions, assets |

## Rules

- No real personal data. Synthetic data only.
- No secret in Git. Copy `.env.example` to `.env` and fill it locally.
- The CRM receives aggregates and scores only, never raw click history.
- AI agents receive pseudonymized data only.
- Customers without consent are excluded from every activation.

## License

[MIT](LICENSE)
