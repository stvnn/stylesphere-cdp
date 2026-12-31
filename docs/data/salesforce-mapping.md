# Raw schema v2 to Salesforce Data 360: mapping and gaps

Date: 2026-12-01. Status: draft for phase 2, to be finished in phase 5.

Legend: V = verified in the Salesforce documentation listed under Sources. P = probable, the object exists but the field name was not read. H = proposal. NV = not verified.

## What was checked

- The Data 360 data model pages for Sales Order, Sales Order Product and Goods Product were read. The B2C Commerce starter data bundles were read at the level of bundle names and some field mappings.
- The "NTO" example used to design schema v2 was not available when this document was written. The mapping below uses the public data model, not that example. [NV for the example]
- Column names in `raw` are source-style names. The Data 360 names are the target of the mapping layer in phase 5, not of `raw`.

## Order and order line

| Our column | Closest Data 360 object and field | Status |
|---|---|---|
| `orders.order_id` | Sales Order, Sales Order ID (`ssot__Id__c`) | V |
| `orders.store_id` | Sales Order, Sales Store (`ssot__SalesStoreId__c`) | V |
| `orders.currency` | Sales Order, Currency Code (`ssot__CurrencyCode__c`) | V |
| `orders.sales_channel` | Sales Order, Sales Channel | P |
| `orders.customer_source_id` | Sales Order Customer or Bill To Account relation. The B2C Commerce bundle has a "Sales Order Customer" mapping | P |
| `orders.order_ts`, `status`, `payment_method`, `order_total`, delivery dates | Sales Order date, status and total fields | NV |
| `order_lines.order_line_id` | Sales Order Product, Sales Order Product ID (`ssot__Id__c`) | V |
| `order_lines.order_id` | Sales Order Product to Sales Order, many to one | V |
| `order_lines.product_id` | Sales Order Product, Product (`ssot__ProductId__c`), many to one to Goods Product | V |
| `order_lines.quantity` | Sales Order Product, Ordered Quantity (`ssot__OrderedQuantity__c`) | V |
| `order_lines.list_price` | Sales Order Product, List Price Amount (`ssot__ListPriceAmount__c`) | V |
| `order_lines.sold_price` | Sales Order Product, Unit Price Amount | P |
| `order_lines.line_total` | Total line amount, or a calculated field | NV |

## Product, category and store

| Our table | Closest Data 360 object | Status |
|---|---|---|
| `products` | Goods Product. The B2C Commerce bundle maps brand, long description, manufacturer, master product, valid from and valid to | V for the object, NV for each of our columns |
| `products.sku` | Product SKU (seen in the Bundle Product mapping) | P |
| `categories` | Product Category, Product Category Product (both have B2C Commerce mappings) | V for the objects |
| `products.category`, `subcategory`, `subsubcategory` | Flat copy of the category tree. Goods Product points to a primary Product Category | P |
| `stores` | Sales Store. The Sales Order points to it | V for the reference, NV for its fields |

## Customers, identity and others

| Our table | Closest Data 360 object | Status |
|---|---|---|
| `web_customers`, `pos_customers`, `support_contacts` | Individual, with Contact Point Email and Contact Point Phone. These objects appear in the Sales Order data model page | V that they exist, NV for fields |
| `truth_identity` | No equivalent. Specific to this project (scoring of identity resolution) | gap |
| Unified person (phase 3 `core.dim_customer`) | Unified Individual and the identity link object | NV |
| `events` (page, track) | Engagement objects. Product Browse Engagement and Shopping Cart Engagement are linked to Goods Product | V that they exist, NV for fields |
| `events` (email, step 2b) | Email engagement objects of the Marketing Cloud bundles | NV |
| `consents` | Consent objects of the Data 360 data model | NV |
| `support_tickets` | Case | NV |

## Gaps to carry into the architecture evaluation

1. `order_lines.is_on_promotion` has no field found. It stays a derived value (sold price below list price). [NV]
2. `orders.customer_source_id` points to a source record, not to a unified person. In Data 360 the link to the unified individual comes from identity resolution, as in our design.
3. `truth_identity` and `truth_person` have no counterpart. Scoring identity resolution against a ground truth is a project feature, not a platform feature.
4. Consent history (several rows per customer and channel) needs a check against the Data 360 consent model before phase 5. [NV]
5. CSAT has no obvious standard field. It would be a custom field on Case. [NV]

## Sources

- Sales Order data model: https://developer.salesforce.com/docs/platform/data-models/guide/sales-order.html
- Sales Order Product DMO: https://developer.salesforce.com/docs/data/data-cloud-ref/guide/c360dm-sales-order-product-dmo.html
- Sales Order DMO: https://developer.salesforce.com/docs/data/data-cloud-ref/guide/c360dm-sales-order-dmo.html
- Goods Product DMO: https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-goods-product-dmo.html
- Starter data bundles, B2C Commerce mappings: https://developer.salesforce.com/docs/atlas.en-us.250.0.c360a_api.meta/c360a_api/c360a_starter_data_bundles.htm
