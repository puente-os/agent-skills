---
name: manage-puente-workflows
description: Manage Puente workflows and agents with a Puente Studio credential. Use to inspect or version definitions, change saved status or kind, configure connection-backed integrations, write Python, headless browser, or antibot browser code nodes and field formulas, diagnose workflow errors from execution history, or retry one failed execution or a batch from the failed step or from the start, or continue saved executions on a newer version when the configured API supports it. Disclose automatic webhook and scheduling effects, require explicit activation confirmation, and obtain authorization for the selected retry strategy and possible duplicate effects.
---

# Manage Puente Workflows

Manage saved workflow definitions, including agents, and retry failed executions for the team attached to the configured Studio credential. Use only the retry or continuation procedures below to start a linked execution. Do not call general run, trigger, webhook, schedule, or deletion endpoints. Reading execution history and execution details is allowed for diagnosis. Account for lifecycle side effects performed automatically by the Puente API during definition writes.

## Diagnose a workflow error

For a failed or stuck workflow, read [references/troubleshooting.md](references/troubleshooting.md), then the matching entry in [references/errors.md](references/errors.md). Explain the message, likely cause, user action, and retry conditions. Distinguish API responses and saved step errors from internal log messages.

When `BASE_URL` and `STUDIO_KEY` are available, read the evidence yourself: list the workflow's recent executions, then read the failed or stuck execution in detail. Follow the read-only execution history contract in [references/api.md](references/api.md#execution-history). Without configuration, interpret the error details the user supplies. Diagnosis alone does not authorize a retry.

## Webhook response mode

For webhook setup, sync/async conversion, or a webhook deadline failure, read [references/webhooks.md](references/webhooks.md). A `WEBHOOK_RESPONDER` node selects synchronous mode, even when it sends an early acknowledgement. A workflow without a responder uses asynchronous acceptance. The `sync_webhook_id` field names the endpoint; it does not select the mode.

## Retry failed executions

For a requested retry from the failed step or from the start, read [references/retry.md](references/retry.md). Use the configured Studio key with `X-API-Key` for eligibility, retry, and result reads; never request a user JWT. Check the configured API's availability and the selected execution's eligibility. Explain which steps will run and the possible duplicate effects, then obtain authorization for that execution and strategy unless the user has already given it with those effects understood. Send one retry request and verify the linked execution through execution-detail reads. Do not treat `202` as completion or retry another failure automatically.

For a requested batch retry, read [references/batch-retry.md](references/batch-retry.md). Use the dedicated batch API rather than a loop of single retries. Keep each batch within one workflow and one original version. Inspect the frozen selection before submission, reuse existing authorization when sufficient, and track the returned batch ID and linked executions. Batch status remains available to agents even when the frontend returns to ordinary history.

For a requested continuation on a newer saved version, read [references/continuation.md](references/continuation.md). Keep the source version filter separate from the target version to execute. Review the server's reuse plan, submit the authorized selection, and verify linked executions and provenance. Continuation has its own API; it is not a retry strategy.

## Agents are workflows

An agent is a workflow whose `kind` is `"agent"`. It shares versions, execution, webhooks, schedules, permissions, and every endpoint in this skill with ordinary workflows; `kind` only places it in the **Agents** section instead of **Workflows**.

- Use `agent` when the user wants something that converses with customers or the team and answers with AI around an agent step (`node_type` `AGENT` or `AGENT_ADVANCED`).
- Use `workflow` when the user wants fixed steps that connect tables and integrations.
- Ask when the request is ambiguous. A new workflow without `kind` is saved as `workflow`, even if its graph looks like an agent.

Read the "Agents and workflows" section of [references/api.md](references/api.md) before creating an agent or changing a kind.

## Read configuration

For supported API requests, use already-exported `BASE_URL` and `STUDIO_KEY` values or read them from the current project's ignored `.env` file. Never read configuration from the installed marketplace or plugin-cache directory. Stop the API operation if either value is missing or still contains a placeholder. You can still explain supplied error details.

Authenticate every request with:

```http
X-API-Key: <STUDIO_KEY>
```

Never print the key, place it in a URL, write it into generated source code, or include it in reports.

## Load the contract

