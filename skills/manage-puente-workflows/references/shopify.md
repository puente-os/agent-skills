# Shopify workflow action

## Contents

- Discover the live contract
- Select a Shopify connection
- Inputs
- Output
- Write the query and variables
- Mutations
- Examples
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

| Node ID | Display name | Changes Shopify data | Manual execution allowed |
|---|---|---|---|
| `shopify.admin.graphql` | Shopify · Consulta GraphQL | Only when the document is a `mutation` | Queries only |

One node runs one query or mutation of the Shopify Admin GraphQL API. Puente
fixes the API version on the server (`2026-10`); there is no version input and
no REST action. Do not invent per-resource Shopify actions, a webhook trigger,
or bulk operations.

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
4. When no active connection exists, ask the user to open the step
   **Shopify · Consulta GraphQL** in the Puente editor, press
   **Conectar Shopify**, and follow the guide. Do not create a connect link.

Read, verify, and disconnect by ID are not available with the Studio key for
Shopify; they return `404`. Do not retry them with another credential. Never
ask for or accept the Shopify client secret, an access token, or an `shpat_`
token in chat.

`active` means the last check with Shopify succeeded. It does not prove that
the app still has every scope or protected customer data access the query
needs. To confirm readiness, ask the user to run `query { shop { name } }`
with **Ejecutar** in that step's panel.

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

## Inputs

| Input | Requirement |
|---|---|
| `connection_id` | Literal opaque connection UUID. No references |
| `query` | One GraphQL `query` or `mutation`, 1–100,000 characters. No `{{…}}` references or formulas |
| `variables` | JSON object with the values of the declared `$variables`. Accepts references and formulas. Default `{}` |

Puente keeps `query` as raw text: it never resolves `{{…}}` inside it, and a
`{{` fails the step with `template_uses_references`. Declare every dynamic
value as a `$variable` and put it in `variables`.

## Output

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

## Examples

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
