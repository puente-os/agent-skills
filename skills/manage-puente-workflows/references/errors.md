# Workflow error catalog

Use this reference to explain a reported error. It is not an exhaustive list of
Python or provider errors. An error defined in code does not prove a current
incident. Do not claim a message appeared in production without evidence for
the user's run.

## Find an error

| Category | Names or messages |
| --- | --- |
| Data limits | `payload_limit_exceeded`, `IteratorContextTooLarge`, `ResultTooLarge`, `ContextTooLarge`, `InvalidResult` |
| Execution time | `ExecutionTimeout`, `PythonExecutionTimeout`, `ExecutionDeadlineExceeded`, `RunDeadlineExceeded` |
| Workflow code | Custom Python exceptions, including `RuntimeError`; `ScriptSyntaxError`, `ScriptExitError` |
| Browser resources | `OutOfMemory`, `BrowserCrashed` |
| Antibot browser | `InvalidNodeInput`, `CreditLimitExceeded`, `CreditCheckFailed`, `RemoteBrowserBusy`, `RemoteBrowserPlanLimit`, `RemoteBrowserAccountLimit`, `RemoteBrowserUnavailable`, `RemoteBrowserClosed`, `SitioBloqueadoAntesDeActuar`, `SitioBloqueadoDespuesDeActuar`, `CloudflareNoPasoAntesDeActuar`, `CloudflareNoPasoDespuesDeActuar`, `CaptchaNoResuelto`, `PeticionFueraDelNavegador`, `NavegadorNoSoportado` |
| Unknown outcome | `OutcomeUnknown`, `NodeExecutionInterrupted`, `execution_outcome_unknown` |
| Configuration | `NodeNotFound`, `NoCodeAvailable`, `ExpressionError` |
| Integrations | `IntegrationRuntimeUnavailable`, `IntegrationActionFailed`, `PreviewOperationBlocked`, `invalid_range`, `rejected_by_provider`, Shopify connection and GraphQL codes, MCP server codes |
| Infrastructure | E2B health check warnings, `E2B_InfrastructureError`, `E2B_SDKError`, `SandboxStartFailed` |
| Internal coordination | `step_has_active_owner`, `step_ownership_lost`, `execution_not_active` |

For evidence collection and access limits, read [troubleshooting.md](troubleshooting.md).

## Data limits

### `payload_limit_exceeded`

- **Meaning:** A serialized value exceeds a limit enforced by Puente.
- **Where it appears:** An API error `detail` before execution starts, or an internal exception during execution. Do not assume it becomes a saved step error.
- **Causes:** A large workflow definition, initial variables, Python result, or saved step result. One message covers several checks.
- **Fix:** Identify the stage first. For inputs and outputs, return fewer rows and fields or store large content separately and pass a reference. For definitions, remove unused nodes or large embedded content. Ask Puente to identify the failing check when the response gives no size or stage.
- **Retry:** Do not retry the same data unchanged. Check completed actions before another run after a runtime failure.
- **Contact Puente:** The message does not identify the rejected value, or the workflow fails after its data is reduced. Include the HTTP response and execution ID when available.

There is no single payload limit. Definition, input, result, and iterator
limits are separate. Do not promise that a definition-limit increase also
increases result limits. Use the target environment's current contract or an
explicit error message for a numeric limit; a merged change may not be deployed.

### `IteratorContextTooLarge`

- **Meaning:** The context passed into an iterator is too large.
- **Where it appears:** A saved step error; failure alerts can include its message.
- **Cause:** Earlier steps return more data than the iterator body can receive. The message includes the measured size and limit.
- **Fix:** Reduce query results and remove unused fields before the iterator. Keep large documents outside its context and pass references where supported.
- **Retry:** After reducing the context. Reducing the item count alone may not help if the shared context stays large.
- **Contact Puente:** The error persists with a small context. Supply the size and limit from the message.

## Execution time

### `ExecutionDeadlineExceeded`

