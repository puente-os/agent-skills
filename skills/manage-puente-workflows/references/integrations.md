# Puente workflow integrations

Use this reference before configuring a connection-backed workflow node. It is
the index of supported integrations and the single source of truth for the
shared connection lifecycle. After selecting a provider, read only that
provider's reference for its endpoints, verification rules, and node contracts.

## Contents

- Supported integrations
- Authentication and scope
- List saved team credentials
- Public connection record
- Connection-first interaction
- Reuse an existing connection
- Create a new connection
- Disconnect
- Add another integration

## Supported integrations

| Integration | Action prefix | Connection provider | Ready condition | Provider reference |
|---|---|---|---|---|
| Gmail | `gmail.*` | `gmail` | Public status is `active` | [gmail.md](gmail.md) |
| Google Sheets | `google_sheets.*` | `google-sheets` | Public status is `active`, then spreadsheet access succeeds | [google-sheets.md](google-sheets.md) |
| Google Drive | `google_drive.*` | `google-drive` | Verification returns public status `active`; browse the intended resource to check access | [google-drive.md](google-drive.md) |
| Google Calendar | `google_calendar.*` | `google-calendar` | Primary-calendar verification returns public status `active`; check access to the intended calendar separately | [google-calendar.md](google-calendar.md) |
| Google Analytics (GA4) | `google_analytics.*` | `google-analytics` | Account verification returns public status `active`; property access remains separate | [google-analytics.md](google-analytics.md) |
| Google Ads | `google_ads.*` | `google-ads` | Account verification returns public status `active`; customer and campaign access remain separate | [google-ads.md](google-ads.md) |
| Google Docs | `google_docs.*` | `google-docs` | Account verification returns public status `active`; document access remains separate | [google-docs.md](google-docs.md) |
| Google BigQuery | `google_bigquery.*` | `google-bigquery` | Account verification returns public status `active`; dataset/table permissions remain separate | [google-bigquery.md](google-bigquery.md) |
| Facebook Lead Ads | `facebook_lead_ads.new_lead` | `facebook-lead-ads` | `active`, then selected Page and Forms are accessible | [facebook-lead-ads.md](facebook-lead-ads.md) |
| Outlook | `outlook.*` | `outlook` | Inbox verification returns public status `active` | [outlook.md](outlook.md) |
| Shopify | `shopify.*` | `shopify` | Public status is `active`, then a prebuilt read action or `{ shop { name } }` succeeds | [shopify.md](shopify.md) |
| SAP Business One | `sap_b1.*` | `sap-b1-service-layer` | Public status is `active`, then a small `sap_b1.get_records` read succeeds | [sap-b1.md](sap-b1.md) |
| Servidor MCP | `mcp.call_tool` | `mcp-server` | Public status is `active`, then `GET /studio/integrations/mcp/connections/{connection_id}/tools` returns `200` | [mcp.md](mcp.md) |
| Token connections (Bsale, WhatsApp, ElevenLabs, Granola, OpenRouter, Zendesk, WooCommerce, SQL Server) | Catalog `connection_provider` | `bsale`, `whatsapp`, `elevenlabs`, `granola`, `openrouter`, `zendesk`, `woocommerce`, `sqlserver` | Public status is `active` | [static-connections.md](static-connections.md) |

Do not infer a connection provider or route from an action prefix. A provider
must be documented here and in its provider reference before this skill uses
its connection endpoints. This index does not override live availability:
require each requested node in authenticated `GET /workflows/integrations` and
the public OpenAPI action catalog before saving it.

## Authentication and scope

Use `X-API-Key: <STUDIO_KEY>` for every documented connection request. The
Studio key supplies company, team, and user identity. Never put it in a
published application, a URL, or a report, and never send or infer another
`equipo_id`.

Connection records and identifiers are scoped to the Studio key's team.
`connection_id` is an opaque Puente identifier, not an account email, provider
token, provider connection ID, or workflow reference. Never expose underlying
provider credentials or private identifiers.

## List saved team credentials

Call `GET /studio/integrations/connections` once for the whole team. To filter
by provider, use `?provider=<connection_provider>`. If an unfiltered request
fails because the API requires `provider`, ask which provider to list.
Show the records in `data`
as a table with provider, display name, account and status. Omit hidden values.
Keep connection IDs internal. Report an empty list only after a successful
request. Show inactive connections in the inventory and offer only `active`
connections for use. Do not create authorization links during discovery.

## Public connection record

The documented connection list and read operations return public records with:

