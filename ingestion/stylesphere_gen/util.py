"""Small helpers: seeded random streams, formatting, text normalisation."""

from __future__ import annotations

import math
import random
import re
import unicodedata
from datetime import date, datetime, timedelta


def sub_rng(seed: int, name: str) -> random.Random:
    """One independent, reproducible random stream per generation step."""
    return random.Random(f"{seed}:{name}")


def poisson(rng: random.Random, lam: float) -> int:
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def ascii_slug(text: str) -> str:
    base = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", base.lower())


def iso_ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def iso_date(d: date) -> str:
    return d.isoformat()


def cents(value: float) -> int:
    return int(round(value * 100))


def money(c: int) -> str:
    return f"{c // 100}.{c % 100:02d}"


def random_ts(rng: random.Random, start: datetime, end: datetime) -> datetime:
    span = int((end - start).total_seconds())
    if span <= 0:
        return start
    return start + timedelta(seconds=rng.randrange(span))


def split_phone(e164: str) -> str:
    """'+41791234567' -> '791234567' (9 national digits)."""
    return e164[3:]
