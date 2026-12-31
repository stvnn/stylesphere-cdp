from collections import Counter, defaultdict


def test_no_orphans(small):
    _, t, _ = small
    web = {r["web_customer_id"] for r in t["web_customers"]}
    pos = {r["pos_customer_id"] for r in t["pos_customers"]}
    stores = {r["store_id"] for r in t["stores"]}
    products = {r["product_id"] for r in t["products"]}
    orders = {r["order_id"] for r in t["orders"]}
    for o in t["orders"]:
        assert o["customer_source_id"] in (web if o["customer_source"] == "web" else pos)
        assert o["store_id"] in stores
    assert all(line["product_id"] in products and line["order_id"] in orders for line in t["order_lines"])


def test_order_totals(small):
    _, t, _ = small
    total = defaultdict(float)
    qty = Counter()
    for line in t["order_lines"]:
        total[line["order_id"]] += float(line["line_total"])
        qty[line["order_id"]] += line["quantity"]
    for o in t["orders"]:
        assert round(total[o["order_id"]], 2) == float(o["order_total"])
        assert qty[o["order_id"]] == o["items_count"]


def test_source_patterns_and_bridge(small):
    _, t, _ = small
    srcs = defaultdict(set)
    for r in t["truth_identity"]:
        srcs[r["person_id"]].add(r["source"])
    sizes = Counter(len(v) for v in srcs.values())
    assert sizes[1] >= 1 and sizes[2] >= 1 and sizes[3] >= 1
    # web and POS never share an identifier: web has no phone column, POS has no email column
    assert "phone" not in t["web_customers"][0] and "email" not in t["pos_customers"][0]


def test_duplicates_are_in_ground_truth(small):
    _, t, _ = small
    by_id = {(r["source"], r["source_id"]): r for r in t["truth_identity"]}
    dups = [r for r in t["truth_identity"] if r["is_duplicate"]]
    assert dups
    for r in dups:
        assert by_id[(r["source"], r["duplicate_of"])]["person_id"] == r["person_id"]


def test_ids_do_not_reveal_person_order(small):
    _, t, _ = small
    ids = [r["person_id"] for r in sorted(t["truth_identity"], key=lambda r: r["source_id"]) if r["source"] == "web"]
    assert ids != sorted(ids)


def test_support_bridges_web_and_pos(small):
    """Some people are in web, POS and support: they link only through the support contact."""
    _, t, _ = small
    srcs = defaultdict(set)
    for r in t["truth_identity"]:
        srcs[r["person_id"]].add(r["source"])
    assert any(v == {"web", "pos", "support"} for v in srcs.values())
