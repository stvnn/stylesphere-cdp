# Phase 2 commands (Windows PowerShell)

Run from the repository root. Python 3.10 or newer is required. The `-ExecutionPolicy Bypass` flag avoids the script policy block seen in phase 1.

## 1. Extract the zip over the repository

```powershell
git switch main
git pull
git switch -c feat/phase-2-synthetic-data
Expand-Archive -Path "$HOME\Downloads\stylesphere-phase2.zip" -DestinationPath . -Force
git status
```

The archive adds `ingestion/`, `scripts/phase2/`, `docs/data/`, `docs/decisions/0005-data-schema-v2.md`, and updates `docs/ROADMAP.md`, `.github/workflows/ci.yml` and `.gitignore`.

## 2. Install

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phase2/setup.ps1
```

## 3. Generate

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phase2/generate.ps1 -DataProfile ci
powershell -ExecutionPolicy Bypass -File scripts/phase2/generate.ps1 -DataProfile dev
powershell -ExecutionPolicy Bypass -File scripts/phase2/generate.ps1 -DataProfile bench
```

Optional: `-Seed 7` or `-Customers 2000` for an experiment.

## 4. Load into the warehouse

The warehouse must be running and `.env` must hold `WAREHOUSE_WRITER_PASSWORD`.

```powershell
docker compose --env-file .env -f infra/warehouse/docker-compose.yml up -d
docker compose --env-file .env -f infra/warehouse/docker-compose.yml ps
powershell -ExecutionPolicy Bypass -File scripts/phase2/load.ps1 -DataProfile dev
```

Loading drops and recreates the `raw` tables, then runs `COPY` and compares each row count with its CSV file.

## 5. Verify

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phase2/verify.ps1 -DataProfile dev -Db
```

## 6. Gate 2 evidence

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phase2/gate2.ps1 -Load dev
```

This runs the unit tests, checks the DDL, generates the three profiles twice, compares counts and hashes, runs the checks, loads the `dev` profile and checks it in SQL. The output is also saved to `data/out/gate2-evidence.txt`. Paste it without secrets to get the gate verdict.

## 7. Quick looks in the warehouse

Only the writer role can read `raw`. The reader role cannot, by design.

```powershell
docker exec -it stylesphere-warehouse psql -U stylesphere_writer -d stylesphere -c "select source, count(*), count(*) filter (where is_duplicate) as duplicates from raw.truth_identity group by source;"
docker exec -it stylesphere-warehouse psql -U stylesphere_writer -d stylesphere -c "select source_pattern, count(*) from raw.truth_person group by 1 order by 2 desc;"
```

## 8. Commit

```powershell
git add ingestion scripts/phase2 docs .github .gitignore
git status
git commit -m "feat: synthetic data generator with ground truth (phase 2)"
git push -u origin feat/phase-2-synthetic-data
```

Open a pull request and wait for both CI jobs (`repo-hygiene`, `ingestion`) to turn green. Do not commit anything under `data/`.