- `connection_id`: opaque identifier placed literally in a workflow node;
- `provider`: documented connection provider;
- `display_name`: human-facing connection label;
- `provider_identity`: connected account email when available, otherwise
  `null`;
- `status`: public readiness state;
- `can_reconnect`: optional permission to offer recovery for this record;
- `team_id`;
- `created_at`;
- `updated_at`.

Use only these public fields. Do not request or derive hidden provider data.

## Connection-first interaction

For Facebook Lead Ads, first select a permitted Meta app as described in
[facebook-lead-ads.md](facebook-lead-ads.md), then discover accounts for that
app. Use its provider-specific routes and subscription rules. The shared
connection read, verify, and disconnect routes below do not apply to Facebook.

For Shopify, the user creates and manages the connection in the Puente web
editor. The Studio key only lists Shopify connections; read, verify,
disconnect, and connect-link routes do not apply. Follow
[shopify.md](shopify.md).

For token connections, the user creates, edits, and deletes connections in
**Credenciales** in the Puente web app. The Studio key only lists them. Never
take API keys, tokens, or passwords in the chat. Follow
[static-connections.md](static-connections.md).

Before creating a new connection:

1. Call the selected provider's documented connection-list route.
2. Keep only records whose public `status` is exactly `active`.
3. Present each ready connection as `<display_name> — <provider_identity>`.
4. If `provider_identity` is `null`, show only `display_name`; never invent an
   email.
5. Number the choices when useful and retain each opaque `connection_id` behind
   its displayed choice.
6. Ask whether the user wants an existing connection or a new one.
7. Create an authorization link only after the user chooses a new connection;
   never create one preemptively.

Do not present `needs_reauth` or `not_accessible` connections as ready. Report
their state separately when useful. If there are no active connections, say so
and offer recovery when available.

## Reconnect a saved connection

1. Read `GET /studio/integrations/connections?provider=<connection_provider>`
   with the team's Studio key. Offer recovery only for `needs_reauth` with
   `can_reconnect: true`. If the field is absent or false, direct the user to
   **Credenciales**.
2. Wait for an explicit request in private chat. Ask the user to select one
   account if the choice is ambiguous. Keep its ID and visible identity.
3. Call `POST /studio/integrations/connections/{connection_id}/reconnect` once
   with no body. Check the returned ID before sharing the Puente `connect_link`
   and `expires_at`. The link is single-use and valid for at most 24 hours.
   Never log it or save it in a workflow.
4. Ask the user to authorize the same account in Puente and reply when done.
   Then list the provider again and apply its verification rules. Confirm
   success only for the same ID with `active` status and matching visible
   identity. Report any mismatch or incomplete verification. Keep workflow
   references intact. Do not replace the connection or rerun the workflow.

If access is denied or recovery is unsupported, direct the user to
**Credenciales**. Do not poll or retry automatically. After failure, expiry,
or cancellation, issue another link only on request. It invalidates the old one.

## Reuse an existing connection

After the user selects a connection:

1. Read it again through the provider's documented connection-read route.
2. Continue only while its public status remains `active`.
3. Apply any additional provider verification from its reference.
4. Save its opaque `connection_id` literally in the integration node; it does
   not support workflow-value interpolation.

## Create a new connection

After the user explicitly chooses a new connection:

1. Ask for an optional human-facing `display_name` when useful.
2. Call the provider's documented connect-link endpoint once.
3. Show the returned short-lived `connect_link` without logging it.
4. Ask the user to complete authorization and reply when finished.
5. Do not poll or change a workflow while waiting.
6. Read the returned `connection_id` after the user replies.
7. Continue only when its public status is `active` and any provider-specific
   verification succeeds.

Link creation alone does not establish a usable connection. Do not create
another link automatically after an interrupted request.

## Disconnect

Disconnect only when the user explicitly requests it. Use the selected
provider's documented route. A failed verification or workflow action does not
authorize disconnection or replacement.

Deleting a connection deactivates the active workflows that use it and emails
their creators. Tell the user this before disconnecting.

## Add another integration

Before adding another provider to this index:

1. Confirm its public provider name and Studio connection routes.
2. Document its public connection response and readiness states.
3. Define any provider-specific verification.
4. Add its action prefix and provider reference to the table above.
5. Confirm every documented node through the authenticated integration catalog
   and public OpenAPI action contract.
6. Add focused checks for existing-connection reuse and new authorization.

Never invent provider names, routes, response fields, or readiness semantics.
