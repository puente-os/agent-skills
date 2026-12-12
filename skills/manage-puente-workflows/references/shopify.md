# Shopify workflow actions

## Contents

- Discover the live contract
- Choose an action
- Select a Shopify connection
- Prebuilt actions
- GraphQL node inputs
- GraphQL node output
- Write the query and variables
- Mutations
- GraphQL examples
- Limits
- Recover from errors

## Discover the live contract

Before saving a Shopify node, call authenticated `GET /workflows/integrations`
and read public `GET /openapi.json` from the configured `BASE_URL`. Require the
exact `node_id` in both the selectable catalog and the top-level
`x-puente-integration-actions` object. Read its `input_schema`, `output_schema`,
and `vue_input_schema`, plus `components.schemas.WorkflowNode` and
`components.schemas.ScenarioCreate`. Use the live contract if it differs from
this reference. Inputs reject extra properties.

## Choose an action

Shopify has 25 workflow actions that share one connection: 24 prebuilt
actions, listed in [Prebuilt actions](#prebuilt-actions), and
`shopify.admin.graphql` (**Shopify · Consulta GraphQL**).

- Prefer a prebuilt action when one covers the task. Its inputs are validated
  with clear Spanish messages, its output keys are stable, and the user needs
  no GraphQL.
- Use the GraphQL node only when no prebuilt action fits, for example to change
  inventory, read customers, or read a field that a prebuilt output does not
  return. One GraphQL node runs one query or mutation of the Shopify Admin
  GraphQL API.

Puente fixes the API version on the server (`2026-10`); there is no version
input, REST action, webhook trigger, or bulk operation. Use only node IDs that
appear in the live catalog.

| Node ID | Changes Shopify data | Manual execution allowed |
|---|---|---|
| `shopify.admin.graphql` | Only when the document is a `mutation` | Queries only |
| Prebuilt read actions | No | Yes |
| Prebuilt write actions | Yes | No |

Manual-execution metadata does not authorize this management skill to run a
node or workflow. Use the skill for discovery, connection selection, and saved
definitions. Do not call execution endpoints or the Shopify API directly.
Follow the parent skill's save-effects and activation rules.

## Select a Shopify connection

A Shopify connection uses the merchant's own app from the Shopify Dev
Dashboard (client credentials). It is created, updated, checked, and deleted
only in the Puente web editor, because those routes require a signed-in user
with team permissions. The Studio key can only list connections.

| Operation | Method and path |
|---|---|
| List connections | `GET /studio/integrations/connections?provider=shopify` |

Authenticate with `X-API-Key: <STUDIO_KEY>`. Omit `equipo_id`. The response
contains `data`, an array of public connection records. For Shopify,
`provider_identity` is the shop's `.myshopify.com` domain, and `display_name`
defaults to `Shopify · <shop name>`.

1. List connections and keep only records whose `status` is exactly `active`.
2. Present each as `<display_name> — <provider_identity>` and ask the user to
   choose when there is more than one.
3. Save the chosen `connection_id` literally in the node.
4. When no active connection exists, ask the user to open any Shopify step in
   the Puente editor, press **Conectar Shopify**, and follow the guide. Do not
   create a connect link.

Read, verify, and disconnect by ID are not available with the Studio key for
Shopify; they return `404`. Do not retry them with another credential. Never
ask for or accept the Shopify client secret, an access token, or an `shpat_`
token in chat.

`active` means the last check with Shopify succeeded. It does not prove that
the app still has every scope or protected customer data access the action
needs. To confirm readiness, ask the user to run a prebuilt read action, such
as **Contar pedidos**, or `query { shop { name } }` in the GraphQL node, with
**Ejecutar** in that step's panel.

### What the user does in Shopify

Relay these steps when the user asks how to connect. The Puente guide shows
the exact texts and the recommended scopes; do not repeat a scope list from
memory.

1. From the store admin, open **Settings › Apps** and press **Develop apps**
   (Spanish: **Desarrollar apps**). It opens the Dev Dashboard of the store's
   organization. The user must be the store owner or have the
   **Organization administrator** or **App developer** role. Collaborators and
   the legacy **Develop apps** permission do not give access.
2. In **Apps**, press **Create app** and choose **Start from Dev Dashboard**
   (Spanish: **Crear app de forma manual**), not the CLI option.
3. In the same form, paste the scopes shown by Puente, keep the default App
   URL, leave redirection URLs empty, press **Create**, and press **Release**
   in the dialog that follows.
4. In **Settings**, open **Protected customer data** › **Manage**. Select the
   customer data and fields needed, choose the reasons for each one, and save.
   Orders and customers need level 1. Name, email, phone, and address need
   level 2, which merchant apps get only on a Grow plan or higher.
5. Install the app from the app's **Overview** › **Installs** › **Install app**
   (Spanish: **App de prueba**) and confirm in the store admin.
6. Copy the **Client ID** and **Client secret** from the app's **Overview** ›
   **Credentials** and the `.myshopify.com` domain from **Settings ›
   Domains**, then paste them in Puente.

The app and the store must belong to the same Dev Dashboard organization.
Puente has no fixed outbound IP yet: if the merchant enables the app's IP
allowlist, every request fails with `403`.

Common scopes for the examples below: `read_orders` (orders from the last 60
days; add `read_all_orders` for older ones, which Partner organizations must
get approved first), `read_products` or `read_inventory`, `read_locations`,
`write_inventory`, `write_draft_orders`, `write_discounts` for coupons, and
`write_fulfillments` for shipment tracking events. A `write_` scope includes
the matching `read_` scope. To add scopes, the merchant releases a new app
version, repeats **Install app** from the app's Overview to accept them in the
store, and presses **Comprobar conexión** in Puente.

## Prebuilt actions

Rules shared by every prebuilt action:

- `connection_id` is the first input: the literal connection UUID, without
  references. Every other input accepts references and formulas.
- Inputs reject unknown properties. An invalid input fails the step with
  `invalid_input` and a Spanish message that names the field by its editor
  label, or states the rule that failed, without repeating the value.
- A Shopify ID input accepts the numeric ID (`1001`) or the full GID
  (`gid://shopify/Order/1001`). Outputs return full GIDs; several also return
  `legacy_id`, the numeric ID.
- Lists return `next_cursor`. Pass it as `cursor` to read the next page;
  `null` means there are no more pages.
- Money is `{"amount": <number>, "currency_code": "<ISO code>"}`.
- `include_customer_data` is `"no"` (default) or `"sí"`. `"sí"` adds the
  customer's name, email, phone, and addresses, which need protected customer
  data level 2.
- Write actions behave like a GraphQL mutation: **Ejecutar** in the step panel
  fails with `PreviewOperationBlocked` / `mutation_not_allowed` and the message
  `Al ejecutar solo este paso, Puente no cambia nada en tu tienda. El cambio se
  aplica cuando ejecutas el workflow completo (botón «Ejecutar» de la barra) o
  cuando se activa.` Shopify `userErrors` fail the step with
  `rejected_by_provider`, and a timeout or `5xx` fails with `outcome_unknown`.

Read the exact inputs, defaults, and limits of each action in the live
`input_schema`. The tables list the inputs most workflows use; `*` marks a
required input.

### Orders

| Node ID | Name | Main inputs | Output |
|---|---|---|---|
| `shopify.find_orders` | Buscar pedidos | At least one of `order_name` (`#1001`), `email`, `tag`, `sku`, `search`; `page_size` 1–3 | `orders`, `next_cursor` |
| `shopify.list_orders` | Listar pedidos | `date_field`, `from_date`, `to_date`, `financial_status`, `fulfillment_status`, `tag`, `sku`, `search`, `reverse`, `include_line_items`; `page_size` up to 25 | `orders`, `next_cursor` |
| `shopify.list_order_line_items` | Listar líneas de un pedido | `order_id`*; `page_size` up to 100 | `line_items`, `next_cursor` |
| `shopify.count_orders` | Contar pedidos | Same filters as `list_orders`; `limit` (default 10,000) | `count`, `is_exact` |
| `shopify.get_order_risk` | Leer riesgo de fraude de un pedido | `order_id`* | `order_id`, `order_name`, `recommendation`, `assessments` |

- `find_orders` without filters fails: use `list_orders` to read orders
  without a filter.
- `financial_status`: `paid`, `pending`, `authorized`, `partially_paid`,
  `partially_refunded`, `refunded`, `voided`, `expired`.
  `fulfillment_status`: `unfulfilled`, `unshipped`, `partial`, `shipped`,
  `fulfilled`, `scheduled`, `on_hold`, `request_declined`. `date_field`:
  `created_at` (default), `updated_at`, `processed_at`.
- Each order has `id`, `name`, `created_at`, `updated_at`, `financial_status`,
  `fulfillment_status`, `total_price`, `subtotal_price`, `tags`, `note`,
  `fulfillments` (with tracking), `custom_attributes`, `discount_codes`, and
  `line_items` when requested. `has_more_line_items: true` means
  `list_order_line_items` is needed for the rest.
- `count_*` returns `is_exact: false` when the count reached `limit`.
- Without `read_all_orders`, Shopify returns only orders from the last 60 days.

### Fulfillments

| Node ID | Name | Main inputs | Output |
|---|---|---|---|
| `shopify.find_fulfillment_orders` | Buscar órdenes de despacho de un pedido | Exactly one of `order_id`, `order_name` | `open_fulfillment_order_id`, `open_fulfillment_order_ids`, `fulfillment_orders`, `fulfillments`, `has_more_fulfillment_orders` |
| `shopify.create_fulfillment` | Crear despacho con seguimiento | Exactly one of `fulfillment_order_id`, `fulfillment_order_ids` (up to 10); `tracking_company`, `tracking_number`, `tracking_url`, `notify_customer` (default `false`) | `fulfillment` |
| `shopify.create_fulfillment_event` | Crear evento de despacho | `fulfillment_id`*, `status`*, `message`, `happened_at`, `estimated_delivery_at`, `city`, `province`, `country` | `event` |

- To ship an order: `find_fulfillment_orders`, then `create_fulfillment` with
  `{{<label>_1.open_fulfillment_order_id}}`. That value is `null` when the
  order has no open fulfillment order, for example when it is already shipped;
  check it with an `IF_ELSE` first.
- `status` of an event: `LABEL_PURCHASED`, `LABEL_PRINTED`, `READY_FOR_PICKUP`,
  `CONFIRMED`, `IN_TRANSIT`, `OUT_FOR_DELIVERY`, `ATTEMPTED_DELIVERY`,
  `DELAYED`, `DELIVERED`, `FAILURE`, `CARRIER_PICKED_UP`. Use the
  `fulfillment.id` from `create_fulfillment` or from an order's
  `fulfillments`.

### Products

| Node ID | Name | Main inputs | Output |
|---|---|---|---|
| `shopify.find_variants` | Buscar variantes | `skus` (up to 100), `product_id`, `search`; `page_size` up to 100 | `variants`, `next_cursor` |
| `shopify.get_variants` | Obtener variantes por ID | `variant_ids`* (up to 100) | `variants`, `not_found_ids` |
| `shopify.list_products` | Listar productos | `vendor`, `tag`, `product_type`, `status` (`active`, `archived`, `draft`), `search`; `page_size` up to 250 | `products`, `next_cursor` |
| `shopify.count_products` | Contar productos | Same filters as `list_products`; `limit` | `count`, `is_exact` |
| `shopify.list_product_tags` | Listar etiquetas de productos | `page_size` up to 500 | `tags`, `next_cursor` |
| `shopify.list_product_vendors` | Listar marcas de productos | `page_size` up to 500 | `vendors`, `next_cursor` |
| `shopify.list_smart_collections` | Listar colecciones inteligentes | `page_size` up to 100 | `collections` (with `rules` and `products_count`), `next_cursor` |
| `shopify.update_variant_prices` | Actualizar precios de variantes | `product_id`*, `variants`*: up to 100 `{"id", "price", "compare_at_price"}` | `variants` |
| `shopify.add_product_tags` | Agregar etiquetas a un producto | `product_id`*, `tags`* (up to 100) | `product_id`, `tags` |
| `shopify.remove_product_tags` | Quitar etiquetas de un producto | `product_id`*, `tags`* (up to 100) | `product_id`, `tags` |

- Each variant has `id`, `sku`, `price`, `compare_at_price`, `title`,
  `product_id`, `product_title`, `product_status`, `vendor`, `barcode`, and
  `inventory_quantity`. SKUs are not unique in Shopify: check how many
  variants return before changing one.
- In `update_variant_prices`, every variant needs `price`,
  `compare_at_price`, or both. `"compare_at_price": null` removes the compare
  price; omitting it keeps the current one. All variants must belong to
  `product_id`.
- The tag actions return the product's tags after the change.

### Draft orders

| Node ID | Name | Main inputs | Output |
|---|---|---|---|
| `shopify.create_draft_order` | Crear borrador de pedido con link de pago | `line_items`* (up to 100), `email`, `shipping_address`, `currency_code`, `shipping_title` + `shipping_price` or `shipping_rate_handle`, `note`, `tags`, `custom_attributes` | `draft_order` |
| `shopify.get_draft_orders` | Leer estado de borradores de pedido | `draft_order_ids`* (up to 100) | `draft_orders`, `not_found_ids` |
| `shopify.get_delivery_options` | Consultar tarifas de envío de un borrador | `line_items`*, `shipping_address`*, `currency_code` | `shipping_rates`, `local_delivery_rates` |
| `shopify.delete_draft_order` | Borrar borrador de pedido | `draft_order_id`* | `deleted_id` |

- A line is `{"variant_id": "<id>", "quantity": 2}` for a store variant, or
  `{"title": "Servicio", "price": "15000", "quantity": 1}` for a custom item,
  never both.
- `currency_code` is the currency of the prices written in the inputs. It is
  required when a line or the shipping has a price. The draft order and its
  payment link stay in the store currency: Shopify converts the amounts.
- Use either a custom shipping line (`shipping_title` and `shipping_price`
  together) or a `shipping_rate_handle` from `get_delivery_options`, not both.
- `draft_order.invoice_url` is the payment link to send to the customer.
  `get_draft_orders` shows whether it was paid: `status` becomes `COMPLETED`
  and `order_id` and `order_name` appear.
- `shipping_address` is `{"first_name", "last_name", "address1", "address2",
  "city", "province_code", "country_code", "zip", "phone", "company"}`, with a
  two-letter `country_code`.

### Discount codes

| Node ID | Name | Main inputs | Output |
|---|---|---|---|
| `shopify.create_discount_code` | Crear código de descuento | `code`*, `percentage`* (0.01–100), `title`, `product_ids` (up to 100), `starts_at`, `ends_at`, `applies_once_per_customer` (default `true`), `usage_limit`, `combines_with_other_discounts` (default `false`) | `discount` |
| `shopify.deactivate_discount_code` | Desactivar código de descuento | `discount_id`* | `discount` |

- `percentage` is a percent: `10` means 10 % off. Without `product_ids`, the
  code applies to the whole order. `starts_at` defaults to the moment the step
  runs.
- `deactivate_discount_code` ends the code now: its `status` becomes
  `EXPIRED`. Use the `discount.id` returned by `create_discount_code`.

### Scopes

Reads of orders, risk, and fulfillments need `read_orders`; products and
collections need `read_products`; draft orders need `write_draft_orders`;
fulfillments need `write_fulfillments` and the fulfillment order scopes from
the Puente guide; price and tag changes need `write_products`; discount codes
need `write_discounts`. A missing scope fails with `not_accessible` and names
it.

## GraphQL node inputs

| Input | Requirement |
|---|---|
| `connection_id` | Literal opaque connection UUID. No references |
| `query` | One GraphQL `query` or `mutation`, 1–100,000 characters. No `{{…}}` references or formulas |
| `variables` | JSON object with the values of the declared `$variables`. Accepts references and formulas. Default `{}` |

Puente keeps `query` as raw text: it never resolves `{{…}}` inside it, and a
`{{` fails the step with `template_uses_references`. Declare every dynamic
value as a `$variable` and put it in `variables`.

## GraphQL node output

```json
{
  "shop": "<connected shop>",
  "operation": "query",
  "data": {"orders": {"nodes": [], "pageInfo": {"hasNextPage": false, "endCursor": null}}},
  "cost": {"requested": 52, "actual": 3, "available": 1997.0, "restore_rate": 100.0}
}
```

- `operation` is `query` or `mutation`.
- `data` is Shopify's `data` object unchanged: keys are the root field names
  or their aliases.
- `cost` comes from Shopify's `extensions.cost` and can be `null`; each of its
  fields is nullable.

The context key is `label_index_position`, for example
`{{shopify_1.data.orders.nodes}}`,
`{{shopify_1.data.orders.pageInfo.endCursor}}`, or
`{{shopify_1.data.draftOrderCreate.draftOrder.id}}`. Read
[nodes.md](nodes.md) for context keys and edges.

The step fails instead of returning partial data when Shopify returns
top-level `errors`, so a later step never receives incomplete `data` silently.

## Write the query and variables

- Declare each value: `query Orders($first: Int!, $search: String)`.
- Select only the fields later steps use. The output counts toward the 2 MiB
  limit, and the whole execution context passed to a later Python step has the
  same 2 MiB limit.
- Use `first` of 50 or less and add `pageInfo { hasNextPage endCursor }` to
  every list.
- A value that is one whole reference keeps its JSON type:
  `{"quantity": "{{fila_1.cantidad}}"}` sends a number only when
  `fila_1.cantidad` is already a number. GraphQL rejects `"5"` for `Int!`.
- Text with an embedded reference stays text:
  `{"search": "updated_at:>'{{marca_1.valor}}'"}`.
- `variables` can also be saved as JSON text, for example
  `{"first": {{webhook.n}}}`. Puente parses it after resolving references; it
  must become a JSON object.
- Only one operation per document. `subscription` is rejected.
- Never select the `accessToken` field, with or without an alias or a
  fragment. Puente rejects it with `invalid_query`.
- Do not place a reference to a possibly null value, such as `endCursor`, in
  `variables` unless an `IF_ELSE` branch has checked that `hasNextPage` is
  `true`.

## Mutations

- **Ejecutar** in the step panel runs queries only. A mutation there fails
  with `PreviewOperationBlocked` / `mutation_not_allowed`. The mutation runs
  when the whole workflow runs (toolbar **Ejecutar**) or when an active
  workflow is triggered. Tell the user this before they test.
- `storefrontAccessTokenCreate` and `delegateAccessTokenCreate` are always
  blocked (`mutation_not_allowed`) because they create credentials.
- Every mutation must select `userErrors { field message }`. When any root
  field returns non-empty `userErrors`, the step fails with
  `rejected_by_provider`. Use `on_error: "continue"` only when the workflow
  handles that failure on purpose.
- Puente never retries a mutation after a timeout or a `5xx`; it fails with
  `outcome_unknown`. Ask the user to check the store before running again.
- Saving a definition with a mutation does not change Shopify. Default the
  workflow to draft and follow the activation confirmation rules.

## GraphQL examples

Each example was checked against the Shopify Admin GraphQL API reference for
version 2026-10 on shopify.dev. Shopify IDs, SKUs, dates, and emails are
illustrative. Replace them, and the connection UUID, before saving.

### Recent orders with incremental pagination

```graphql
query RecentOrders($first: Int!, $after: String, $search: String!) {
  orders(first: $first, after: $after, sortKey: UPDATED_AT, query: $search) {
    nodes {
      id
      name
      createdAt
      updatedAt
      displayFinancialStatus
      displayFulfillmentStatus
      currentTotalPriceSet { shopMoney { amount currencyCode } }
      lineItems(first: 10) {
        nodes { sku title quantity }
      }
    }
    pageInfo { hasNextPage endCursor }
  }
}
```

```json
{
  "label": "shopify_pedidos",
  "node_id": "shopify.admin.graphql",
  "inputs": {
    "connection_id": "11111111-1111-4111-8111-111111111111",
    "query": "query RecentOrders($first: Int!, $after: String, $search: String!) { orders(first: $first, after: $after, sortKey: UPDATED_AT, query: $search) { nodes { id name createdAt updatedAt displayFinancialStatus displayFulfillmentStatus currentTotalPriceSet { shopMoney { amount currencyCode } } lineItems(first: 10) { nodes { sku title quantity } } } pageInfo { hasNextPage endCursor } } }",
    "variables": {
      "first": 50,
      "after": null,
      "search": "updated_at:>'{{marca_1.valor}}'"
    }
  },
  "on_error": "stop",
  "index_position": 1
}
```

For a scheduled sync:

1. Read the last saved mark, an ISO date such as `2026-12-01T00:00:00Z`, from
   durable state the workflow already uses, such as a Puente table row.
2. Query one page sorted by `UPDATED_AT` with `updated_at:>'<mark>'`.
3. Process `{{shopify_pedidos_1.data.orders.nodes}}`.
4. Save the `updatedAt` of the last processed order as the new mark.

The next run continues after that mark, so the workflow does not need a cursor
loop. Use `after` with `endCursor` only to read more pages in the same run,
behind an `IF_ELSE` on `hasNextPage`. Confirm in a test run that `updatedAt`
increases through `nodes` before relying on the order. Orders that share the
saved timestamp across a page boundary can be skipped with `>`; when that
matters, use `>=` and skip IDs already processed.

Without `read_all_orders`, Shopify returns only orders from the last 60 days.
Orders need protected customer data access level 1. Nested connections
multiply the requested cost: `first: 50` with `lineItems(first: 10)` is
several hundred points. Read `cost.requested` from a test run and lower
`first` before it nears 1,000.

### Variant by SKU with inventory per location

```graphql
query VariantBySku($search: String!) {
  productVariants(first: 2, query: $search) {
    nodes {
      id
      sku
      displayName
      inventoryItem {
        id
        tracked
        inventoryLevels(first: 20) {
          nodes {
            location { id name }
            quantities(names: ["available", "on_hand"]) { name quantity }
          }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
  }
}
```

```json
{"search": "sku:'{{fila_1.sku}}'"}
```

SKUs are not unique in Shopify. `first: 2` lets a later step detect a
duplicate: continue only when exactly one variant returns. Quote the SKU in
the search; a SKU that contains quotes or backslashes must be escaped with a
backslash. Use `inventoryItem.id` and `location.id` from this result in the
inventory mutation. Scopes: `read_products` for the variant, plus
`read_inventory` for inventory levels and locations (`read_locations` also
covers `location`).

### Set available inventory (`inventorySetQuantities`)

```graphql
mutation SetAvailable($input: InventorySetQuantitiesInput!, $idempotencyKey: String!) {
  inventorySetQuantities(input: $input) @idempotent(key: $idempotencyKey) {
    inventoryAdjustmentGroup {
      reason
      changes { name delta quantityAfterChange }
    }
    userErrors { code field message }
  }
}
```

```json
{
  "idempotencyKey": "{{clave_inventario_1.clave}}",
  "input": {
    "name": "available",
    "reason": "correction",
    "quantities": [
      {
        "inventoryItemId": "gid://shopify/InventoryItem/30322695",
        "locationId": "gid://shopify/Location/124656943",
        "quantity": "{{fila_1.cantidad}}",
        "changeFromQuantity": "{{fila_1.cantidad_anterior}}"
      }
    ]
  }
}
```

In API version 2026-10:

- `@idempotent(key: …)` is required on this mutation. Shopify remembers a key
  for 24 hours and returns the cached response for a repeated request with the
  same key and input. Reusing a key with different input returns
  `IDEMPOTENCY_KEY_PARAMETER_MISMATCH`; after a failed attempt Shopify returns
  `IDEMPOTENCY_PREVIOUS_ATTEMPT_FAILED` and a new key is needed.
- Build the key from stable data, not with `uuid()`: `uuid()` changes on every
  run and retry. Shopify recommends a UUID; a deterministic UUID v5 from the
  item, location, and source record, computed in an earlier Python step,
  stays the same across retries.
- `changeFromQuantity` is mandatory in every quantity. Pass the quantity you
  expect before the change; if the store differs, Shopify returns the user
  error `CHANGE_FROM_QUANTITY_STALE` and the step fails with
  `rejected_by_provider`. Pass `null` explicitly to skip the check only when
  the user's system is the source of truth for that stock.
- `compareQuantity` and `ignoreCompareQuantity` are earlier-version inputs.
  Do not use them.
- `name` is `available` or `on_hand`. `reason` is one of Shopify's inventory
  reasons, such as `correction`, `cycle_count_available`, `received`,
  `restock`, `damaged`, `shrinkage`, or `other`.
- Optional `referenceDocumentUri` records the source in the store's inventory
  history, for example `gid://puente/Workflow/123`.
- Requires `write_inventory`. Each input array accepts at most 250 items.

### Create a draft order (`draftOrderCreate`)

```graphql
mutation CreateDraftOrder($input: DraftOrderInput!) {
  draftOrderCreate(input: $input) {
    draftOrder {
      id
      name
      status
      invoiceUrl
      totalPriceSet { shopMoney { amount currencyCode } }
    }
    userErrors { field message }
  }
}
```

```json
{
  "input": {
    "email": "{{webhook.email}}",
    "note": "Creado desde Puente",
    "tags": ["puente"],
    "lineItems": [
      {"variantId": "gid://shopify/ProductVariant/43729076", "quantity": 2},
      {
        "title": "Servicio de instalación",
        "quantity": 1,
        "originalUnitPriceWithCurrency": {"amount": "15000", "currencyCode": "CLP"}
      }
    ]
  }
}
```

- A line item with `variantId` takes title and price from the variant. A
  custom line item omits `variantId` and sets `title` and
  `originalUnitPriceWithCurrency`.
- `customerId` and `originalUnitPrice` are deprecated in 2026-10. To link an
  existing customer, use `purchasingEntity: {"customerId": "gid://shopify/Customer/…"}`.
- Requires `write_draft_orders`. A draft order accepts up to 499 line items.
- Later steps can use `{{shopify_1.data.draftOrderCreate.draftOrder.id}}` and
  `invoiceUrl`.

## Limits

| Item | Limit | Failure code |
|---|---|---|
| `query` | 100,000 characters | `invalid_input` |
| `variables` | 1 MiB serialized | `input_too_large` |
| GraphQL response | 2 MiB | `result_too_large` |
| Time | Token 10 s, each GraphQL request 30 s, whole step 75 s including retries | `integration_timeout`, or `outcome_unknown` for a mutation |
| Shopify throttling | Up to 2 retries, at most 10 s of waiting | `rate_limited` |

Shopify limits each app per store. A single query cannot exceed 1,000
requested points. The bucket is 2,000 points restoring 100 per second on
Standard plans, 4,000 and 200 on Advanced, 20,000 and 1,000 on Shopify Plus,
and 40,000 and 2,000 on Shopify for enterprise. Input arrays accept at most
250 items. Every execution that uses the same connection shares one bucket, so a
burst of large queries can exhaust a Standard bucket quickly; keep `first`
small.

The node has no extra charge beyond the workflow execution. A mutation that
ends in `outcome_unknown` is still charged.

## Recover from errors

Preserve the public error name, `value`, and `message`. Read
[errors.md](errors.md#shopify-graphql) for the full list and
[troubleshooting.md](troubleshooting.md) for the workflow error envelope.

| Code | User action |
|---|---|
| `template_uses_references` | Move every `{{…}}` from `query` into `variables` as a `$variable` |
| `invalid_query` | Fix syntax, the single operation, removed or unknown fields, or the cost; never select `accessToken` |
| `mutation_not_allowed` | Test the mutation by running the whole workflow, or remove a credential-creating mutation |
| `rejected_by_provider` | Read each `field: message` from Shopify and correct the variables |
| `not_accessible` | Follow the message: connection missing in the team, scope, protected customer data, organization mismatch, or IP allowlist |
| `needs_reauth` | Ask the user to update the credentials, reinstall, or reactivate the app, then press **Comprobar conexión** |
| `rate_limited` | Lower `first` or nested sizes, or space out scheduled runs |
| `resource_unavailable` | The store is paused, frozen, locked, or inactive; the merchant resolves it in Shopify |
| `outcome_unknown` | Ask the user to check the store before any repeat; do not retry automatically |

A failed action does not authorize deleting or replacing the connection.
