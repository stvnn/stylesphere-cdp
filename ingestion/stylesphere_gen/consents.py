"""Consent log for web and POS customers. Support contacts get no marketing consent."""

from __future__ import annotations

import random
from datetime import datetime, time, timedelta

from .config import Config
from .people import Person
from .sources import SrcRec
from .util import iso_ts

CHANNELS = ("email", "sms")


def build_consents(
    cfg: Config, rng: random.Random, people: list[Person], recs: list[SrcRec]
) -> list[dict]:
    cc = cfg.gen["consent"]
    end_dt = datetime.combine(cfg.end_date, time(23, 59, 59))
    wish = {
        p.person_id: {"email": rng.random() < cc["email_wish"], "sms": rng.random() < cc["sms_wish"]}
        for p in people
    }
    rows: list[dict] = []
    final: dict[tuple[str, str], list[bool]] = {}
    for r in sorted((x for x in recs if x.source in ("web", "pos")), key=lambda x: (x.source, x.source_id)):
        for ch in CHANNELS:
            status_in = wish[r.person.person_id][ch]
            if rng.random() < cc["divergence_rate"]:
                status_in = not status_in
            first_ts = min(r.created + timedelta(days=rng.randint(0, 3), seconds=rng.randrange(3600)), end_dt)
            latest_in = status_in
            if status_in:
                rows.append((r, ch, "opt_in", first_ts))
                if rng.random() < cc["withdrawal_rate"]:
                    later = first_ts + timedelta(days=rng.randint(30, 400))
                    if later < end_dt:
                        rows.append((r, ch, "opt_out", later))
                        latest_in = False
            else:
                rows.append((r, ch, "opt_out", first_ts))
            final.setdefault((r.person.person_id, ch), []).append(latest_in)

    for p in people:
        for ch in CHANNELS:
            flags = final.get((p.person_id, ch), [])
            setattr(p, f"{ch}_consent", bool(flags) and all(flags))

    rows.sort(key=lambda x: (x[0].source, x[0].source_id, x[1], x[3]))
    return [
        {
            "consent_id": f"CS{i:08d}",
            "source": r.source,
            "source_customer_id": r.source_id,
            "channel": ch,
            "status": status,
            "status_date": iso_ts(ts),
        }
        for i, (r, ch, status, ts) in enumerate(rows, start=1)
    ]
