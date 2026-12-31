"""Orders and order lines. Orders point to a source customer id, never to the person."""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from .catalog import CATEGORIES, Product
from .config import Config
from .people import Person
from .sources import SrcRec
from .util import iso_date, iso_ts, money, poisson, random_ts

WEB_PAYMENTS = (["card", "twint", "paypal", "invoice"], [55, 25, 15, 5])
POS_PAYMENTS = (["card", "twint", "cash"], [60, 25, 15])


@dataclass
class OrderMeta:
    order_number: str
    person_id: str
    channel: str
    ts: datetime
    delay_days: int | None  # actual minus estimated, None when not delivered
    est: object
    actual: object


def build_orders(
    cfg: Config,
    rng: random.Random,
    people: list[Person],
    recs: list[SrcRec],
    products: list[Product],
) -> tuple[list[dict], list[dict], list[OrderMeta]]:
    gen = cfg.gen
    og = gen["orders"]
    end_dt = datetime.combine(cfg.end_date, time(23, 59, 59))
    years = cfg.days / 365.0
    by_cat: dict[str, list[Product]] = defaultdict(list)
    for pr in products:
        by_cat[pr.category].append(pr)

    web_by: dict[str, list[SrcRec]] = defaultdict(list)
    pos_by: dict[str, list[SrcRec]] = defaultdict(list)
    for r in recs:
        if r.source == "web":
            web_by[r.person.person_id].append(r)
        elif r.source == "pos":
            pos_by[r.person.person_id].append(r)
    for d in (web_by, pos_by):
        for k in d:
            d[k].sort(key=lambda x: x.source_id)

    delay_vals = og["delivery_delay_days"]["values"]
    delay_w = og["delivery_delay_days"]["weights"]
    max_items = int(og["max_items_per_order"])
    item_w = [8, 4, 2, 1][:max_items]

    drafts: list[dict] = []
    for p in people:
        wr, pr = web_by.get(p.person_id, []), pos_by.get(p.person_id, [])
        if not wr and not pr:
            continue
        n = poisson(rng, gen["engagement"]["orders_per_year"][p.engagement] * years)
        for _ in range(n):
            if wr and pr:
                channel = "web" if rng.random() < og["web_share_when_both"] else "pos"
            else:
                channel = "web" if wr else "pos"
            rec = rng.choice(wr if channel == "web" else pr)
            ts = random_ts(rng, rec.created, end_dt)
            k = rng.choices(range(1, max_items + 1), item_w)[0]
            lines = []
            for _i in range(k):
                if rng.random() < og["favorite_category_share"]:
                    cat = rng.choice(p.fav_categories)
                else:
                    cat = rng.choice(CATEGORIES)
                prod = rng.choice(by_cat[cat])
                on_promo = prod.promo_cents is not None and rng.random() < og["promo_sale_rate"]
                sold = prod.promo_cents if on_promo else prod.normal_cents
                qty = 2 if rng.random() < 0.10 else 1
                lines.append((prod, qty, sold, on_promo))
            drafts.append({"person": p, "channel": channel, "rec": rec, "ts": ts, "lines": lines})

    drafts.sort(key=lambda d: (d["ts"], d["rec"].source_id, d["person"].person_id))
    orders: list[dict] = []
    order_lines: list[dict] = []
    metas: list[OrderMeta] = []
    line_n = 0
    for i, d in enumerate(drafts, start=1):
        ts, channel, rec = d["ts"], d["channel"], d["rec"]
        order_id = f"O{i:08d}"
        number = f"ORD-{ts.year}-{i:06d}"
        total_c = sum(sold * qty for _p, qty, sold, _o in d["lines"])
        items = sum(qty for _p, qty, _s, _o in d["lines"])
        est = actual = None
        delay = None
        if channel == "web":
            methods = (["home_delivery", "click_and_collect"], [70, 30])
            delivery_method = rng.choices(*methods)[0]
            pay = rng.choices(*WEB_PAYMENTS)[0]
            est = ts.date() + timedelta(days=rng.randint(2, 5))
            if rng.random() < og["cancel_rate"]:
                status = "cancelled"
            else:
                delay = rng.choices(delay_vals, delay_w)[0]
                actual_d = est + timedelta(days=delay)
                if actual_d > cfg.end_date:
                    status, delay = "shipped", None
                else:
                    status, actual = "delivered", actual_d
            store_id = "S00"
        else:
            delivery_method = "in_store"
            pay = rng.choices(*POS_PAYMENTS)[0]
            status = "completed"
            store_id = rec.store_id
        orders.append(
            {
                "order_id": order_id,
                "order_number": number,
                "customer_source": channel,
                "customer_source_id": rec.source_id,
                "order_ts": iso_ts(ts),
                "sales_channel": "web" if channel == "web" else "store",
                "store_id": store_id,
                "payment_method": pay,
                "status": status,
                "estimated_delivery_date": iso_date(est) if est else None,
                "actual_delivery_date": iso_date(actual) if actual else None,
                "items_count": items,
                "order_total": money(total_c),
                "currency": "CHF",
            }
        )
        for prod, qty, sold, on_promo in d["lines"]:
            line_n += 1
            order_lines.append(
                {
                    "order_line_id": f"L{line_n:09d}",
                    "order_id": order_id,
                    "product_id": prod.product_id,
                    "quantity": qty,
                    "delivery_method": delivery_method,
                    "list_price": money(prod.normal_cents),
                    "sold_price": money(sold),
                    "line_total": money(sold * qty),
                    "is_on_promotion": on_promo,
                }
            )
        metas.append(OrderMeta(number, d["person"].person_id, channel, ts, delay, est, actual))
    return orders, order_lines, metas
