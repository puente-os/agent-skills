# Token connections

Use this reference for nodes whose catalog entry has a `connection_provider`
that stores API keys, tokens, or database credentials instead of OAuth. Read
[integrations.md](integrations.md) first for the shared scope and public
connection record.

## Contents

- Supported providers
- Identify a token-connection node
- List and choose a connection
- No connection yet
- Configure the node
- Errors at run time
- Edit or delete a connection

## Supported providers

| Provider | `connection_provider` | Stored fields |
|---|---|---|
| Bsale | `bsale` | Access token |
| WhatsApp | `whatsapp` | Access token, optional WABA ID |
| ElevenLabs | `elevenlabs` | API key |
| Granola | `granola` | API key |
| OpenRouter | `openrouter` | API key |
| Zendesk | `zendesk` | Subdomain, email, API token |
| WooCommerce | `woocommerce` | Store URL, consumer key, consumer secret |
| SQL Server | `sqlserver` | Server, port, database, username, password, encryption |
| SAP Business One | `sap-b1-service-layer` | Service Layer URL, company database, username, password, certificate validation. See [sap-b1.md](sap-b1.md) |
| Servidor MCP | `mcp-server` | Catalog server, «Otro servidor», or «Otro servidor con OAuth», server URL, authentication header, token (required with a catalog server that uses a token), OAuth account. See [mcp.md](mcp.md) |

## Identify a token-connection node

In authenticated `GET /workflows/integrations`, a token-connection node has:

- `connection_provider` set to one of the providers above;
- an optional `connection_id` input of type `credential` with
  `supports_references: false`;
- secret inputs, such as `access_token` or `api_key`, marked optional.

Use the live catalog as the source of truth. Do not infer the provider from the
action prefix; for example, `mssql.*` nodes use `sqlserver`.

## List and choose a connection

1. Call `GET /studio/integrations/connections?provider=<connection_provider>`
   with the Studio key.
2. Keep only records whose public `status` is exactly `active`.
3. Present each as `<display_name>`, adding `provider_identity` when it is not
   `null` (for example, the Zendesk subdomain or WooCommerce store URL).
4. Ask the user which connection to use. Do not choose silently when more than
   one is active.

The list returns public fields only. Token values are never returned, and the
Studio key cannot read them.

## No connection yet

If no active connection exists, tell the user to create one in the Puente web
app, in **Credenciales** → **Agregar conexión**, and to reply when done. Then
list again.

Never ask the user to paste an API key, token, or password in the chat, and
never write one into node inputs, workflow values, code, or reports. The Studio
key cannot create token connections.

## Configure the node

- Put the chosen opaque `connection_id` literally in the node's `connection_id`
  input. It cannot come from a workflow value or a reference to another node.
- Leave the node's secret inputs empty. At run time, Puente injects the saved
  values from the connection, and they take precedence over typed values.
- Fill the remaining non-secret inputs from `input_schema` as usual.
- Do not combine a connection with custom code: a node with a non-empty `code`
  input fails when it also has `connection_id`. Remove the code, or ask the
  user how to proceed.

Execution history keeps only `connection_id`; the secrets are not stored there.

## Errors at run time

When an execution step fails because its connection was deleted, is
incomplete, or cannot be decrypted, report the error message and ask the user
to check the connection in **Credenciales**. Do not replace the connection with
tokens typed into the node.

## Edit or delete a connection

The user edits and deletes token connections in **Credenciales**. The Studio
key can only list them; the shared read, verify, and disconnect routes return
`404` for these providers.

Deleting a connection deactivates the active workflows that use it and emails
their creators. Tell the user this before they delete a connection.
