# SAP Business One workflow actions

Use this reference for `sap_b1.*` nodes. Read
[integrations.md](integrations.md) and
[static-connections.md](static-connections.md) first. SAP Business One uses a
token connection, and the shared rules for these connections apply.

## Contents

- Discover the live contract
- Connection
- Get records
- Read an exposed SQL view
- Run a saved SQL query
- Output and limits
- Errors

## Discover the live contract

Before you save an SAP node, read authenticated `GET /workflows/integrations`.
Confirm the exact node ID and read its `input_schema`. If the live catalog
differs from this reference, follow the catalog.

| Node ID | Display name | Changes SAP data |
|---|---|---|
| `sap_b1.get_records` | Consultar registros | No |
| `sap_b1.run_sql_query` | Ejecutar consulta SQL guardada | No |

Both nodes are read-only. Each run logs in to the Service Layer, sends `GET`
requests, and logs out. They run inside Puente, not in a Python sandbox. Do not
replace them with a Python node that calls SAP or SQL Server.

There are no SAP actions for create, update, or delete, and no action that
creates saved queries. Do not invent them.

## Connection

| `connection_provider` | Stored fields |
|---|---|
| `sap-b1-service-layer` | Service Layer URL, company database, username, password, TLS certificate validation |

- The Service Layer URL must use `https://` and end in `/b1s/v1` or `/b1s/v2`,
  for example `https://sap.example.com:50000/b1s/v2`. It must be reachable from
  the public internet.
- TLS certificate validation is `Validar` (the default) or `No validar`. Use
  `No validar` only when the server has a self-signed or expired certificate.

List connections with
`GET /studio/integrations/connections?provider=sap-b1-service-layer` and use
only connections whose `status` is `active`. When there is no connection, the
user creates one in **Credenciales** → **Agregar conexión**. Never ask for the
SAP username or password in the chat.

Set `connection_id` on both nodes. It is required, and it must be a literal
value, not a reference.

## Get records

`sap_b1.get_records` reads a Service Layer entity or an exposed SQL view.
Both support OData query options.

| Input | Type | Default | Notes |
|---|---|---|---|
| `connection_id` | credential | required | Literal value only |
| `entity` | string | required | Literal entity name such as `Items` or `Orders`, or an exposed view path such as `view.svc/Stock_B1SLQuery` |
| `select` | string | `null` | Value for `$select`: field names separated by commas |
| `filter` | string | `null` | Value for `$filter` |
| `order_by` | string | `null` | Value for `$orderby`, for example `DocDate desc` |
| `expand` | string | `null` | Value for `$expand` |
| `max_rows` | int | `1000` | 1 to 50,000. The step stops when it has read this many rows |
| `skip` | int | `0` | Number of rows to skip before reading. Use it to read in parts |

Write only the option value. Do not include the `$select=` prefix or the `?`.
Entity and field names are SAP Service Layer names. Ask the user when you are
not sure of a name.

Example: list open sales orders.

```json
{
  "connection_id": "<connection_id>",
  "entity": "Orders",
  "filter": "DocumentStatus eq 'bost_Open'",
  "select": "DocNum,DocDate,CardCode,CardName,DocumentLines",
  "order_by": "DocDate desc",
  "max_rows": 200
}
```

## Read an exposed SQL view

Use `sap_b1.get_records` with `entity` set to `view.svc/<view_name>`.
Keep the connection URL at `/b1s/v1` or `/b1s/v2`. The view name must end in
`B1SLQuery`. Use the exact name from SAP. Entity and view names can contain
up to 128 ASCII letters, digits, or underscores and cannot start with a digit.

Ask the SAP administrator to expose the view in Service Layer and grant the
connection user read access to it. Confirm the available columns with a small
read. A successful login alone does not confirm access to the view.

For example, read positive stock from a view with one row per item and warehouse.

```json
{
  "connection_id": "<connection_id>",
  "entity": "view.svc/Stock_B1SLQuery",
  "select": "ItemCode,WhsCode,Stock",
  "filter": "Stock gt 0",
  "order_by": "ItemCode,WhsCode",
  "max_rows": 200
}
```

Use `filter` on exposed columns to narrow the results. The `sql_code` and
`parameters` inputs apply only to saved SQL queries. For multiple pages,
choose an `order_by` that uniquely identifies each row. While `truncated` is
true, add `row_count` to `skip` and repeat with the same filter and order.

## Run a saved SQL query

`sap_b1.run_sql_query` runs a saved query with
`SQLQueries('<sql_code>')/List`.

| Input | Type | Default | Notes |
|---|---|---|---|
| `connection_id` | credential | required | Literal value only |
| `sql_code` | string | required | The `SqlCode` of the saved query. Letters, digits, `_`, and `-` only, 100 characters maximum. Literal value only |
| `parameters` | JSON object | `{}` | Named query parameters, for example `{"desde": "2026-01-01"}`. Names use letters, digits, and `_`. Values are strings, numbers, or booleans |
| `max_rows` | int | `1000` | 1 to 50,000 |
| `skip` | int | `0` | Number of rows to skip before reading |

The saved query must already exist in the customer's SAP Business One. Puente
cannot create or change saved queries. Ask the user for the `SqlCode` and for
the names of its parameters.

## Output and limits

Both nodes return:

```json
{ "rows": [ { "...": "..." } ], "row_count": 200, "truncated": false }
```

- `truncated` is `true` when more rows exist after `max_rows`. To read the
  remaining rows, use `skip`.
- Puente reads the results in pages of up to 500 rows.
- The responses of one step can total at most 2 MB. A larger response fails
  with `result_too_large`. To stay under this limit, use `select` to return
  only the necessary fields, narrow `filter`, and lower `max_rows`. Expanded
  document lines add a lot of data.

## Errors

A failed step returns `IntegrationActionFailed` with one of these `value`
codes. An invalid input returns `InvalidIntegrationActionInput` with the names
of the fields to check. The `message` is in Spanish. Show it to the user.

| `value` | Cause | User action |
|---|---|---|
| `needs_reauth` | SAP rejected the login (company database, username, or password), or the session expired | Update the connection in **Credenciales**, or run the step again if the session expired |
| `not_accessible` | The connection was deleted or cannot be read | Choose another connection or create a new one |
| `integration_unavailable` | The connection is incomplete, the server cannot be reached, or the TLS certificate is not valid | Check the URL and that the server accepts connections from Puente. For certificate errors, choose `No validar` in the connection |
| `invalid_reference` | The URL does not point to a public HTTPS address | Correct the URL in the connection |
| `integration_timeout` | The Service Layer did not answer in time | Reduce the data requested, or try again later |
| `invalid_query` | SAP returned a 4xx error, for example an unknown entity or field, or bad OData syntax. The message includes the SAP error text | Correct the entity, options, `sql_code`, or parameters |
| `rate_limited` | SAP rejected the request because of too many requests | Try again later |
| `rejected_by_provider` | SAP returned a 5xx error | Read the SAP message and try again later |
| `result_too_large` | The responses exceed 2 MB | Use `select`, a narrower `filter`, or a lower `max_rows` |
| `invalid_data` | SAP returned a response that Puente could not read | Report the error to the user |
