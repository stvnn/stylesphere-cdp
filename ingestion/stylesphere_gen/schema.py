"""Raw schema v2: single source of truth for table names, columns and types.

The DDL file `ingestion/sql/raw_schema.sql` is rendered from this module.
A test fails when the file and this module disagree. Column types are declared
here, never inferred from a CSV file.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[tuple[str, str], ...]
    pk: tuple[str, ...]
    comment: str

    @property
    def column_names(self) -> list[str]:
        return [c for c, _ in self.columns]


TABLES: tuple[Table, ...] = (
    Table(
        "web_customers",
        (
            ("web_customer_id", "text"),
            ("first_name", "text"),
            ("last_name", "text"),
            ("email", "text"),
            ("cookie_id", "text"),
            ("city", "text"),
            ("created_at", "timestamptz"),
        ),
        ("web_customer_id",),
        "Web store accounts. Identifiers: email, cookie_id.",
    ),
    Table(
        "pos_customers",
        (
            ("pos_customer_id", "text"),
            ("store_id", "text"),
            ("full_name", "text"),
            ("phone", "text"),
            ("city", "text"),
            ("loyalty_card_date", "date"),
        ),
        ("pos_customer_id",),
        "Shop loyalty cards. Identifiers: full_name, phone.",
    ),
    Table(
        "support_contacts",
        (
            ("contact_id", "text"),
            ("first_name", "text"),
            ("last_name", "text"),
            ("email", "text"),
            ("phone", "text"),
        ),
        ("contact_id",),
        "Support contacts. Identifiers: email, phone. Bridge between web and POS.",
    ),
    Table(
        "support_tickets",
        (
            ("ticket_id", "text"),
            ("contact_id", "text"),
            ("order_number", "text"),
            ("created_at", "timestamptz"),
            ("subject", "text"),
            ("status", "text"),
            ("csat_score", "smallint"),
        ),
        ("ticket_id",),
        "Support tickets. order_number is optional. csat_score is nullable (1 to 5).",
    ),
    Table(
        "stores",
        (
            ("store_id", "text"),
            ("store_name", "text"),
            ("store_type", "text"),
            ("address_line1", "text"),
            ("address_line2", "text"),
            ("city", "text"),
            ("canton", "text"),
            ("postal_code", "text"),
            ("country", "text"),
        ),
        ("store_id",),
        "Shops plus one online store (S00).",
    ),
    Table(
        "categories",
        (
            ("category_id", "text"),
            ("category", "text"),
            ("subcategory", "text"),
            ("subsubcategory", "text"),
        ),
        ("category_id",),
        "Flat category reference, three levels.",
    ),
    Table(
        "products",
        (
            ("product_id", "text"),
            ("sku", "text"),
            ("product_name", "text"),
            ("product_type", "text"),
            ("normal_price", "numeric(10,2)"),
            ("promo_price", "numeric(10,2)"),
            ("color", "text"),
            ("category", "text"),
            ("subcategory", "text"),
            ("subsubcategory", "text"),
        ),
        ("product_id",),
        "Product catalog, categories flattened.",
    ),
    Table(
        "orders",
        (
            ("order_id", "text"),
            ("order_number", "text"),
            ("customer_source", "text"),
            ("customer_source_id", "text"),
            ("order_ts", "timestamptz"),
            ("sales_channel", "text"),
            ("store_id", "text"),
            ("payment_method", "text"),
            ("status", "text"),
            ("estimated_delivery_date", "date"),
            ("actual_delivery_date", "date"),
            ("items_count", "integer"),
            ("order_total", "numeric(12,2)"),
            ("currency", "text"),
        ),
        ("order_id",),
        "Orders. Point to a source customer id, never to the unified person.",
    ),
    Table(
        "order_lines",
        (
            ("order_line_id", "text"),
            ("order_id", "text"),
            ("product_id", "text"),
            ("quantity", "integer"),
            ("delivery_method", "text"),
            ("list_price", "numeric(10,2)"),
            ("sold_price", "numeric(10,2)"),
            ("line_total", "numeric(12,2)"),
            ("is_on_promotion", "boolean"),
        ),
        ("order_line_id",),
        "Order lines.",
    ),
    Table(
        "consents",
        (
            ("consent_id", "text"),
            ("source", "text"),
            ("source_customer_id", "text"),
            ("channel", "text"),
            ("status", "text"),
            ("status_date", "timestamptz"),
        ),
        ("consent_id",),
        "Consent log per source customer and channel. Latest row per pair is the current status.",
    ),
    Table(
        "events",
        (
            ("event_id", "text"),
            ("event_type", "text"),
            ("event_name", "text"),
            ("event_ts", "timestamptz"),
            ("anonymous_id", "text"),
            ("user_id", "text"),
            ("device_type", "text"),
            ("device_id", "text"),
            ("utm_source", "text"),
            ("category", "text"),
            ("page_name", "text"),
            ("campaign_id", "text"),
            ("message_id", "text"),
            ("email", "text"),
        ),
        ("event_id",),
        "Segment-style events: page, track, identify. Email and mobile columns are filled in step 2b.",
    ),
    Table(
        "ref_status",
        (("status_code", "text"), ("entity", "text"), ("status_label", "text")),
        ("entity", "status_code"),
        "Status reference. May move to dbt seeds in phase 3.",
    ),
    Table(
        "ref_channel",
        (("channel_code", "text"), ("channel_label", "text")),
        ("channel_code",),
        "Channel reference. May move to dbt seeds in phase 3.",
    ),
    Table(
        "truth_identity",
        (
            ("person_id", "text"),
            ("source", "text"),
            ("source_id", "text"),
            ("is_duplicate", "boolean"),
            ("duplicate_of", "text"),
        ),
        ("source", "source_id"),
        "Ground truth: true person of every source row. Never used by marts.",
    ),
    Table(
        "truth_person",
        (
            ("person_id", "text"),
            ("first_name", "text"),
            ("last_name", "text"),
            ("email", "text"),
            ("phone_e164", "text"),
            ("city", "text"),
            ("engagement_level", "text"),
            ("source_pattern", "text"),
            ("email_consent", "boolean"),
            ("sms_consent", "boolean"),
        ),
        ("person_id",),
        "Ground truth: clean person attributes, latent engagement level, effective consent.",
    ),
)

BY_NAME = {t.name: t for t in TABLES}


def render_ddl() -> str:
    lines = [
        "-- Raw schema v2 for StyleSphere CDP. Generated from ingestion/stylesphere_gen/schema.py.",
        "-- Do not edit by hand: run `stylesphere-gen ddl` and commit the result.",
        "-- The schema `raw` exists already (created by infra/warehouse/init/01-init.sh, owned by the writer role).",
        "-- Tables are dropped and recreated: raw data is regenerated, never edited.",
        "",
    ]
    for t in TABLES:
        cols = [f"  {c} {typ}" for c, typ in t.columns]
        cols.append(f"  PRIMARY KEY ({', '.join(t.pk)})")
        lines.append(f"DROP TABLE IF EXISTS raw.{t.name};")
        lines.append(f"CREATE TABLE raw.{t.name} (")
        lines.append(",\n".join(cols))
        lines.append(");")
        lines.append(f"COMMENT ON TABLE raw.{t.name} IS '{t.comment}';")
        lines.append("")
    return "\n".join(lines)
