"""Gate 2 checks. Run on the CSV files, and optionally on the loaded `raw` tables."""

from __future__ import annotations

import csv
import json
import math
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .config import Config, load_config
from .noise import PHONE_FORMATS, classify_phone
from .schema import TABLES

PASS, FAIL, SKIP = "PASS", "FAIL", "SKIP"


@dataclass
class Result:
    check_id: str
    label: str
    status: str
    detail: str


def read_table(out_dir: Path, name: str) -> list[dict]:
    with (out_dir / f"{name}.csv").open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def tol(p: float, n: int) -> float:
    """4 sigma of a binomial proportion, plus a small floor."""
    return 4 * math.sqrt(max(p * (1 - p), 1e-9) / max(n, 1)) + 0.002


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else 0.0


def run_csv_checks(out_dir: Path, cfg: Config | None = None) -> list[Result]:
    cfg = cfg or load_config("ci")
    dup_rate = float(cfg.gen["duplicates"]["rate"])
    empty_rates = cfg.noise["rules"]["empty"]["rates"]
    res: list[Result] = []
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    noise = json.loads((out_dir / "noise_report.json").read_text(encoding="utf-8"))
    data = {t.name: read_table(out_dir, t.name) for t in TABLES}

    # C01 files and counts
    bad = [n for n, m in manifest["tables"].items() if len(data[n]) != m["rows"]]
    empty = [n for n in ("web_customers", "pos_customers", "support_contacts", "orders", "order_lines",
                         "products", "stores", "consents", "events", "support_tickets") if not data[n]]
    res.append(Result("C01", "One CSV per table, row counts equal manifest, no empty core table",
                      PASS if not bad and not empty else FAIL,
                      f"{len(data)} tables, {sum(len(v) for v in data.values())} rows"
                      + (f"; mismatch {bad}" if bad else "") + (f"; empty {empty}" if empty else "")))

    # C02 primary keys unique
    dups = []
    for t in TABLES:
        keys = [tuple(r[c] for c in t.pk) for r in data[t.name]]
        if len(keys) != len(set(keys)):
            dups.append(t.name)
    res.append(Result("C02", "Primary keys unique in every table", PASS if not dups else FAIL,
                      "all unique" if not dups else f"duplicates in {dups}"))

    # C03 integrity
    web_ids = {r["web_customer_id"] for r in data["web_customers"]}
    pos_ids = {r["pos_customer_id"] for r in data["pos_customers"]}
    contact_ids = {r["contact_id"] for r in data["support_contacts"]}
    store_ids = {r["store_id"] for r in data["stores"]}
    product_ids = {r["product_id"] for r in data["products"]}
    order_ids = {r["order_id"] for r in data["orders"]}
    order_numbers = {r["order_number"] for r in data["orders"]}
    orphan = {
        "orders without customer": sum(
            1 for r in data["orders"]
            if r["customer_source_id"] not in (web_ids if r["customer_source"] == "web" else pos_ids)
        ),
        "order lines without product": sum(1 for r in data["order_lines"] if r["product_id"] not in product_ids),
        "order lines without order": sum(1 for r in data["order_lines"] if r["order_id"] not in order_ids),
        "orders without store": sum(1 for r in data["orders"] if r["store_id"] not in store_ids),
        "pos customers without store": sum(1 for r in data["pos_customers"] if r["store_id"] not in store_ids),
        "tickets without contact": sum(1 for r in data["support_tickets"] if r["contact_id"] not in contact_ids),
        "tickets with unknown order": sum(
            1 for r in data["support_tickets"] if r["order_number"] and r["order_number"] not in order_numbers
        ),
        "identified events with unknown user": sum(
            1 for r in data["events"] if r["user_id"] and r["user_id"] not in web_ids
        ),
        "consents without customer": sum(
            1 for r in data["consents"]
            if r["source_customer_id"] not in (web_ids if r["source"] == "web" else pos_ids)
        ),
    }
    res.append(Result("C03", "0 orphan rows (orders, lines, stores, tickets, events, consents)",
                      PASS if not any(orphan.values()) else FAIL,
                      "; ".join(f"{k}: {v}" for k, v in orphan.items())))

    # C04 arithmetic
    lines_by_order: dict[str, list[dict]] = defaultdict(list)
    for r in data["order_lines"]:
        lines_by_order[r["order_id"]].append(r)
    bad_total = bad_items = bad_line = 0
    for o in data["orders"]:
        ls = lines_by_order.get(o["order_id"], [])
        if round(sum(float(x["line_total"]) for x in ls), 2) != round(float(o["order_total"]), 2):
            bad_total += 1
        if sum(int(x["quantity"]) for x in ls) != int(o["items_count"]):
            bad_items += 1
    for x in data["order_lines"]:
        if round(float(x["sold_price"]) * int(x["quantity"]), 2) != round(float(x["line_total"]), 2):
            bad_line += 1
    res.append(Result("C04", "Order totals, item counts and line totals add up",
                      PASS if not (bad_total or bad_items or bad_line) else FAIL,
                      f"bad totals {bad_total}, bad item counts {bad_items}, bad lines {bad_line}"))

    # C05 source patterns
    ti = data["truth_identity"]
    per_person: dict[str, set[str]] = defaultdict(set)
    for r in ti:
        per_person[r["person_id"]].add(r["source"])
    n_src = Counter(len(v) for v in per_person.values())
    ok5 = all(n_src.get(k, 0) >= 1 for k in (1, 2, 3))
    only_web_pos = sum(1 for v in per_person.values() if v == {"web", "pos"})
    res.append(Result("C05", "At least one person in three sources, one in two, one in one",
                      PASS if ok5 else FAIL,
                      f"in 1 source: {n_src.get(1, 0)}, in 2: {n_src.get(2, 0)}, in 3: {n_src.get(3, 0)}; "
                      f"web and POS without support bridge: {only_web_pos}"))

    # C06 duplicates
    msgs, ok6 = [], True
    by_id = {(r["source"], r["source_id"]): r for r in ti}
    for src in ("web", "pos", "support"):
        rows = [r for r in ti if r["source"] == src]
        people = len({r["person_id"] for r in rows})
        dups_n = sum(1 for r in rows if r["is_duplicate"] == "true")
        rate = dups_n / people if people else 0
        within = abs(rate - dup_rate) <= tol(dup_rate, people)
        linked = all(
            by_id.get((src, r["duplicate_of"]), {}).get("person_id") == r["person_id"]
            for r in rows if r["is_duplicate"] == "true"
        )
        ok6 = ok6 and within and linked
        msgs.append(f"{src}: {dups_n}/{people} = {rate:.3f}")
    res.append(Result("C06", f"Injected duplicates close to {dup_rate:.0%} and identified in ground truth",
                      PASS if ok6 else FAIL, "; ".join(msgs)))

    # C07 noise engine rates against parameters
    bad7, n7 = [], 0
    for rule, per_field in noise.items():
        for fld, s in per_field.items():
            if rule == "phone_format":
                total = sum(v["applied"] for v in per_field.values())
                n, p, rate = total, s["target"], s["rate"]
            else:
                n, p, rate = s["eligible"], s["target"], s["rate"]
            if n < 30:
                continue
            n7 += 1
            if abs(rate - p) > tol(p, n):
                bad7.append(f"{rule}/{fld} {rate:.3f} vs {p:.3f}")
    res.append(Result("C07", "Measured noise rates close to configured rates (4 sigma)",
                      PASS if not bad7 else FAIL,
                      f"{n7} rates compared" + (f"; off: {bad7}" if bad7 else "")))

    # C08 observed in the files (independent of the engine counters)
    phones = [r["phone"] for r in data["pos_customers"]] + [r["phone"] for r in data["support_contacts"]]
    emails = [r["email"] for r in data["web_customers"]] + [r["email"] for r in data["support_contacts"]]
    ph_empty = sum(1 for p in phones if p == "") / len(phones)
    em_empty = sum(1 for e in emails if e == "") / len(emails)
    fmts = Counter(classify_phone(p) for p in phones if p != "")
    nph = sum(fmts.values())
    unknown = fmts.get(None, 0)
    share_bad = [f for f in PHONE_FORMATS if abs(fmts.get(f, 0) / nph - 1 / len(PHONE_FORMATS)) > tol(0.2, nph)]
    ok8 = (abs(ph_empty - empty_rates['phone']) <= tol(empty_rates['phone'], len(phones))
           and abs(em_empty - empty_rates['email']) <= tol(empty_rates['email'], len(emails))
           and unknown == 0 and not share_bad)
    res.append(Result("C08", "File check: empty phone and email rates, 5 phone formats in equal shares",
                      PASS if ok8 else FAIL,
                      f"empty phone {ph_empty:.3f}, empty email {em_empty:.3f}, "
                      + ", ".join(f"{f}={fmts.get(f, 0)}" for f in PHONE_FORMATS)
                      + f", unclassified {unknown}"))

    # C09 consents
    have = defaultdict(set)
    for r in data["consents"]:
        have[(r["source"], r["source_customer_id"])].add(r["channel"])
    missing = [(s, i) for s, ids in (("web", web_ids), ("pos", pos_ids)) for i in ids
               if have.get((s, i), set()) != {"email", "sms"}]
    badstatus = sum(1 for r in data["consents"] if r["status"] not in ("opt_in", "opt_out"))
    res.append(Result("C09", "Every web and POS customer has an email and an SMS consent status",
                      PASS if not missing and not badstatus else FAIL,
                      f"customers without both channels: {len(missing)}; invalid statuses: {badstatus}"))

    # C10 CSAT explained by delivery delay
    orders_by_num = {o["order_number"]: o for o in data["orders"]}
    xs, ys = [], []
    out_of_range = 0
    for t in data["support_tickets"]:
        if t["csat_score"]:
            if not 1 <= int(t["csat_score"]) <= 5:
                out_of_range += 1
            o = orders_by_num.get(t["order_number"]) if t["order_number"] else None
            if o and o["actual_delivery_date"] and o["estimated_delivery_date"]:
                d = (date.fromisoformat(o["actual_delivery_date"]) - date.fromisoformat(o["estimated_delivery_date"])).days
                xs.append(max(d, 0))
                ys.append(int(t["csat_score"]))
    if len(xs) >= 15:
        corr = pearson(xs, ys)
        res.append(Result("C10", "CSAT in 1..5 and negatively correlated with delivery delay (r <= -0.30)",
                          PASS if corr <= -0.30 and not out_of_range else FAIL,
                          f"r = {corr:.2f} on {len(xs)} tickets with a delivered order; out of range {out_of_range}"))
    else:
        res.append(Result("C10", "CSAT linked to delivery delay", SKIP, f"only {len(xs)} scored tickets with an order"))

    # C11 events
    types = Counter(e["event_type"] for e in data["events"])
    need_cat = [e for e in data["events"]
                if (e["event_type"] == "track") or (e["event_type"] == "page" and e["page_name"] in ("Category", "Product"))]
    no_cat = sum(1 for e in need_cat if not e["category"])
    devices = {e["device_type"] for e in data["events"]}
    ok11 = set(types) == {"identify", "page", "track"} and no_cat == 0 and devices <= {"web", "mobile"} \
        and all(e["device_id"] for e in data["events"])
    res.append(Result("C11", "Events: identify, page and track present, category set, device_type and device_id set",
                      PASS if ok11 else FAIL,
                      f"{dict(types)}; missing category {no_cat}; device types {sorted(devices)}"))

    # C12 email events: step 2b
    sent = [e for e in data["events"] if e["event_name"].startswith("Email ")]
    if not sent:
        res.append(Result("C12", "No email sent to a customer without email consent", SKIP,
                          "no email events yet (step 2b)"))
    else:
        res.append(Result("C12", "No email sent to a customer without email consent", FAIL,
                          "email events exist but the consent test is not implemented"))

    # C13 large tracked files
    res.append(_large_files_check())
    return res