- **Meaning:** The workflow reached its execution deadline. This is separate from a single Python node's timeout.
- **Causes:** The run exceeded its configured budget, or a synchronous webhook imposed its shorter 5-minute deadline. An early response node does not remove that deadline from an admitted Restate run. The error name alone does not establish which limit applied.
- **Fix:** Check the original saved version, engine, trigger, responder nodes, and elapsed time. Follow [webhooks.md](webhooks.md) for response modes and limits. If the caller only needs acceptance, convert the definition to async with authorization; if it needs a computed response, keep sync and reduce the work within its deadline.
- **Retry:** Inspect completed external actions first. A definition change affects future requests; an ordinary retry uses the original version. Use the separate continuation procedure when an authorized execution must use a newer version.
- **Contact Puente:** The deadline does not match the target environment's configuration, or the execution history cannot establish its cause.

### `ExecutionTimeout` / `PythonExecutionTimeout`

- **Meaning:** Code did not finish within its execution time limit.
- **Where it appears:** A saved step error. `ExecutionTimeout` is used by the legacy executor and by the headless and antibot browser nodes in every engine; the new graph executor uses `PythonExecutionTimeout` for Python nodes.
- **Causes:** Large batches, unbounded loops, slow external calls, or a platform execution limit.
- **Fix:** Use smaller batches, bounded loops, and timeouts for external requests. Use the limit reported for that execution; do not apply a legacy timeout to every engine.
- **Retry:** After checking what the timed-out code already changed. A timeout does not prove that external writes failed.
- **Contact Puente:** A small, bounded operation repeatedly times out, or the message lacks enough detail to identify the limit.

## Workflow code

### Custom Python exceptions, including `RuntimeError`

- **Meaning:** The code in a workflow step raised an exception. The name alone does not explain the cause.
- **Where it appears:** Step error name, message, and optional traceback; alerts can include an excerpt.
- **Causes:** Invalid input, a code defect, or an intentional business rule. For example, a synchronization script can reject a new run while an earlier synchronization is active.
- **Fix:** Inspect the exact message and failing line. Correct the input or code. For an active-run guard, check the earlier run before changing its stored status.
- **Retry:** Follow the condition in the message. Do not clear a lock or repeat external writes automatically.
- **Contact Puente:** The error involves a managed node or the user cannot inspect the failing operation. Remove secrets from traceback excerpts.

## Configuration

### `NodeNotFound`

- **Meaning:** A saved node ID is absent from the node catalog.
- **Where it appears:** A step error.
- **Fix:** Check the live integration catalog and select a supported node. Save a complete corrected workflow version through the existing definition procedure.
- **Retry:** After correcting the definition.
- **Contact Puente:** The live catalog lists the same node ID, but execution still rejects it.

### `NoCodeAvailable`

- **Meaning:** A code node has no executable script.
- **Where it appears:** A step error.
- **Fix:** For a Python code node, inspect the saved top-level `script_code` field. Follow [nodes.md](nodes.md) and the public contract before changing the definition. An empty catalog input schema does not mean Python scripts are unsupported.
- **Retry:** After saving and reading back the corrected version.
- **Contact Puente:** A managed node or a saved nonempty script still produces this error.

### `ExpressionError`

- **Meaning:** A field formula (`now`, `today`, `format_date`, `uuid`) received a value it cannot use.
- **Where it appears:** A step error with `code` (usually `invalid_date`), `hint`, `node`, `field`, `function`, `argument_index`, and `received`. Save and activation problems appear instead as `422` or `validation_warnings` items.
- **Causes:** Data that is not a supported date, such as `06/10/2026` text or a non-epoch number, or an invalid zone, language, or format built from data.
- **Fix:** Follow [expressions.md](expressions.md): correct the source data or the formula, and preview it with sample data through `POST /workflows/expressions/evaluate`.
- **Retry:** After the data or formula changes. The same data fails again.
- **Contact Puente:** The preview returns `ok` for the same value that fails at runtime.

## Integrations

### `IntegrationRuntimeUnavailable`

- **Meaning:** Puente cannot provide the runtime or identity context for an integration action.
- **Where it appears:** A step error with value `integration_runtime_unavailable`.
- **Fix:** Contact Puente with the execution ID and failed step. This message does not establish that the user's connection expired.
- **Retry:** Do not repeatedly retry or reconnect the account based only on this message.

