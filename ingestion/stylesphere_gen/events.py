"""Web events in Segment style: identify, page, track.

Step 2 scope: web only. The columns for email and mobile events (device_type mobile,
utm_source, campaign_id, message_id, email on Email events) exist in the schema and stay empty
until step 2b, so no DDL change is needed then.
"""

from __future__ import annotations

import hashlib
import random
from collections import defaultdict
from datetime import datetime, time, timedelta

from .catalog import CATEGORIES
from .config import Config
from .people import Person
from .sources import SrcRec
from .util import iso_ts, poisson, random_ts

PAGES = (["Home", "Category", "Product", "Cart", "Checkout"], [25, 30, 30, 10, 5])
TRACKS = ["Category Viewed", "Product Viewed"]


def device_id(cookie: str) -> str:
    return "dv_" + hashlib.sha1(cookie.encode()).hexdigest()[:12]


def _event(ts, etype, name, cookie, user_id, category=None, page=None, email=None) -> dict:
    return {
        "event_ts": ts,
        "event_type": etype,
        "event_name": name,
        "anonymous_id": cookie,
        "user_id": user_id,
        "device_type": "web",
        "device_id": device_id(cookie),
        "utm_source": None,
        "category": category,
        "page_name": page,
        "campaign_id": None,
        "message_id": None,
        "email": email,
    }


def build_events(
    cfg: Config,
    rng: random.Random,
    people: list[Person],
    recs: list[SrcRec],
    web_emails: dict[str, str | None],
) -> list[dict]:
    eg = cfg.gen["engagement"]
    fav_share = cfg.gen["orders"]["favorite_category_share"]
    end_dt = datetime.combine(cfg.end_date, time(23, 59, 59))
    start_dt = end_dt - timedelta(days=cfg.days)

    web_by: dict[str, list[SrcRec]] = defaultdict(list)
    for r in recs:
        if r.source == "web":
            web_by[r.person.person_id].append(r)

    def behaviour(person_cats: list[str] | None, ts, cookie, user_id) -> dict:
        def pick_cat() -> str:
            if person_cats and rng.random() < fav_share:
                return rng.choice(person_cats)
            return rng.choice(CATEGORIES)

        if rng.random() < 0.60:
            page = rng.choices(*PAGES)[0]
            cat = pick_cat() if page in ("Category", "Product") else None
            return _event(ts, "page", f"{page} Page", cookie, user_id, category=cat, page=page)
        name = rng.choice(TRACKS)
        return _event(ts, "track", name, cookie, user_id, category=pick_cat())

    out: list[dict] = []
    identified = 0
    for p in people:
        rows = sorted(web_by.get(p.person_id, []), key=lambda x: x.source_id)
        if not rows:
            continue
        for r in rows:
            out.append(
                _event(
                    r.created + timedelta(seconds=rng.randint(5, 120)), "identify", "identify",
                    r.cookie_id, r.source_id, email=web_emails.get(r.source_id),
                )
            )
        n = poisson(rng, eg["web_events_per_person"][p.engagement])
        identified += n
        for _ in range(n):
            r = rng.choice(rows)
            ts = random_ts(rng, p.first_seen, end_dt)
            uid = r.source_id if ts >= r.created else None
            out.append(behaviour(p.fav_categories, ts, r.cookie_id, uid))

    share = float(eg["anonymous_event_share"])
    n_anon = int(round(identified * share / (1 - share))) if identified else 0
    visitors = ["ck_" + "".join(rng.choice("0123456789abcdef") for _ in range(16)) for _ in range(max(n_anon // 6, 1))]
    for _ in range(n_anon):
        out.append(behaviour(None, random_ts(rng, start_dt, end_dt), rng.choice(visitors), None))

    out.sort(key=lambda e: (e["event_ts"], e["anonymous_id"], e["event_type"], e["event_name"]))
    for i, e in enumerate(out, start=1):
        e["event_id"] = f"E{i:010d}"
        e["event_ts"] = iso_ts(e["event_ts"])
    return out
