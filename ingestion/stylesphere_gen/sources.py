"""Customer rows of the three sources, with injected duplicates and noise."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from .config import Config
from .noise import NoiseEngine
from .people import Person
from .util import iso_date, iso_ts

ID_PREFIX = {"web": "W", "pos": "K", "support": "C"}
STORE_BY_CITY = {
    "Genève": "S01", "Lausanne": "S02", "Zürich": "S03", "Bern": "S04",
    "Basel": "S05", "Fribourg": "S06", "Neuchâtel": "S07", "Lugano": "S08",
}


@dataclass
class SrcRec:
    person: Person
    source: str
    is_duplicate: bool
    source_id: str = ""
    duplicate_of: str = ""
    created: datetime | None = None
    cookie_id: str = ""
    store_id: str = ""


def build_source_records(cfg: Config, rng: random.Random, people: list[Person]) -> list[SrcRec]:
    rate = float(cfg.gen["duplicates"]["rate"])
    end = datetime.combine(cfg.end_date, datetime.min.time())
    recs: list[SrcRec] = []
    for p in people:
        for src in p.sources:
            recs.append(SrcRec(p, src, False))
            if rng.random() < rate:
                recs.append(SrcRec(p, src, True))
    rng.shuffle(recs)  # ids must not reveal person order

    counters = {"web": 0, "pos": 0, "support": 0}
    for r in recs:
        counters[r.source] += 1
        r.source_id = f"{ID_PREFIX[r.source]}{counters[r.source]:07d}"
    originals = {(r.person.person_id, r.source): r for r in recs if not r.is_duplicate}
    stores = sorted(set(STORE_BY_CITY.values()))
    for r in sorted(recs, key=lambda x: x.is_duplicate):  # originals first, then duplicates
        base = r.person.first_seen
        if r.source == "pos":
            base += timedelta(days=rng.randrange(0, 31))
        if r.is_duplicate:
            orig = originals[(r.person.person_id, r.source)]
            r.duplicate_of = orig.source_id
            base = orig.created + timedelta(days=rng.randrange(30, 300))
        r.created = min(base, end - timedelta(hours=1))
        r.cookie_id = "ck_" + "".join(rng.choice("0123456789abcdef") for _ in range(16))
        r.store_id = STORE_BY_CITY.get(r.person.city) or rng.choice(stores)
        if r.is_duplicate and r.source == "pos" and rng.random() < 0.5:
            r.store_id = rng.choice(stores)
    return recs


def render_rows(recs: list[SrcRec], noise: NoiseEngine) -> dict[str, list[dict]]:
    web, pos, sup = [], [], []
    for r in recs:
        p = r.person
        if r.source == "web":
            web.append(
                {
                    "web_customer_id": r.source_id,
                    "first_name": noise.name(p.first_name),
                    "last_name": noise.name(p.last_name),
                    "email": noise.email(p.email),
                    "cookie_id": r.cookie_id,
                    "city": p.city,
                    "created_at": iso_ts(r.created),
                }
            )
        elif r.source == "pos":
            pos.append(
                {
                    "pos_customer_id": r.source_id,
                    "store_id": r.store_id,
                    "full_name": noise.name(f"{p.first_name} {p.last_name}"),
                    "phone": noise.phone(p.phone_e164),
                    "city": p.city,
                    "loyalty_card_date": iso_date(r.created.date()),
                }
            )
        else:
            sup.append(
                {
                    "contact_id": r.source_id,
                    "first_name": noise.name(p.first_name),
                    "last_name": noise.name(p.last_name),
                    "email": noise.email(p.email),
                    "phone": noise.phone(p.phone_e164),
                }
            )
    return {"web_customers": web, "pos_customers": pos, "support_contacts": sup}


def truth_identity_rows(recs: list[SrcRec]) -> list[dict]:
    return [
        {
            "person_id": r.person.person_id,
            "source": r.source,
            "source_id": r.source_id,
            "is_duplicate": r.is_duplicate,
            "duplicate_of": r.duplicate_of or None,
        }
        for r in sorted(recs, key=lambda x: (x.source, x.source_id))
    ]
