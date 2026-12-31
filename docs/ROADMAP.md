# Roadmap

Legend: V = verified, P = probable, H = proposal, NV = not verified.

Pace: about 4 hours per week for the project until the Agentforce exam, then about 8 hours per week. Exam date to be fixed (mid-December to early January). Windows is the working system.

| Phase | Period | Deliverable | Gate (short) | Status |
|---|---|---|---|---|
| 0 | 24 Nov | Repository, CI, secrets hygiene | CI green, no tracked `.env` | Pass (2026-11-24) |
| 1 | 24 Nov to 7 Dec | Docker: Postgres warehouse and Twenty, REST collection | Services healthy, API 200, read-only role cannot write | Pass (2026-11-25). Salesforce Developer Edition org still to create |
| 2 | 8 to 28 Dec | Synthetic data with ground truth in `raw` | Same seed gives same counts, 0 orphan rows, noise rates measured | Pass with reservations (2026-12-31). Email events, consent test, mobile and utm_source move to step 2b |
| 2b | Start of phase 3 | Email events with consent test, mobile events, `utm_source` | Consent test passes, lot B inputs available | Not started |
| 3 | After the exam, 3 weeks | dbt: staging, identity, core, marts, base governance | `dbt build` 0 failures, precision and recall measured | Not started |
| 4 | 2 weeks | Reverse ETL to Twenty, Power BI report, erasure scenario | Second run changes 0 records, field contract test passes | Not started |
| 5 | 3 weeks | Salesforce org mirror, Agentforce agent, MCP server, costs | Agent evaluation scored, agent role cannot read `core` | Not started |
| 6 | 1 week, optional | One extension: Jitsu, Splink, Dagster or extended governance | One measured comparison | Not started |

Project pause from 22 Dec to 4 Jan is partly used by phase 2 (one extra week). Estimated end: end of March without phase 6, early April with it [H].

Stop rule: if a phase takes more than 1.5 times its planned duration, the scope is reduced, never the gate. Cut order for data: `utm_source`, mobile, email, lot B. Never lot A, noise on identifiers, or the ground truth.

## Gate protocol

1. Run the gate commands.
2. Keep the outputs, without secrets.
3. Review them as Pass, Pass with reservations, or Fail, with the cause.
4. Update the status column.

## Gate 2 checklist

Run `scripts/phase2/gate2.ps1`. Evidence goes to `data/out/gate2-evidence.txt`. Check ids refer to `ingestion/stylesphere_gen/verify.py`.

- Same seed, same row counts and file hashes on two runs, for ci, dev and bench (printed by `gate`)
- 0 order without customer, 0 order line without product, orders linked to a store (C03)
- Duplicates injected at 5% and identified in the ground truth (C06)
- Three sources, each in its own raw table, with its own identifiers. At least one person in three sources, one in two, one in one (C05)
- Noise from a versioned config file. Measured rates close to the parameters (C07, C08)
- Orders, lines and products complete. Totals add up (C04)
- Stores table loaded, orders linked to a store (C03)
- Segment-style events with category, device and `device_id` (C11)
- CSAT linked to the delay between estimated and actual delivery (C10)
- At least one consent status per web and POS customer (C09)
- One CSV per table, UTF-8, ISO 8601 dates. `COPY` into raw succeeds and row counts equal the CSV files (D01)
- No tracked data file larger than 500 KB (C13)
- Names from Faker only
- Mapping to Salesforce bundles with gaps: `docs/data/salesforce-mapping.md`
- ADR 0005 written
- Deferred to step 2b: no email sent without email consent (C12), `utm_source`, mobile events, email events

## Phase 3 to 5 gates (summary)

- Phase 3: staging rules tested, identity precision and recall against the ground truth before and after cleaning, benchmark all pairs against blocking on `bench`, audit table, lot A and lot B models with grain, definition and test, classification tags with a failing test when personal data reaches `marts`, consent history, glossary, processing register and light impact assessment, image and dependency scan in CI.
- Phase 4: idempotent reverse ETL, field contract test, no customer without consent, batches of at most 60 records, Power BI on the read-only role with at least 3 visuals, "forget a customer" scenario with counts per layer and a short recording.
- Phase 5: three objects loaded into Salesforce by Python, Agentforce agent with at least 3 subagents, Testing Center evaluation, read-only MCP server over pseudonymized marts, separate Postgres role for the agent, measured cost per resolved question.

## Final gate

A third person can run the project in 10 minutes from the README. A 3 minute demo video exists. One post per phase is published.