### `IntegrationActionFailed`

- **Meaning:** An integration action failed. Use `value` to identify the error; the name alone does not establish the cause.
- **Where it appears:** A public node response or execution-status step error. `value` is the stable machine-readable code. The optional `message` field gives human-readable guidance.
- **Fix:** For `invalid_range`, use the Google Sheets entry below. For the generic `integration_unavailable` fallback, contact Puente with the execution ID, node, and time. This fallback hides internal provider details.
- **Retry:** Check whether the provider already completed the action. Do not assume that a failed response means an email or write did not occur.

### `invalid_range` (Google Sheets)

- **Meaning:** Google Sheets could not parse the requested tab or cell range. This does not prove that the integration is unavailable.
- **Where it appears:** `IntegrationActionFailed` with `value: "invalid_range"`. The backend preserves the optional `message` through the integration runtime, public node response, and execution-status step model.
- **Causes:** An incorrect tab title or invalid range syntax. A missing tab is one possible cause, not the only cause.
- **Fix:** Check the exact tab title and cell/A1 range. Use the [Google Sheets procedure](troubleshooting.md#check-a-google-sheets-invalid_range-error).
- **Retry:** Correct the input first. Check completed steps and external writes before a separately authorized retry. Do not reconnect OAuth or retry unchanged inputs as the first fix.
- **Contact Puente:** The error persists after the tab title and range are checked. Supply the error code, safe message, execution ID, and failed step.

Example public error:

```json
{
  "name": "IntegrationActionFailed",
  "value": "invalid_range",
  "message": "Unable to parse range: Sheet1. Check the tab name and cell range.",
  "traceback": null
}
```

The backend recognizes this error only when all these conditions match:

- The HTTP status is `400`.
- The Google error code is numeric `400`, and its status is `INVALID_ARGUMENT`.
- The provider message is printable and contains 23 to 1,024 characters.
- The message starts with the exact prefix `Unable to parse range: ` and has a nonempty range after it.

A range that contains only spaces does not qualify. Unrelated HTTP 400 responses,
malformed payloads, other statuses, and unread response bodies retain the safe
`integration_unavailable` fallback. Do not classify every HTTP 400 as `invalid_range`.

Public diagnostics exclude credentials, headers, complete provider bodies, and
internal traces. Frontend display of `message` is a separate concern; this
contract does not prove a visible UI fix. Failure notification code still reads
`value`.

### `rejected_by_provider`

- **Meaning:** The provider received the request and refused the operation with its own validation errors. Puente fails the step instead of returning a result that hides them.
- **Where it appears:** `IntegrationActionFailed` with `value: "rejected_by_provider"`. For Shopify, the message is `Shopify rechazó la operación: campo: mensaje; …`, built from the mutation's `userErrors`.
- **Fix:** Correct the input named by each field and message, for example a wrong ID, a missing required value, or a stale `changeFromQuantity`.
- **Retry:** After correcting the input. The provider did not apply the rejected operation.

### Shopify GraphQL

Errors of the Shopify nodes: the `shopify.admin.graphql` node and the prebuilt `shopify.*` actions. Each is `IntegrationActionFailed` with this `value`, except an invalid input (`InvalidIntegrationActionInput`) and the preview block. Rows about `query` and `variables` apply only to the GraphQL node. See [shopify.md](shopify.md).

| `value` | Cause | Retry safe |
| --- | --- | --- |
| `template_uses_references` | `query` contains `{{`. Message: `La consulta no admite referencias {{…}}. Declara el valor como $variable y ponlo en Variables.` | Yes, after moving the value to `variables` |
| `invalid_input` | An input is missing, has the wrong type or format, or breaks a rule, such as `find_orders` without a filter; `variables` is not a JSON object; or `query` breaks the input limits. The message names the field by its editor label or states the rule, for example `Falta completar «ID del borrador».` or `Revisa el valor de «Estado de pago».` | Yes, after correcting the input |
| `input_too_large` | `variables` exceeds 1 MiB | Yes, after reducing it |
| `invalid_query` | Syntax error, several operations, a `subscription`, a selected `accessToken` field (`Puente no permite leer tokens de acceso de Shopify.`), HTTP `400`, `MAX_COST_EXCEEDED`, or a Shopify validation error | Yes, after correcting the query |
| `mutation_not_allowed` | `storefrontAccessTokenCreate` or `delegateAccessTokenCreate`, which create credentials | No |
| `mutation_not_allowed` with name `PreviewOperationBlocked` | A GraphQL mutation or a prebuilt write action run with **Ejecutar** in the step panel. GraphQL message: `Al ejecutar solo este paso, Puente corre consultas, no mutaciones. La mutación se aplica cuando ejecutas el workflow completo (botón «Ejecutar» de la barra) o cuando se activa.` Prebuilt action message: `Al ejecutar solo este paso, Puente no cambia nada en tu tienda. El cambio se aplica cuando ejecutas el workflow completo (botón «Ejecutar» de la barra) o cuando se activa.` | Run the whole workflow instead |
| `rejected_by_provider` | A mutation or a prebuilt write action returned `userErrors`, for example `Shopify rechazó la operación: Draft order not found` | Yes, after correcting the input |
| `not_accessible` | See the messages below | Yes, after the user fixes access |
| `needs_reauth` | The stored secret is missing, or Shopify rejects the client ID or secret, or the app is uninstalled or paused | Yes, after updating the connection |
| `rate_limited` | Shopify throttled the app after Puente's 2 retries | Yes, later or with a smaller query |
| `integration_timeout` | A query did not finish in time | Yes, for a query |
| `integration_unavailable` | Shopify `5xx` or `INTERNAL_SERVER_ERROR` on a query, or Puente cannot decrypt or use the credentials | Yes, for a query |
| `resource_unavailable` | HTTP `402`, `404`, or `423`, or `SHOP_INACTIVE`: the store is frozen, locked, or inactive | After the merchant resolves it |
| `result_too_large` | The response exceeds 2 MiB | Yes, after selecting fewer fields or a smaller `first` |
| `invalid_data` | Shopify returned a non-JSON response | Contact Puente if it persists |
| `outcome_unknown` | A mutation or a prebuilt write action timed out, Shopify returned `5xx` or `INTERNAL_SERVER_ERROR`, or Shopify answered without the changed object. Message: `Shopify no respondió y no se sabe si aplicó el cambio. Revisa la tienda antes de volver a ejecutar.` | No: check the store first |

`not_accessible` messages:

| Situation | Message |
| --- | --- |
| The connection does not exist in the team (deleted, or the workflow came from another team) | `La conexión de Shopify de este paso no existe en este equipo. Puede que la hayan desconectado o que el workflow venga de otro equipo. Elige otra conexión en el paso.` |
| The app and the store belong to different Dev Dashboard organizations | `La app y la tienda no pertenecen a la misma organización de Shopify. Crea la app desde el admin de tu tienda (View Dev Dashboard) e instálala en esa tienda.` |
| HTTP `403` | `Shopify rechazó la solicitud (403). Si activaste la lista de IP permitidas en tu app, desactívala: Puente aún no tiene una IP fija. Si no, revisa el estado de tu tienda en Shopify.` |
| Protected customer data not approved | `Activa (o vuelve a activar) el acceso a datos protegidos de clientes en Settings › Access requests de tu app. Sin el nivel 1 no se pueden leer pedidos ni clientes; nombre, email, teléfono y dirección necesitan el nivel 2 y un plan Grow o superior.` |
| `ACCESS_DENIED` that names a scope | The scope, then `Agrega ese alcance en una nueva versión de la app, publícala con Release, acepta la actualización en tu tienda y pulsa Comprobar conexión.` |
| `ACCESS_DENIED` without a scope or type | `Falta un alcance o el acceso a datos protegidos de clientes. Revisa ambos en tu app de Shopify y pulsa Comprobar conexión.` |

`needs_reauth` message when Shopify rejects the credentials: `El ID de cliente o el secreto ya no son válidos, o la app se desinstaló o quedó pausada. Actualiza las credenciales de la conexión o reactiva la app en el Dev Dashboard.` The connection can still show `status: "active"`: a failed step does not change it. The user fixes the credentials in the step and presses **Comprobar conexión**. A failed step does not authorize deleting the connection.

The web editor shows these `detail.code` values when the user connects or checks a store. The agent sees them only when the user reports them.

| `detail.code` | Cause | User action |
| --- | --- | --- |
| `invalid_shopify_connection` | Invalid domain, client ID, or secret format | Use the `.myshopify.com` domain and copy the credentials again |
| `shopify_shop_not_permitted` | App and store in different organizations | Create the app from the store admin with **View Dev Dashboard** and install it on that store |
| `shopify_invalid_client_id` | Shopify does not recognize the client ID | Copy it from **Settings › Credentials**, not from the dashboard URL |
| `shopify_app_not_installed` | The app is not installed on the store | Install it from **Installs** › **Install app** |
| `shopify_invalid_client_secret` | The secret does not match the client ID | Copy the secret again; after a rotation, use the new one |
| `shopify_shop_not_found` | No store with that domain | Use the domain from **Settings › Domains** |
| `shopify_shop_unavailable` | The store is paused or locked | Resolve the store status in Shopify |
| `shopify_shop_mismatch` | The credentials belong to another store | Create a new connection for that store |
| `shopify_client_secret_required` | The client ID changed without a secret, or the stored secret is missing | Paste the app secret in the step |
| `shopify_shop_already_connected` | The store is already connected in the team | Use the existing connection |
| `shopify_not_configured`, `shopify_credentials_unavailable` | Puente cannot store or read credentials in this environment | Try again; contact Puente if it persists |
| `integration_timeout`, `integration_unavailable`, `rate_limited`, `invalid_data` | Shopify did not answer or answered unexpectedly | Try again in a few minutes |

### MCP server

Errors of the `mcp.call_tool` node. Each is `IntegrationActionFailed` with this `value`, except an invalid input (`InvalidIntegrationActionInput`) and the preview block. The `message` is in Spanish; show it to the user. `metadata.phase` tells where the call failed (`connect`, `discover`, `list`, `call`, or `close`). A failure in the `call` phase happened after Puente sent the tool call. See [mcp.md](mcp.md).

| `value` | Cause | Message | Retry safe |
| --- | --- | --- | --- |
| `rejected_by_provider` | The tool answered with `isError: true`, or the server answered the tool call with an MCP error | `La herramienta respondió con un error: {texto}.` The server's text is redacted and then cut at 500 characters. Without text: `La herramienta respondió con un error.` | After correcting `arguments` with the server's text. Check whether a write tool already changed something |
| `invalid_input` | The server rejected the arguments (MCP error `-32602` that does not name an unknown tool) | `La herramienta rechazó los argumentos: {texto}.` | Yes, after fixing `arguments` with the server's text and the tool's `input_schema`. Keep the same tool |
| `invalid_input` | The tool does not exist on the server (the text starts with `Unknown tool` or says `Tool <name> not found`) | `La herramienta “{tool}” ya no existe en el servidor.` | Yes, after choosing a tool from the current list |
| `invalid_input` with name `InvalidIntegrationActionInput` | A saved input is invalid, for example `arguments` is not a JSON object or `timeout_seconds` is outside 1 to 60 | `Revisa estos campos del paso: {campos}.` | Yes, after fixing the step |
| `needs_reauth` | The server answered HTTP `401` or `403`, or a catalog server answered `400` while connecting. With an OAuth connection, a `401` fails the step only when it repeats after Puente renewed the token | `El servidor rechazó el token. Revisa la conexión en Credenciales.` | Yes: the tool did not run. Token connection: after the user updates the token in **Credenciales**. OAuth connection: after «Reconectar cuenta» |
| `needs_reauth` | A catalog server that uses a token has no token saved | `La conexión no tiene token. Agrégalo en Credenciales.` | Yes, after the user adds the token |
| `needs_reauth` | OAuth connection: the authorization server rejected the token renewal (the connection's `status` becomes `needs_reauth`), the saved account cannot be read as tokens, or the connection is no longer active (`metadata.phase` is `connect`) | `La cuenta se desconectó. Vuelve a conectarla en Credenciales.` | Yes, after the user clicks «Reconectar cuenta» in **Credenciales**. The tool was not called |
| `invalid_reference` | The host is not public, or the server redirected to another origin | `No se pudo conectar con el servidor MCP. Revisa la URL de la conexión en Credenciales.` | Yes, after the user creates a connection with the correct URL. The URL cannot be edited |
| `integration_unavailable` | The connection failed (refused, DNS, TLS, or a port that does not answer) before the tool call was sent | «Otro servidor»: `No se pudo conectar con el servidor MCP. Revisa la URL de la conexión en Credenciales.` Catalog server: `No se pudo conectar con el servidor MCP. Intenta de nuevo más tarde.` | Yes, later or after fixing the URL |
| `integration_unavailable` | The server answered with something that is not valid MCP (malformed JSON, HTML, a compressed body, or an unexpected content type). In the `call` phase the tool may already have run | Same messages as the previous row | Outside the `call` phase, yes. In the `call` phase, check the destination first. See [retry.md](retry.md#mcp-server-steps) |
| `integration_unavailable` | The server asked for sampling, elicitation, or another server-initiated request while running the tool | `La herramienta necesita interacción y Puente no la soporta.` | No: choose another tool |
| `integration_unavailable` | The saved connection cannot be used: incomplete, a server that is no longer in the catalog, an invalid header name, or a token with invalid characters (`metadata.phase` is `connect`) | `La conexión del servidor MCP está incompleta. Vuelve a guardarla en Credenciales.`, `Este servidor ya no está en la lista de Puente. Crea una conexión con «Otro servidor».`, `El encabezado de autenticación de la conexión no es válido. Revísalo en Credenciales.`, or `El token de la conexión tiene caracteres no válidos. Revísalo en Credenciales.` | Yes, after the user fixes or recreates the connection. The tool was not called |
| `integration_unavailable` | OAuth connection: Puente cannot decrypt the saved account or encrypt the renewed one (`metadata.phase` is `connect`) | `No se pudo leer la cuenta conectada. Vuelve a conectarla en Credenciales.` | Yes, after the user reconnects the account. The tool was not called |
| `integration_unavailable` | OAuth connection: another run was renewing the same connection's token and Puente stopped waiting after about 10 seconds | `La cuenta conectada se está renovando. Inténtalo de nuevo en unos segundos.` | Yes, a few seconds later. The tool was not called |
| `integration_unavailable` | OAuth connection: the authorization server did not answer the token renewal | `El servidor de autorización no respondió. Inténtalo de nuevo en unos minutos.` | Yes, a few minutes later. The tool was not called |
| `integration_timeout` | The server did not answer before the tool call was sent | `El servidor MCP no respondió en {n} segundos.` | Yes: the tool was not called |
| `outcome_unknown` | Timeout or lost connection after the tool call was sent. `metadata.external_effect_unknown` is `true` | `El servidor MCP no respondió en {n} segundos. No se sabe si la herramienta alcanzó a ejecutarse.` | No: check the destination first. See [retry.md](retry.md#mcp-server-steps) |
| `result_too_large` | The server's response exceeds 2 MB | `La respuesta del servidor MCP supera el límite de 2 MB.` | The tool already ran. Change `arguments` to return less data; for a write tool, check the destination first |
| `mutation_not_allowed` with name `PreviewOperationBlocked` | **Ejecutar** in the step panel with a tool that the server does not mark `readOnlyHint: true` | `Al ejecutar solo este paso, Puente no llama herramientas que pueden cambiar datos. La herramienta se llama cuando ejecutas el workflow completo o cuando se activa.` | Run the whole workflow instead |

The messages never include the network error or the server's response body, so the same message covers a refused connection, an unknown domain, and a port that does not answer. A deleted connection, one from another team, or one with missing or unreadable secrets fails with `not_accessible` and the message of the other token connections, for example `Esta conexión fue eliminada, elige otra` or `A esta conexión le faltan datos, edítala o elige otra`; see [static-connections.md](static-connections.md#errors-at-run-time).

`GET /studio/integrations/mcp/connections/{connection_id}/tools` returns `422` with `{"detail": {"code": "<value>", "message": "<mensaje>"}}` for the same server failures. `detail.code` is the same value as the step error `value` in the table above (`needs_reauth`, `integration_unavailable`, `integration_timeout`, `invalid_reference`, `result_too_large`), and `detail.message` is the same message, including the OAuth renewal messages. For an OAuth connection, the endpoint also renews the token and repeats the listing once after a `401`. An incomplete or unreadable saved connection also returns `422` with `integration_unavailable` and the connection message. The endpoint returns `403` when the key lacks `resource:workflow:update`, and `404` when the connection does not exist, belongs to another team, or is not an `mcp-server` connection.

## Infrastructure

### E2B health check warning

- **Meaning:** A sandbox health check did not respond in time.
- **Where it appears:** Backend retry logs. It is not proof of a terminal workflow failure.
- **Fix:** Inspect the final execution status. The existing executor can retry this condition automatically.
- **Retry:** Do not start another workflow merely because a retry warning exists.
- **Contact Puente:** The execution remains stuck or ends in failure after repeated infrastructure warnings.

### `E2B_InfrastructureError` / `E2B_SDKError`

- **Meaning:** The legacy executor could not start a sandbox or communicate with its SDK before the script started.
- **Where it appears:** Error responses from the legacy executor. Do not label every new-engine sandbox exception with these names. A connection lost after the script started is `OutcomeUnknown`.
- **Fix:** Contact Puente if the failure persists. Include the exact message, execution ID, and time.
- **Retry:** First inspect completed steps and external actions. Infrastructure failure does not prove that no work occurred.

### `SandboxStartFailed`

- **Meaning:** Puente could not create the sandbox or upload the script after its own retries. The script did not start.
- **Fix:** Wait a few minutes. Contact Puente if it persists, with the execution ID and time.
- **Retry:** Safe to retry: the script never ran.

## Unknown outcome

### `OutcomeUnknown` / `NodeExecutionInterrupted` / `execution_outcome_unknown`

- **Meaning:** The connection with the sandbox was lost, or the worker stopped, after the script started. The script may have finished part or all of its work. Each engine uses one of these three names for the same situation.
- **Fix:** Check what the script already did: rows written, messages sent, forms submitted. For SQL Server queries the message asks the user to review the database.
- **Retry:** Puente does not retry these nodes automatically. Run again only after confirming that repeating the effects is safe.

## Browser resources

### `OutOfMemory`

- **Meaning:** The script used more than the sandbox's 2 GiB of memory and the process was stopped, or Python raised `MemoryError`.
- **Fix:** Close pages when they are no longer needed, open fewer tabs at once, or process fewer pages per run.
- **Retry:** Do not retry unchanged.

### `BrowserCrashed`

- **Meaning:** Chromium closed unexpectedly while the script was failing, almost always because memory ran out.
- **Fix:** Same as `OutOfMemory`. If the script finishes but stderr says Chromium closed processes for lack of memory, the result may be incomplete.
- **Retry:** Do not retry unchanged.

## Script results and time

### `ResultTooLarge` / `ContextTooLarge` / `InvalidResult`

- **Meaning:** The node result exceeds 2 MiB; the results of all nodes in the run would exceed 2 MiB; or the JSON contains `NaN` or `Infinity`.
- **Fix:** Return fewer fields, keep screenshots as JPEG with a quality setting, crop them, or replace non-finite numbers.
- **Retry:** Do not retry unchanged.

### `RunDeadlineExceeded`

- **Meaning:** Less than a minute remained in the run, so the node did not start.
- **Fix:** Move slow steps earlier, split the workflow, or reduce its work.
- **Retry:** Safe to retry: the script never ran.

### `ScriptSyntaxError` / `ScriptExitError`

- **Meaning:** The script does not compile (no sandbox was created), or it ended with a non-zero exit code without a Python exception. The message includes the last stderr line.
- **Fix:** Correct the script. Run the pre-save checker described in [headless-browser.md](headless-browser.md), or in [antibot-browser.md](antibot-browser.md) for `core.antibot_browser`.
- **Retry:** A syntax error is safe to retry after the fix. For an exit code, check what the script already did.

## Antibot browser

These errors come from `core.antibot_browser`; see
[antibot-browser.md](antibot-browser.md). Each one carries a `hint` with the
next step to try. Show the `hint` to the user instead of inventing another
fix. **Retry safe** means the script did not act on the site before the
failure, so running again repeats no action. It does not mean that an
unchanged run will succeed: correct the input or the condition first.

The first seven errors in the table happen before the browser opens: the
script did not run and no node credit was charged. The other errors happen
after the browser opened, and that run is charged 5 credits.

| Name | Meaning | Retry safe |
| --- | --- | --- |
| `InvalidNodeInput` | `pais_ip` or `reintentos_si_bloqueado` has a value outside its options. | Yes, after correcting the field |
| `CreditLimitExceeded` | The team's plan does not include the node, or no credits remain. | Yes, after adding credits or changing plan |
| `CreditCheckFailed` | Puente could not check the credits. | Yes |
| `RemoteBrowserBusy` | Every antibot browser is busy. | Yes, in a few minutes |
| `RemoteBrowserPlanLimit` | The selected IP country is unavailable right now. | Yes, with `pais_ip` set to `Automático` |
| `RemoteBrowserAccountLimit` | The antibot browser service reached its usage limit. | Yes, after Puente support resolves it |
| `RemoteBrowserUnavailable` | The remote browser is unavailable. | Yes, in a few minutes |
| `RemoteBrowserClosed` | The remote browser closed while the script ran. It may have acted. | No |
| `SitioBloqueadoAntesDeActuar` | The site blocked the browser before the script acted, after every configured session. | Yes |
| `SitioBloqueadoDespuesDeActuar` | The site blocked the browser after the script acted. The node did not retry. | No |
| `CloudflareNoPasoAntesDeActuar` | The Cloudflare check did not clear before the script acted, after every configured session. | Yes |
| `CloudflareNoPasoDespuesDeActuar` | The Cloudflare check did not clear after the script acted. The node did not retry. | No |
| `CaptchaNoResuelto` | `navegador.esperar_captcha(page)` timed out. Image and text captchas are not solved by this node. | No |
| `PeticionFueraDelNavegador` | The script used `page.request`, which leaves from the sandbox IP. | No: earlier clicks may have acted |
| `NavegadorNoSoportado` | The script opened Firefox or WebKit; this node uses only Chromium. | Yes, after using `p.chromium` |

For a block, suggest the site's country in `pais_ip`, `reintentos_si_bloqueado`
set to `"2"`, a few seconds between pages, and reads before clicks and forms.
For an error that is not retry safe, the user must check the screenshot and
what the script already did before running it again. See
[retry.md](retry.md) for execution retries.

A Playwright `TimeoutError` keeps its name and comes from the user's script.
In this node it carries a `hint`: the site may have loaded the page without
the expected data because it distrusted the browser. Check the screenshot and
choose the site's country in `pais_ip`.

## Internal coordination

These messages were found in backend logs. Do not promise they appear in the
user interface or execution-detail response. They can be secondary errors.

### `step_has_active_owner`

- **Meaning:** A request tried to claim a step that another worker still owns.
- **Fix:** Check whether the execution is still progressing. Contact Puente if it remains stuck.
- **Retry:** Do not start a second run while the original remains active. Search for an earlier failure before treating this as the root cause.

### `step_ownership_lost`

- **Meaning:** A worker's step ownership expired or changed before an update.
- **Fix:** Contact Puente with the execution ID and time. Users cannot repair worker ownership through definition edits.
- **Retry:** Check the final status and completed actions first.

### `execution_not_active`

- **Meaning:** A request tried to continue a terminal, cancelled, or expired execution.
- **Fix:** Inspect the original failure and final status. This message alone does not identify why the execution stopped.
- **Retry:** Do not resume it through internal endpoints. Review completed actions before a separate, explicitly requested run outside this skill.
