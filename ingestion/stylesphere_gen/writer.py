"""CSV output: one file per table, UTF-8, comma, ISO 8601, header row.

NULL is an empty unquoted field. COPY reads it back with NULL ''.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from . import __version__
from .config import Config
from .schema import TABLES


def _cell(v) -> str:
    if v is None:
        return ""
    if v is True:
        return "true"
    if v is False:
        return "false"
    return str(v)


def write_all(cfg: Config, tables: dict[str, list[dict]], noise_report: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_tables: dict[str, dict] = {}
    for t in TABLES:
        path = out_dir / f"{t.name}.csv"
        cols = t.column_names
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(cols)
            for row in tables[t.name]:
                w.writerow([_cell(row.get(c)) for c in cols])
        manifest_tables[t.name] = {
            "rows": len(tables[t.name]),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    manifest = {
        "generator_version": __version__,
        "profile": cfg.profile,
        "seed": cfg.seed,
        "customers": cfg.customers,
        "config_sha256": cfg.hashes,
        "tables": manifest_tables,
    }
    (out_dir / "noise_report.json").write_text(
        json.dumps(noise_report, indent=2, sort_keys=True), encoding="utf-8"
    )
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
    )
    return manifest
