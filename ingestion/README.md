# Synthetic data generator (phase 2)

Generates three customer sources with different identifiers, orders, support tickets, consents and web events for the fictional retailer StyleSphere. Every source row keeps a pointer to the true person in a ground truth table. Names come from Faker. Nothing here is real data.

Same seed, same files, byte for byte.

## Run it (Windows PowerShell, from the repository root)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phase2/setup.ps1
powershell -ExecutionPolicy Bypass -File scripts/phase2/generate.ps1 -DataProfile ci
powershell -ExecutionPolicy Bypass -File scripts/phase2/load.ps1 -DataProfile ci
powershell -ExecutionPolicy Bypass -File scripts/phase2/verify.ps1 -DataProfile ci -Db
```

All commands are listed in [`docs/data/phase2-commands.md`](../docs/data/phase2-commands.md).

## Volume profiles

| Profile | People (ground truth) | Use |
|---|---|---|
| `ci` | 500 | Fast CI run, generated in the pipeline, not versioned |
| `dev` | 5 000 | Working profile |
| `bench` | 10 000 | Identity performance benchmark in phase 3 |

Output goes to `data/out/<profile>/`, one CSV per table, UTF-8, comma separator, dates in ISO 8601, `manifest.json` (row counts and SHA-256 per file) and `noise_report.json`. The folder is ignored by Git.

## What is generated

| Table | Content |
|---|---|
| `raw.web_customers` | Web accounts. Identifiers: email, cookie |
| `raw.pos_customers` | Shop loyalty cards. Identifiers: full name, phone |
| `raw.support_contacts` | Support contacts. Identifiers: email, phone |
| `raw.support_tickets` | Tickets with optional order number and nullable CSAT score |
| `raw.stores`, `raw.categories`, `raw.products` | Reference data. Store `S00` is the online store |
| `raw.orders`, `raw.order_lines` | Orders point to a source customer id, never to the person |
| `raw.consents` | Consent log per source customer and channel (email, SMS) |
| `raw.events` | Segment-style `identify`, `page`, `track` (web only in this step) |
| `raw.ref_status`, `raw.ref_channel` | Small reference tables |
| `raw.truth_identity`, `raw.truth_person` | Ground truth |

Column names and types are declared in [`stylesphere_gen/schema.py`](stylesphere_gen/schema.py) and rendered to [`sql/raw_schema.sql`](sql/raw_schema.sql). Types are never inferred from a CSV file. A NULL is an empty unquoted CSV field.

## Identity graph

- Web and POS share no identifier. Web has no phone, POS has no email.
- Support has email and phone, so it links web (by email) to POS (by phone).
- Pattern shares are set in `config/generation.yml`. Every pattern appears at least once: people in three sources, in two, in one.
- Some people are in web and POS without any support contact. Nothing can link them except an approximate name comparison.
- Duplicates: 5% of (person, source) pairs get a second row in the same source. The second row is flagged `is_duplicate` in `truth_identity` and points to the first with `duplicate_of`.

## Noise

Noise is applied after the ground truth, on each source copy. Rates are in [`config/noise.yml`](config/noise.yml) and the measured rates are written to `noise_report.json`.

| Noise | Fields | Rate |
|---|---|---|
| Mixed case | name, email | 20% |
| Extra spaces | name, email, phone | 10% |
| One-character typo (Levenshtein distance 1) | name, email local part | 5% |
| Wrong domain: missing dot or swapped letters | email | 2% |
| Empty value | phone 10%, email 5% | |
| Phone format | phone | 5 formats, equal shares |

Phone formats: `+41 79 123 45 67`, `0791234567`, `0041791234567`, `079-123-45-67`, `(079) 123 45 67`.

Mail domains end in `.example`, a reserved top-level domain, so no generated address can belong to a real mailbox.

## Ground truth

| Table | Content |
|---|---|
| `raw.truth_identity` | `person_id`, `source`, `source_id`, `is_duplicate`, `duplicate_of` for every source row |
| `raw.truth_person` | Clean first name, last name, email, phone (E.164), city, latent `engagement_level` (low, medium, high), `source_pattern`, effective consent |

The latent engagement level drives the number of orders and web events per person. Phase 3 can measure whether the RFM and engagement segments recover it.

Effective consent is true only when every web and POS record of the person has `opt_in` as its latest status for that channel. A person with no web or POS record has no marketing consent.

Marts must never read `truth_*` tables. They exist to score identity resolution.

## Checks (gate 2)

`stylesphere-gen gate` generates each profile twice, compares row counts and file hashes, then runs the checks C01 to C13 on the CSV files. With `--load <profile>` it also loads that profile with `COPY` and runs D01 and D02 on the `raw` tables.

C12 (no email to a customer without email consent) is skipped until email events exist (step 2b). A skipped check is not a pass.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q ingestion
```

## Step 2b (not in this delivery)

Email events (sent, opened, clicked) with the consent test, mobile events (`device_type`, `identify` linking a `device_id`) and `utm_source`. The columns already exist in `raw.events`, so step 2b adds data without changing the DDL.