def _large_files_check(limit: int = 500 * 1024) -> Result:
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
        files = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True, cwd=top).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        return Result("C13", "No tracked file larger than 500 KB", SKIP, "not inside a Git repository")
    big = []
    for f in files:
        p = Path(top) / f
        if p.is_file() and p.stat().st_size > limit:
            big.append(f)
    return Result("C13", "No tracked file larger than 500 KB", PASS if not big else FAIL,
                  f"{len(files)} tracked files checked" + (f"; too big: {big}" if big else ""))


def run_db_checks(out_dir: Path, conn) -> list[Result]:
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    res: list[Result] = []
    diffs = []
    with conn.cursor() as cur:
        for name, m in manifest["tables"].items():
            cur.execute(f"select count(*) from raw.{name}")
            n = cur.fetchone()[0]
            if n != m["rows"]:
                diffs.append(f"{name}: db {n} vs csv {m['rows']}")
        res.append(Result("D01", "Rows loaded in raw equal rows in the CSV files, for every table",
                          PASS if not diffs else FAIL,
                          f"{len(manifest['tables'])} tables compared" + (f"; {diffs}" if diffs else "")))
        queries = {
            "orders without customer": """select count(*) from raw.orders o
                where not exists (select 1 from raw.web_customers w where o.customer_source='web' and w.web_customer_id=o.customer_source_id)
                  and not exists (select 1 from raw.pos_customers p where o.customer_source='pos' and p.pos_customer_id=o.customer_source_id)""",
            "order lines without product": "select count(*) from raw.order_lines l left join raw.products p using (product_id) where p.product_id is null",
            "order lines without order": "select count(*) from raw.order_lines l left join raw.orders o using (order_id) where o.order_id is null",
            "orders without store": "select count(*) from raw.orders o left join raw.stores s using (store_id) where s.store_id is null",
            "tickets without contact": "select count(*) from raw.support_tickets t left join raw.support_contacts c using (contact_id) where c.contact_id is null",
        }
        counts = {}
        for label, q in queries.items():
            cur.execute(q)
            counts[label] = cur.fetchone()[0]
        res.append(Result("D02", "0 orphan rows in raw (SQL)", PASS if not any(counts.values()) else FAIL,
                          "; ".join(f"{k}: {v}" for k, v in counts.items())))
    return res


def print_results(results: list[Result], title: str) -> bool:
    print(f"\n{title}")
    print("-" * len(title))
    for r in results:
        print(f"[{r.status:4}] {r.check_id} {r.label}")
        print(f"       {r.detail}")
    n_pass = sum(r.status == PASS for r in results)
    n_fail = sum(r.status == FAIL for r in results)
    n_skip = sum(r.status == SKIP for r in results)
    ok = n_fail == 0
    print(f"\nResult: {'PASS' if ok else 'FAIL'} ({n_pass} passed, {n_fail} failed, {n_skip} skipped)")
    return ok
