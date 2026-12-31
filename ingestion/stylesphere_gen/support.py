"""Support tickets. CSAT is explained by the gap between estimated and actual delivery."""

from __future__ import annotations

import random
from collections import defaultdict
from datetime import datetime, time, timedelta

from .commerce import OrderMeta
from .config import Config
from .people import Person
from .sources import SrcRec
from .util import iso_ts, poisson, random_ts

ORDER_SUBJECTS = ["product_quality", "return_request", "billing", "delivery_delay"]
OTHER_SUBJECTS = ["account", "other"]


def csat_for(rng: random.Random, sup: dict, meta: OrderMeta | None) -> int:
    if meta is not None and meta.delay_days is not None:
        mean = sup["csat_base"] - sup["csat_slope"] * max(meta.delay_days, 0)
        value = rng.gauss(mean, sup["csat_noise"])
    else:
        value = rng.gauss(4.0, 0.9)
    return max(1, min(5, int(round(value))))


def build_tickets(
    cfg: Config,
    rng: random.Random,
    people: list[Person],
    recs: list[SrcRec],
    metas: list[OrderMeta],
) -> list[dict]:
    sup = cfg.gen["support"]
    end_dt = datetime.combine(cfg.end_date, time(23, 59, 59))
    contacts: dict[str, list[SrcRec]] = defaultdict(list)
    for r in recs:
        if r.source == "support":
            contacts[r.person.person_id].append(r)
    metas_by: dict[str, list[OrderMeta]] = defaultdict(list)
    for m in metas:
        metas_by[m.person_id].append(m)

    drafts: list[dict] = []
    for p in people:
        cs = sorted(contacts.get(p.person_id, []), key=lambda x: x.source_id)
        if not cs:
            continue
        mine = metas_by.get(p.person_id, [])
        mine_drafts: list[tuple[OrderMeta | None, str]] = []
        for m in mine:
            if m.channel == "web" and m.delay_days is not None and m.delay_days >= 2:
                if rng.random() < sup["delay_ticket_rate"]:
                    mine_drafts.append((m, "delivery_delay"))
        for _ in range(poisson(rng, sup["extra_tickets_mean"])):
            if mine and rng.random() < sup["order_related_share"]:
                mine_drafts.append((rng.choice(mine), rng.choice(ORDER_SUBJECTS[:3])))
            else:
                mine_drafts.append((None, rng.choice(OTHER_SUBJECTS)))
        if not mine_drafts:
            mine_drafts.append((None, rng.choice(OTHER_SUBJECTS)))
        for meta, subject in mine_drafts:
            if meta is not None:
                anchor = datetime.combine(meta.actual, time(9)) if meta.actual else meta.ts
                created = anchor + timedelta(days=rng.randint(0, 10), seconds=rng.randrange(36000))
            else:
                created = random_ts(rng, p.first_seen, end_dt)
            created = min(created, end_dt)
            status = rng.choices(["closed", "pending", "open"], [70, 15, 15])[0]
            score = None
            if status == "closed" and rng.random() < sup["csat_answer_rate"]:
                score = csat_for(rng, sup, meta)
            drafts.append(
                {
                    "contact": rng.choice(cs).source_id,
                    "order_number": meta.order_number if meta else None,
                    "created": created,
                    "subject": subject,
                    "status": status,
                    "csat": score,
                }
            )
    drafts.sort(key=lambda d: (d["created"], d["contact"]))
    return [
        {
            "ticket_id": f"T{i:07d}",
            "contact_id": d["contact"],
            "order_number": d["order_number"],
            "created_at": iso_ts(d["created"]),
            "subject": d["subject"],
            "status": d["status"],
            "csat_score": d["csat"],
        }
        for i, d in enumerate(drafts, start=1)
    ]
