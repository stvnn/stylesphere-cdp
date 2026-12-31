from collections import defaultdict
from datetime import date


def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    return sxy / (sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) ** 0.5


def test_csat_follows_delivery_delay(small):
    _, t, _ = small
    orders = {o["order_number"]: o for o in t["orders"]}
    xs, ys = [], []
    for tk in t["support_tickets"]:
        o = orders.get(tk["order_number"])
        if tk["csat_score"] and o and o["actual_delivery_date"]:
            d = (date.fromisoformat(o["actual_delivery_date"]) - date.fromisoformat(o["estimated_delivery_date"])).days
            xs.append(max(d, 0))
            ys.append(tk["csat_score"])
    assert len(xs) >= 15 and corr(xs, ys) < -0.3


def test_csat_range_and_nullable(small):
    _, t, _ = small
    scores = [r["csat_score"] for r in t["support_tickets"]]
    assert any(s is None for s in scores) and all(s is None or 1 <= s <= 5 for s in scores)


def test_every_customer_has_both_consent_channels(small):
    _, t, _ = small
    have = defaultdict(set)
    for c in t["consents"]:
        have[(c["source"], c["source_customer_id"])].add(c["channel"])
    for r in t["web_customers"]:
        assert have[("web", r["web_customer_id"])] == {"email", "sms"}
    for r in t["pos_customers"]:
        assert have[("pos", r["pos_customer_id"])] == {"email", "sms"}


def test_consent_withdrawals_keep_history(small):
    _, t, _ = small
    rows = defaultdict(list)
    for c in t["consents"]:
        rows[(c["source_customer_id"], c["channel"])].append(c)
    assert any(len(v) == 2 and v[0]["status"] == "opt_in" and v[1]["status"] == "opt_out" for v in rows.values())


def test_engagement_level_drives_volume(small):
    _, t, _ = small
    level = {r["person_id"]: r["engagement_level"] for r in t["truth_person"]}
    src = {(r["source"], r["source_id"]): r["person_id"] for r in t["truth_identity"]}
    n = defaultdict(int)
    for o in t["orders"]:
        n[level[src[(o["customer_source"], o["customer_source_id"])]]] += 1
    people = defaultdict(int)
    for lv in level.values():
        people[lv] += 1
    per = {k: n[k] / people[k] for k in people}
    assert per["low"] < per["medium"] < per["high"]


def test_events_shape(small):
    _, t, _ = small
    types = {e["event_type"] for e in t["events"]}
    assert types == {"identify", "page", "track"}
    assert all(e["device_type"] == "web" and e["device_id"] for e in t["events"])
    assert all(e["category"] for e in t["events"] if e["event_type"] == "track")
    assert not any(e["event_name"].startswith("Email ") for e in t["events"])  # step 2b


def test_stores_and_online_store(small):
    _, t, _ = small
    assert {s["store_type"] for s in t["stores"]} == {"online", "physical"}
    assert all(o["store_id"] == "S00" for o in t["orders"] if o["sales_channel"] == "web")
    assert all(o["store_id"] != "S00" for o in t["orders"] if o["sales_channel"] == "store")


def test_ddl_in_sync_with_schema():
    from stylesphere_gen.cli import DDL_PATH
    from stylesphere_gen.schema import render_ddl

    assert DDL_PATH.read_text(encoding="utf-8") == render_ddl()