Read [references/api.md](references/api.md) before preparing a workflow-definition request. Read [references/nodes.md](references/nodes.md) before creating or changing `nodes`, `edges`, node inputs, or cross-node references. Read [references/expressions.md](references/expressions.md) before writing a date, time, or unique ID into a node input, or when a save or activation returns expression codes.

For any connection-backed integration, first read [references/integrations.md](references/integrations.md). Then read only the selected provider reference: [references/gmail.md](references/gmail.md) for Gmail, [references/google-sheets.md](references/google-sheets.md) for Google Sheets, [references/google-drive.md](references/google-drive.md) for Google Drive, [references/google-calendar.md](references/google-calendar.md) for Google Calendar, [references/google-analytics.md](references/google-analytics.md) for Google Analytics (GA4), [references/google-ads.md](references/google-ads.md) for Google Ads, [references/google-docs.md](references/google-docs.md) for Google Docs, [references/google-bigquery.md](references/google-bigquery.md) for Google BigQuery, [references/outlook.md](references/outlook.md) for Outlook, [references/shopify.md](references/shopify.md) for Shopify, [references/sap-b1.md](references/sap-b1.md) for SAP Business One, [references/mcp.md](references/mcp.md) for an external MCP server, or [references/static-connections.md](references/static-connections.md) for token connections (Bsale, WhatsApp, ElevenLabs, Granola, OpenRouter, Zendesk, WooCommerce, SQL Server). For Facebook Lead Ads, read [references/facebook-lead-ads.md](references/facebook-lead-ads.md); select the Meta app before the account, Page, and Forms. Do not load every provider reference when only one integration is involved. Use only the public HTTP methods and paths documented in those references.

## Choose an operation

