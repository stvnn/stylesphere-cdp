"""Command line: generate, ddl, load, verify, gate."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from .config import load_config
from .generate import generate
from .schema import render_ddl
from .writer import write_all

DEFAULT_OUT = Path("data/out")
DDL_PATH = Path(__file__).resolve().parents[1] / "sql" / "raw_schema.sql"


def _generate(profile: str, seed, customers, out_dir: Path) -> dict:
    cfg = load_config(profile, seed=seed, customers=customers)
    t0 = time.time()
    tables, report = generate(cfg)
    manifest = write_all(cfg, tables, report, out_dir)
    manifest["_seconds"] = round(time.time() - t0, 1)
    return manifest


def cmd_generate(a) -> int:
    out = Path(a.out) if a.out else DEFAULT_OUT / a.profile
    if out.exists():
        shutil.rmtree(out)
    m = _generate(a.profile, a.seed, a.customers, out)
    print(f"Profile {m['profile']}, seed {m['seed']}, {m['customers']} people, written to {out} in {m['_seconds']} s")
    for name, info in m["tables"].items():
        print(f"  {name:18} {info['rows']:>9} rows")
    return 0


def cmd_ddl(a) -> int:
    ddl = render_ddl()
    if a.check:
        ok = DDL_PATH.read_text(encoding="utf-8") == ddl
        print("raw_schema.sql is in sync" if ok else "raw_schema.sql is OUT OF SYNC with schema.py")
        return 0 if ok else 1
    DDL_PATH.write_text(ddl, encoding="utf-8", newline="\n")
    print(f"Wrote {DDL_PATH}")
    return 0


def cmd_load(a) -> int:
    from .load import apply_ddl, connect, load_all

    out = Path(a.out) if a.out else DEFAULT_OUT / a.profile
    with connect(Path(a.env_file) if a.env_file else None) as conn:
        apply_ddl(conn, DDL_PATH)
        counts = load_all(conn, out)
    print("Loaded into raw (COPY, row counts equal the CSV files):")
    for k, v in counts.items():
        print(f"  raw.{k:18} {v:>9}")
    return 0


def cmd_verify(a) -> int:
    from .verify import print_results, run_csv_checks, run_db_checks

    out = Path(a.out) if a.out else DEFAULT_OUT / a.profile
    results = run_csv_checks(out, load_config(a.profile))
    if a.db:
        from .load import connect

        with connect(Path(a.env_file) if a.env_file else None) as conn:
            results += run_db_checks(out, conn)
    return 0 if print_results(results, f"Gate 2 checks, profile {a.profile}") else 1


def cmd_gate(a) -> int:
    from .verify import print_results, run_csv_checks, run_db_checks

    all_ok = True
    for profile in a.profiles.split(","):
        out = DEFAULT_OUT / profile
        if out.exists():
            shutil.rmtree(out)
        m1 = _generate(profile, a.seed, None, out)
        tmp = Path(tempfile.mkdtemp(prefix=f"gate2_{profile}_"))
        try:
            m2 = _generate(profile, a.seed, None, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        c1 = {k: v["rows"] for k, v in m1["tables"].items()}
        c2 = {k: v["rows"] for k, v in m2["tables"].items()}
        same_counts = c1 == c2
        same_files = {k: v["sha256"] for k, v in m1["tables"].items()} == {k: v["sha256"] for k, v in m2["tables"].items()}
        print(f"\n=== Profile {profile}: {m1['customers']} people, seed {m1['seed']}, {m1['_seconds']} s ===")
        print(f"Two runs, same seed: row counts {'equal' if same_counts else 'DIFFERENT'}, "
              f"file hashes {'identical' if same_files else 'DIFFERENT'}")
        print("Row counts: " + ", ".join(f"{k}={v}" for k, v in c1.items()))
        results = run_csv_checks(out, load_config(profile, seed=a.seed))
        if a.load == profile:
            from .load import apply_ddl, connect, load_all

            with connect(Path(a.env_file) if a.env_file else None) as conn:
                apply_ddl(conn, DDL_PATH)
                load_all(conn, out)
                results += run_db_checks(out, conn)
        ok = print_results(results, f"Gate 2 checks, profile {profile}")
        all_ok = all_ok and ok and same_counts and same_files
    print(f"\nGATE 2 overall: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="stylesphere-gen", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="Write one CSV per table")
    g.add_argument("--profile", default="ci")
    g.add_argument("--seed", type=int)
    g.add_argument("--customers", type=int, help="Override the profile size")
    g.add_argument("--out")
    g.set_defaults(fn=cmd_generate)

    d = sub.add_parser("ddl", help="Write or check sql/raw_schema.sql")
    d.add_argument("--check", action="store_true")
    d.set_defaults(fn=cmd_ddl)

    l = sub.add_parser("load", help="Apply the DDL and COPY the CSV files into raw")
    l.add_argument("--profile", default="ci")
    l.add_argument("--out")
    l.add_argument("--env-file")
    l.set_defaults(fn=cmd_load)

    v = sub.add_parser("verify", help="Run the gate 2 checks")
    v.add_argument("--profile", default="ci")
    v.add_argument("--out")
    v.add_argument("--db", action="store_true", help="Also check the loaded raw tables")
    v.add_argument("--env-file")
    v.set_defaults(fn=cmd_verify)

    t = sub.add_parser("gate", help="Generate twice per profile, compare, verify (and optionally load one profile)")
    t.add_argument("--profiles", default="ci,dev,bench")
    t.add_argument("--seed", type=int)
    t.add_argument("--load", help="Profile to load into the warehouse and check there")
    t.add_argument("--env-file")
    t.set_defaults(fn=cmd_gate)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
