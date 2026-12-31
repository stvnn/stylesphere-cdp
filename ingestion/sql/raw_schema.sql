-- Raw schema v2 for StyleSphere CDP. Generated from ingestion/stylesphere_gen/schema.py.
-- Do not edit by hand: run `stylesphere-gen ddl` and commit the result.
-- The schema `raw` exists already (created by infra/warehouse/init/01-init.sh, owned by the writer role).
-- Tables are dropped and recreated: raw data is regenerated, never edited.

DROP TABLE IF EXISTS raw.web_customers;
CREATE TABLE raw.web_customers (
  web_customer_id text,
  first_name text,
  last_name text,
  email text,
  cookie_id text,
  city text,
  created_at timestamptz,
  PRIMARY KEY (web_customer_id)
);
COMMENT ON TABLE raw.web_customers IS 'Web store accounts. Identifiers: email, cookie_id.';

DROP TABLE IF EXISTS raw.pos_customers;
CREATE TABLE raw.pos_customers (
  pos_customer_id text,
  store_id text,
  full_name text,
  phone text,
  city text,
  loyalty_card_date date,
  PRIMARY KEY (pos_customer_id)
);
COMMENT ON TABLE raw.pos_customers IS 'Shop loyalty cards. Identifiers: full_name, phone.';

DROP TABLE IF EXISTS raw.support_contacts;
CREATE TABLE raw.support_contacts (
  contact_id text,
  first_name text,
  last_name text,
  email text,
  phone text,
  PRIMARY KEY (contact_id)
);
COMMENT ON TABLE raw.support_contacts IS 'Support contacts. Identifiers: email, phone. Bridge between web and POS.';

DROP TABLE IF EXISTS raw.support_tickets;
CREATE TABLE raw.support_tickets (
  ticket_id text,
  contact_id text,
  order_number text,
  created_at timestamptz,
  subject text,
  status text,
  csat_score smallint,
  PRIMARY KEY (ticket_id)
);
COMMENT ON TABLE raw.support_tickets IS 'Support tickets. order_number is optional. csat_score is nullable (1 to 5).';

DROP TABLE IF EXISTS raw.stores;
CREATE TABLE raw.stores (
  store_id text,
  store_name text,
  store_type text,
  address_line1 text,
  address_line2 text,
  city text,
  canton text,
  postal_code text,
  country text,
  PRIMARY KEY (store_id)
);
COMMENT ON TABLE raw.stores IS 'Shops plus one online store (S00).';

DROP TABLE IF EXISTS raw.categories;
CREATE TABLE raw.categories (
  category_id text,
  category text,
  subcategory text,
  subsubcategory text,
  PRIMARY KEY (category_id)
);
COMMENT ON TABLE raw.categories IS 'Flat category reference, three levels.';

DROP TABLE IF EXISTS raw.products;
CREATE TABLE raw.products (
  product_id text,
  sku text,
  product_name text,
  product_type text,
  normal_price numeric(10,2),
  promo_price numeric(10,2),
  color text,
  category text,
  subcategory text,
  subsubcategory text,
  PRIMARY KEY (product_id)
);
COMMENT ON TABLE raw.products IS 'Product catalog, categories flattened.';

DROP TABLE IF EXISTS raw.orders;
CREATE TABLE raw.orders (
  order_id text,
  order_number text,
  customer_source text,
  customer_source_id text,
  order_ts timestamptz,
  sales_channel text,
  store_id text,
  payment_method text,
  status text,
  estimated_delivery_date date,
  actual_delivery_date date,
  items_count integer,
  order_total numeric(12,2),
  currency text,
  PRIMARY KEY (order_id)
);
COMMENT ON TABLE raw.orders IS 'Orders. Point to a source customer id, never to the unified person.';

DROP TABLE IF EXISTS raw.order_lines;
CREATE TABLE raw.order_lines (
  order_line_id text,
  order_id text,
  product_id text,
  quantity integer,
  delivery_method text,
  list_price numeric(10,2),
  sold_price numeric(10,2),
  line_total numeric(12,2),
  is_on_promotion boolean,
  PRIMARY KEY (order_line_id)
);
COMMENT ON TABLE raw.order_lines IS 'Order lines.';

DROP TABLE IF EXISTS raw.consents;
CREATE TABLE raw.consents (
  consent_id text,
  source text,
  source_customer_id text,
  channel text,
  status text,
  status_date timestamptz,
  PRIMARY KEY (consent_id)
);
COMMENT ON TABLE raw.consents IS 'Consent log per source customer and channel. Latest row per pair is the current status.';

DROP TABLE IF EXISTS raw.events;
CREATE TABLE raw.events (
  event_id text,
  event_type text,
  event_name text,
  event_ts timestamptz,
  anonymous_id text,
  user_id text,
  device_type text,
  device_id text,
  utm_source text,
  category text,
  page_name text,
  campaign_id text,
  message_id text,
  email text,
  PRIMARY KEY (event_id)
);
COMMENT ON TABLE raw.events IS 'Segment-style events: page, track, identify. Email and mobile columns are filled in step 2b.';

DROP TABLE IF EXISTS raw.ref_status;
CREATE TABLE raw.ref_status (
  status_code text,
  entity text,
  status_label text,
  PRIMARY KEY (entity, status_code)
);
COMMENT ON TABLE raw.ref_status IS 'Status reference. May move to dbt seeds in phase 3.';

DROP TABLE IF EXISTS raw.ref_channel;
CREATE TABLE raw.ref_channel (
  channel_code text,
  channel_label text,
  PRIMARY KEY (channel_code)
);
COMMENT ON TABLE raw.ref_channel IS 'Channel reference. May move to dbt seeds in phase 3.';

DROP TABLE IF EXISTS raw.truth_identity;
CREATE TABLE raw.truth_identity (
  person_id text,
  source text,
  source_id text,
  is_duplicate boolean,
  duplicate_of text,
  PRIMARY KEY (source, source_id)
);
COMMENT ON TABLE raw.truth_identity IS 'Ground truth: true person of every source row. Never used by marts.';

DROP TABLE IF EXISTS raw.truth_person;
CREATE TABLE raw.truth_person (
  person_id text,
  first_name text,
  last_name text,
  email text,
  phone_e164 text,
  city text,
  engagement_level text,
  source_pattern text,
  email_consent boolean,
  sms_consent boolean,
  PRIMARY KEY (person_id)
);
COMMENT ON TABLE raw.truth_person IS 'Ground truth: clean person attributes, latent engagement level, effective consent.';
