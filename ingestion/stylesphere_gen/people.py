"""True people (ground truth). Names come from Faker only."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from faker import Faker

from .catalog import CATEGORIES, CITIES, city_label
from .config import Config
from .util import ascii_slug

PATTERNS = {
    "web_only": ("web",),
    "pos_only": ("pos",),
    "web_pos": ("web", "pos"),
    "web_support": ("web", "support"),
    "pos_support": ("pos", "support"),
    "support_only": ("support",),
    "all_three": ("web", "pos", "support"),
}


@dataclass
class Person:
    person_id: str
    first_name: str
    last_name: str
    email: str
    phone_e164: str
    city: str
    engagement: str
    pattern: str
    first_seen: datetime
    fav_categories: list[str]
    sources: tuple[str, ...] = ()
    email_consent: bool = False
    sms_consent: bool = False
    # filled during generation
    extra: dict = field(default_factory=dict)


def make_faker(seed: int) -> Faker:
    fake = Faker(["fr_CH", "de_CH"])
    fake.seed_instance(seed)
    return fake


def _quota(n: int, shares: dict[str, float]) -> list[str]:
    """Exact pattern counts for n people. Every pattern appears at least once when n >= 10."""
    counts = {k: int(n * v) for k, v in shares.items()}
    if n >= len(shares) * 2:
        for k in counts:
            counts[k] = max(counts[k], 1)
    keys = sorted(shares, key=lambda k: -shares[k])
    i = 0
    while sum(counts.values()) < n:
        counts[keys[i % len(keys)]] += 1
        i += 1
    while sum(counts.values()) > n:
        k = keys[i % len(keys)]
        if counts[k] > 1:
            counts[k] -= 1
        i += 1
    out: list[str] = []
    for k in sorted(counts):
        out += [k] * counts[k]
    return out


def build_people(cfg: Config, rng: random.Random, fake: Faker) -> list[Person]:
    n = cfg.customers
    gen = cfg.gen
    patterns = _quota(n, gen["source_patterns"])
    rng.shuffle(patterns)

    levels = gen["engagement"]["levels"]
    level_names = sorted(levels)
    level_w = [levels[k] for k in level_names]
    city_names = [c[0] for c in CITIES]
    city_w = [c[3] for c in CITIES]

    period_start = datetime.combine(cfg.end_date, datetime.min.time()) - timedelta(days=cfg.days)
    first_seen_span = max(cfg.days - 30, 1)

    used_emails: set[str] = set()
    used_phones: set[str] = set()
    people: list[Person] = []
    for i in range(1, n + 1):
        first, last = fake.first_name(), fake.last_name()
        base = f"{ascii_slug(first)}.{ascii_slug(last)}"
        local, k = base, 1
        domain = rng.choice(gen["email_domains"])
        while f"{local}@{domain}" in used_emails:
            k += 1
            local = f"{base}{k}"
        email = f"{local}@{domain}"
        used_emails.add(email)
        while True:
            phone = "+41" + "79" + "".join(rng.choice("0123456789") for _ in range(7))
            if phone not in used_phones:
                used_phones.add(phone)
                break
        pattern = patterns[i - 1]
        fav = rng.sample(CATEGORIES, 2)
        people.append(
            Person(
                person_id=f"P{i:06d}",
                first_name=first,
                last_name=last,
                email=email,
                phone_e164=phone,
                city=city_label(rng.choices(city_names, city_w)[0]),
                engagement=rng.choices(level_names, level_w)[0],
                pattern=pattern,
                first_seen=period_start + timedelta(days=rng.randrange(first_seen_span), seconds=rng.randrange(86400)),
                fav_categories=fav,
                sources=PATTERNS[pattern],
            )
        )
    return people
