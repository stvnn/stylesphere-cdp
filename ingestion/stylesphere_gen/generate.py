"""Orchestration: truth first, then source copies, then noise."""

from __future__ import annotations

from .catalog import build_categories, build_products, build_stores
from .commerce import build_orders
from .config import Config
from .consents import build_consents
from .events import build_events
from .noise import NoiseEngine
from .people import build_people, make_faker
from .sources import build_source_records, render_rows, truth_identity_rows
from .support import build_tickets
from .util import sub_rng

REF_STATUS = [
    ("delivered", "order", "Delivered"), ("shipped", "order", "Shipped"),
    ("completed", "order", "Completed in store"), ("cancelled", "order", "Cancelled"),
    ("open", "ticket", "Open"), ("pending", "ticket", "Pending"), ("closed", "ticket", "Closed"),
    ("opt_in", "consent", "Opted in"), ("opt_out", "consent", "Opted out"),
]
REF_CHANNEL = [
    ("web", "Web store"), ("store", "Physical shop"), ("email", "Email"), ("sms", "SMS"),
]


def generate(cfg: Config) -> tuple[dict[str, list[dict]], dict]:
    seed = cfg.seed
    fake = make_faker(seed)
    people = build_people(cfg, sub_rng(seed, "people"), fake)

    stores = build_stores(fake)
    categories = build_categories()
    product_rows, products = build_products(sub_rng(seed, "catalog"), cfg.gen)

    recs = build_source_records(cfg, sub_rng(seed, "sources"), people)
    noise = NoiseEngine(sub_rng(seed, "noise"), cfg.noise)
    customers = render_rows(recs, noise)
    web_emails = {r["web_customer_id"]: r["email"] for r in customers["web_customers"]}

    orders, lines, metas = build_orders(cfg, sub_rng(seed, "orders"), people, recs, products)
    tickets = build_tickets(cfg, sub_rng(seed, "support"), people, recs, metas)
    consents = build_consents(cfg, sub_rng(seed, "consents"), people, recs)
    events = build_events(cfg, sub_rng(seed, "events"), people, recs, web_emails)

    truth_person = [
        {
            "person_id": p.person_id,
            "first_name": p.first_name,
            "last_name": p.last_name,
            "email": p.email,
            "phone_e164": p.phone_e164,
            "city": p.city,
            "engagement_level": p.engagement,
            "source_pattern": p.pattern,
            "email_consent": p.email_consent,
            "sms_consent": p.sms_consent,
        }
        for p in people
    ]
    tables = {
        **customers,
        "support_tickets": tickets,
        "stores": stores,
        "categories": categories,
        "products": product_rows,
        "orders": orders,
        "order_lines": lines,
        "consents": consents,
        "events": events,
        "ref_status": [
            {"status_code": c, "entity": e, "status_label": l} for c, e, l in REF_STATUS
        ],
        "ref_channel": [{"channel_code": c, "channel_label": l} for c, l in REF_CHANNEL],
        "truth_identity": truth_identity_rows(recs),
        "truth_person": truth_person,
    }
    return tables, noise.report()