- List saved workflows and agents: call `GET /workflows/?all_versions=false`, which returns the latest version of each group. Both come back together; filter by `kind` when the user asks for only one of them.
- Inspect a saved version or stable group: call `GET /workflows/{id}` with the version `id`, or with the `scenario_group_id` to read the latest version. It returns the complete definition.
- View or choose between versions: call `GET /workflows/groups/{scenario_group_id}/versions` and page with `before_version`. It returns version metadata without `nodes` or `edges`. Then read only the chosen version with `GET /workflows/{id}`; never walk every version requesting each definition.
- Only request full team history when the user explicitly needs every version across workflows. First confirm pagination support as described in [List](references/api.md#list). Use `GET /workflows/?all_versions=true&page_size=20` and follow `next_cursor`. Never send `all_versions=true` without `page_size`. On `400 workflow_pagination_required`, correct the request before retrying.
- List a workflow's recent executions: call `GET /workflows/{scenario_id}/executions` with any version `id` of that workflow.
- Read one execution's status, steps, errors, and logs: call `GET /workflows/executions/{execution_id}`.
- Check retry eligibility or retry a failed execution: read [references/retry.md](references/retry.md); use `GET` or `POST /workflows/executions/{execution_id}/retry` with the Studio key.
- Select, review, submit, or track a retry batch: read [references/batch-retry.md](references/batch-retry.md); use the Studio key for every batch endpoint.
- Discover valid node types: call `GET /workflows/integrations`.
- Write or fix a field formula (`now`, `today`, `format_date`, `uuid`): read [references/expressions.md](references/expressions.md), preview it with `POST /workflows/expressions/evaluate`, and list functions with `GET /workflows/functions`.
- Build a Python, headless browser, or antibot browser step: read [references/nodes.md](references/nodes.md), [references/headless-browser.md](references/headless-browser.md) for a browser, and [references/antibot-browser.md](references/antibot-browser.md) when `core.antibot_browser` is in the live catalog and the site blocks the headless browser.
- List saved team credentials with `GET /studio/integrations/connections`. See [references/integrations.md](references/integrations.md) for display, selection, and recovery of saved connections. If the API requires a provider, ask which provider to list. Read the provider reference before using a connection.
- Connect Gmail or build a Gmail mail action or New Email trigger: read [references/integrations.md](references/integrations.md), then [references/gmail.md](references/gmail.md).
- Connect Google Sheets, list workbook tabs with `google_sheets.list_worksheets`, or build a Sheets node: read [references/integrations.md](references/integrations.md), then [references/google-sheets.md](references/google-sheets.md).
- Connect Google Drive, select a file or folder, or build a Drive node: read [references/integrations.md](references/integrations.md), then [references/google-drive.md](references/google-drive.md).
- Connect Google Calendar or build event search, create, or update nodes: read [references/integrations.md](references/integrations.md), then [references/google-calendar.md](references/google-calendar.md).
- Connect Google Analytics (GA4) or build a Generate Report node: read [references/integrations.md](references/integrations.md), then [references/google-analytics.md](references/google-analytics.md).
- Connect Google Ads or build Search (GAQL daily reports), Get Campaign, Get Campaign Metrics, Create Campaign (budget, ad groups, ads and keywords), Update Campaign Budget, Manage Campaign Products (Shopping and Performance Max), or Update Campaign Status (enable or pause) nodes: read [references/integrations.md](references/integrations.md), then [references/google-ads.md](references/google-ads.md).
- Connect Google Docs or build Get Document or Insert Text nodes: read [references/integrations.md](references/integrations.md), then [references/google-docs.md](references/google-docs.md).
- Connect Google BigQuery or build List Tables or Insert Rows nodes: read [references/integrations.md](references/integrations.md), then [references/google-bigquery.md](references/google-bigquery.md).
- Connect Outlook, send or reply with attachments, prepare an unsent reply draft in the original thread, or build new-email nodes: read [references/integrations.md](references/integrations.md), then [references/outlook.md](references/outlook.md).
- Connect Shopify or build Shopify nodes (prebuilt order, fulfillment, product, draft order, and discount actions, or the GraphQL node): read [references/integrations.md](references/integrations.md), then [references/shopify.md](references/shopify.md).
- Build a node that has a `connection_id` credential input (Bsale, WhatsApp, ElevenLabs, Granola, OpenRouter, Zendesk, WooCommerce, SQL Server): read [references/integrations.md](references/integrations.md), then [references/static-connections.md](references/static-connections.md). Choose a saved connection; never take tokens in the chat.
- Read SAP Business One data with `sap_b1.get_records` (Service Layer entities or exposed SQL views with OData options) or `sap_b1.run_sql_query` (an existing saved query): read [references/integrations.md](references/integrations.md), [references/static-connections.md](references/static-connections.md), then [references/sap-b1.md](references/sap-b1.md).
- Call one tool of an external MCP server in a workflow with `mcp.call_tool`, or list a saved connection's tools with `GET /studio/integrations/mcp/connections/{connection_id}/tools`: read [references/integrations.md](references/integrations.md), [references/static-connections.md](references/static-connections.md), then [references/mcp.md](references/mcp.md). Use the node for deterministic calls, not to explore the server or test a tool.
- Set up Facebook Lead Ads for an external user, connect an account, or build a New Lead trigger: read [references/facebook-lead-ads.md](references/facebook-lead-ads.md). Select the permitted Meta app first, then its account, Page, and Forms.
- Create a workflow: call `POST /workflows/` with a complete JSON definition and acknowledged automatic service effects.
- Create an agent: call `POST /workflows/` the same way with `"kind": "agent"` and an `AGENT` or `AGENT_ADVANCED` node as its agent step. Without `kind`, the new group is a workflow.
- Update a definition: call `POST /workflows/` with the stable `scenario_group_id`, a complete JSON definition, and acknowledged automatic service effects.
- Turn a workflow into an agent or an agent into a workflow: call `PUT /workflows/groups/{scenario_group_id}/kind` with `{"kind": "agent"}` or `{"kind": "workflow"}` after the user confirms the target kind. It changes every version and never alters the graph. Changing to `agent` without an `AGENT` or `AGENT_ADVANCED` node returns `422 Necesita un paso de agente`.
- Change saved status: call `PUT /workflows/{scenario_id}/status` with the latest version `id` (`is_latest=true`); an older version returns `409`. Activating requires separate explicit confirmation.
- Retry an existing failed execution: use the retry procedure. Starting an unrelated run or deleting a workflow is outside this skill. Deleting the current version of an active workflow with several versions returns `409`; it must be deactivated first.

## Before changing a definition

1. Inspect the current saved definition through `GET /workflows/{scenario_group_id}`, which returns the latest version, or `GET /workflows/{id}` for a specific version.
2. Validate every `node_id` through `GET /workflows/integrations`; never invent node types. When the request involves node-level code, inspect `GET /openapi.json` too: `script_code` is a persisted `WorkflowNode` field, not an integration `inputs` field.
3. Preserve the complete `nodes` and `edges` arrays when creating a new version.
4. Default new definitions and versions to `draft` unless the user explicitly requests another saved status.
5. Explain that `POST /workflows/` automatically generates or inherits Puente webhook metadata. This can expose a fixed Puente webhook endpoint even while the workflow remains a draft. Saving an active definition with a `trigger.schedule` node also creates or updates its schedule. Saving a `gmail.new_email` node can create or renew a Gmail watch even in draft; read [references/gmail.md](references/gmail.md). Saving an `outlook.new_email` node can create or renew a Microsoft subscription even in draft; read [references/outlook.md](references/outlook.md). Saving `facebook_lead_ads.new_lead` can add a Page lead subscription even in draft; read [references/facebook-lead-ads.md](references/facebook-lead-ads.md).
6. Obtain explicit user confirmation of those effects before sending a create/version request.
7. If any create/version payload uses `status: "active"`, obtain separate explicit confirmation of activation.
8. Show the intended HTTP method, path, and JSON body without sending it when the requested change is ambiguous or needs confirmation.
9. When inputs contain formulas, preview each one with `POST /workflows/expressions/evaluate` and fix every error first.
10. Send the mutation once. If the response is interrupted, read the saved state instead of retrying automatically.
11. Read the saved definition back with `GET /workflows/{id}` using the `id` returned by the write, or the `scenario_group_id` for the latest version, and verify identifiers, version, team, and status. Report expression items in `validation_warnings`; a draft saves with formula errors there, and they block activation.

This is the concrete behavior previously described as “guard writes”: inspect, preview when needed, write once, and verify. It is an agent safety procedure, not an API feature.

## Preserve version semantics

Treat `scenario_group_id` as the stable workflow identity and `id` as one saved version.

- Omit `scenario_group_id` to create a new workflow at version 1.
- Include the existing `scenario_group_id` to create the next version. The version inherits the group's `kind`; a `kind` in that payload is ignored.
- Send every node and edge on each new version; never send a partial patch.
- Save both identifiers from the response.
- Expect the new version to have `is_latest=true`.

The Studio credential is bound to one team. Omit `equipo_id` to use that team. Never attempt another team ID.

## Build workflow URLs

Treat the configured API origin as the source of truth. The only supported
origins for user-facing webhook links are:

- Production: `https://api.puente.xyz`
- Staging: `https://staging.puente.xyz`

After a successful create or version write and read-back:

1. Use `sync_webhook_id` to build the Puente webhook endpoint as
   `{api_origin}/workflows/webhook/{sync_webhook_id}`.
2. Prefer that derived endpoint over the response's legacy `webhook_url`.
3. Never rewrite the endpoint to another webhook host or report a webhook
   subdomain. If the configured origin is not one of the two supported origins,
   do not invent or expose an external webhook URL.
4. Distinguish the webhook endpoint from the workflow editor URL. They serve
   different purposes.
5. For production only, build the frontend editor URL as
   `https://app.puente.xyz/workflows/{scenario_group_id}/edit`, or
   `https://app.puente.xyz/agentes/{scenario_group_id}/edit` when `kind` is
   `"agent"`, and show it as a clickable link. The UUID is the stable
   `scenario_group_id`, not the saved version `id`.
6. For staging, report the Puente staging webhook endpoint when available, but
   do not invent a staging frontend host or substitute the production editor
   URL unless a current public contract documents that mapping.

If `sync_webhook_id` or `scenario_group_id` is absent, state that the
corresponding URL could not be derived instead of guessing.

## Distinguish management from execution

Use execution-history reads for diagnosis and the dedicated retry or continuation routes for an authorized operation on saved executions. Do not call general execution-start, trigger, webhook, cron, schedule, or run endpoints. The Puente API manages schedules from definition writes, including those made with a Studio credential, so no separate cron call is needed.

Definition management can still change runtime eligibility:

- Creating or versioning causes the automatic webhook and metadata behavior described above.
- Saving a `gmail.new_email` definition can create or renew a Gmail watch even in draft. Activation enables automatic execution for new Inbox mail; see [references/gmail.md](references/gmail.md).
- Saving an `outlook.new_email` definition can create or renew a Microsoft subscription even in draft. Activating it enables automatic execution for new Inbox mail; see [references/outlook.md](references/outlook.md).
- Saving a `facebook_lead_ads.new_lead` definition can add the app's Page `leadgen` subscription even in draft. Activating it enables automatic execution for matching leads; see [references/facebook-lead-ads.md](references/facebook-lead-ads.md).
- Saving `status: "active"` does not execute immediately, but it enables existing external triggers or webhooks to execute that workflow. Saving or activating a definition with a `trigger.schedule` node creates or updates its schedule; see the schedule rules in [references/api.md](references/api.md).

Require explicit user confirmation for every transition or create/version payload that saves an active status. Never describe activation as inert metadata.

## Protected table values in workflows

The `Puente -> Query / Leer Datos` node may expose the real values of columns
created with `encrypt_at_rest: true`, but only when its **live catalog** exposes
the optional boolean input `decrypt_encrypted_fields` and the workflow author
explicitly sets it to `true`.

- The default is `false`: a table query receives the opaque `kms:v1:...`
  ciphertext, exactly like the Studio table API.
- With `true`, the backend reads the permitted table rows, then decrypts only
  protected columns included by the query's `fields` projection. The stored
  table row remains encrypted.
- The real values become normal workflow output: later nodes may use them and
  authorized workflow-history readers may see them. This is intentional, so
  explain it and obtain explicit confirmation before saving a definition that
  enables it.
- Do not claim this protects a value from a later HTTP, agent, webhook, or
  integration node. Such a node can intentionally disclose normal workflow
  output.
- Keep the projection and `limit` narrow. More than 1,000 protected non-null
  cells, KMS unavailability, or one invalid ciphertext fails the entire query
  node with `Failed to decrypt`; no partial result is available.
- Protected columns remain unavailable for filters, sorting, grouping,
  aggregation, and Top-N even when decryption is enabled. The system creates a
  metadata-only audit event and does not put the plaintext in application logs.

Never use this as an excuse to invent a Studio table-reveal endpoint or to
place plaintext inside published application code. The Studio table API,
public table APIs, and ordinary table reads remain ciphertext-only.

## Code nodes

The live integration catalog controls a node's `inputs` object. It does not
describe every persisted `WorkflowNode` field. In the public OpenAPI contract,
`script_code` is a top-level field on `WorkflowNode`, so an empty
`input_schema` for a code node does **not** mean that it cannot receive a
script. Every catalog node whose `node_type` is `CODE` accepts `script_code`:
`core.python_code` for plain Python, `core.headless_browser` for Python with
Playwright and Chromium, and `core.antibot_browser` for the same synchronous
Playwright script on a remote browser for sites that block the headless one.
The antibot node costs 5 credits per run and appears only when the live catalog
lists it.

For a requested code step, validate the node through the live catalog,
validate `script_code` through `GET /openapi.json`, and save the code as the
node's top-level `script_code` field—not inside `inputs`. Read data from
earlier nodes through `contexto["context_key"]`, never with `{{ }}` inside the
code, and print only the final JSON to stdout. Read
[references/nodes.md](references/nodes.md) for these rules.

When the user needs to open web pages, fill forms, or capture a page, read
[references/headless-browser.md](references/headless-browser.md) before
writing the script. When the site blocks that browser and the catalog lists
`core.antibot_browser`, read
[references/antibot-browser.md](references/antibot-browser.md) instead. Run the
guide's pre-save check, save the workflow inactive, and ask the user to test
the node with **Ejecutar** before proposing activation.

## Report results

Report the HTTP outcome and these non-secret fields:

- `id`
- `scenario_group_id`
- `version`
- `is_latest`
- `kind`
- `status`
- `equipo_id`
- `sync_webhook_id` when returned
- `schedule.state`, with `reason` or `error_code` when present, after `POST /workflows/` or `PUT /workflows/{scenario_id}/status`

After a successful complete workflow create, also report:

- The Puente webhook endpoint derived from the configured API origin and
  `sync_webhook_id`, when both are valid.
- The production frontend editor URL derived from `scenario_group_id` when the
  configured origin is `https://api.puente.xyz`.

Label these links clearly so the user is not given a webhook endpoint when they
ask to open the workflow project in the frontend.

Preserve API error status and detail. Do not expose request headers or credentials.
