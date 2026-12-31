"""Load the CSV files into the typed `raw` tables with COPY (role: writer)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import psycopg

from .schema import TABLES


def _read_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def connection_params(env_file: Path | None = None) -> dict:
    """Read WAREHOUSE_* from the environment, then from .env. Writer role only."""
    dotenv = _read_dotenv(env_file or Path(".env"))

    def get(key: str, default: str | None = None) -> str | None:
        return os.environ.get(key) or dotenv.get(key) or default

    password = get("WAREHOUSE_WRITER_PASSWORD")
    if not password:
        raise SystemExit("WAREHOUSE_WRITER_PASSWORD is not set (environment or .env).")
    return {
        "host": get("WAREHOUSE_HOST", "localhost"),
        "port": int(get("WAREHOUSE_PORT", "5433")),
        "dbname": get("WAREHOUSE_DB", "stylesphere"),
        "user": get("WAREHOUSE_WRITER_USER", "stylesphere_writer"),
        "password": password,
    }


def connect(env_file: Path | None = None):
    return psycopg.connect(**connection_params(env_file))


def apply_ddl(conn, ddl_path: Path) -> None:
    with conn.cursor() as cur:
        cur.execute(ddl_path.read_text(encoding="utf-8"))
    conn.commit()


def load_all(conn, out_dir: Path) -> dict[str, int]:
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    loaded: dict[str, int] = {}
    with conn.cursor() as cur:
        for t in TABLES:
            cols = ", ".join(t.column_names)
            sql = f"COPY raw.{t.name} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')"
            with (out_dir / f"{t.name}.csv").open("rb") as fh, cur.copy(sql) as copy:
                while chunk := fh.read(1 << 20):
                    copy.write(chunk)
            cur.execute(f"select count(*) from raw.{t.name}")
            n = cur.fetchone()[0]
            expected = manifest["tables"][t.name]["rows"]
            if n != expected:
                conn.rollback()
                raise SystemExit(f"Row count mismatch for raw.{t.name}: loaded {n}, CSV has {expected}")
            loaded[t.name] = n
    conn.commit()
    return loaded
