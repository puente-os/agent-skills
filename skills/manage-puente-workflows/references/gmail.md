# Gmail workflow actions and triggers

## Contents

- Discover the live contract
- Gmail connection behavior
- New email trigger
- Editor behavior
- Shared input rules
- Normalized message output
- Send email
- Find email
- Get attachment
- Create draft
- Get sent message

## Discover the live contract

Do not treat this reference as an authoritative action registry. Before saving a Gmail node:

1. Call authenticated `GET /workflows/integrations`. This is the saved/selectable node catalog and its editor input schema.
2. Read public `GET /openapi.json`, including `components.schemas.WorkflowNode`, `components.schemas.ScenarioCreate`, and the top-level `x-puente-integration-actions[node_id]` entry.
3. Require the exact same `node_id` in both surfaces. Do not save a node that appears only in one.
4. Build `inputs` from the current action contract. Gmail input models reject additional properties, including extra properties in an attachment object.

The OpenAPI action entry supplies `action_name`, `mutates`, `manual_execution_allowed`, `input_schema`, `output_schema`, and `vue_input_schema`. `mutates` means the action writes Gmail state. `manual_execution_allowed` means the editor may run that node standalone; it does not authorize this management skill to call execution, trigger, webhook, schedule, or other non-public endpoints.

The production schema can be cross-checked at `https://api.puente.xyz/openapi.json`. The authenticated integrations catalog still controls which nodes are currently selectable for the Studio key's environment.

## Gmail connection behavior

First follow the shared discovery, selection, readiness, and authorization flow
in [integrations.md](integrations.md). Gmail uses:

- action prefix `gmail.*`;
- connection provider `gmail`;
- `GET /studio/integrations/connections?provider=gmail` to list connections;
- `GET /studio/integrations/connections/{connection_id}?provider=gmail` to read
  one connection;
- `DELETE /studio/integrations/connections/{connection_id}?provider=gmail` to
  disconnect only when requested.

An existing Gmail connection is ready when its public status is `active`. There
is no Gmail variant of the Studio spreadsheet-verification request; do not call
`/verify` for Gmail.

Only after the user chooses a new Gmail connection, create its link:

```http
POST /studio/integrations/gmail/connect-link
X-API-Key: <STUDIO_KEY>
Content-Type: application/json

{"display_name":"Support Gmail"}
```

The body is optional. `display_name` is an optional human-facing label of at
most 120 characters. The response contains:

- `connection_id`: opaque Puente identifier for this team-scoped connection;
- `connect_link`: short-lived authorization URL;
- `expires_at`: time at which that authorization link expires.

After link creation, return to the shared flow in [integrations.md](integrations.md).
A Gmail connection may report `needs_reauth` or `not_accessible`; do not present
either state as ready. A requested disconnect succeeds with `204 No Content`.

## New email trigger

Use `gmail.new_email` only when both live catalogs expose it. It monitors new
Inbox messages for the selected Gmail account. Its only input is a literal
Puente connection UUID in `connection_id`; workflow references are not allowed.
A definition can contain at most one Gmail New Email trigger. Do not add search,
label, folder, polling interval, or Pub/Sub fields to its inputs.

```json
{
  "label": "new_mail",
  "node_id": "gmail.new_email",
  "inputs": {
    "connection_id": "11111111-1111-4111-8111-111111111111"
  },
  "on_error": "stop",
  "index_position": null
}
```

This is a node fragment. Use [api.md](api.md) and [nodes.md](nodes.md) for a
complete definition and edges. At runtime the trigger places the normalized
Gmail message under `message`. A downstream node can use
`{{new_mail.message.message_id}}`, `{{new_mail.message.headers.subject}}`, or
`{{new_mail.message.text_body}}`. Do not use `{{new_mail.message_id}}`.
The OpenAPI output schema describes the normalized message; the workflow
trigger context adds the `message` wrapper.

Saving a definition with this trigger can initialize mailbox tracking and
create or renew a Gmail watch, even in draft. Explain this provider-side effect
before the parent skill's save confirmation. A draft does not enable workflow
delivery. Obtain the parent's separate activation confirmation before saving
`status: "active"`: new Inbox mail can then execute all downstream actions.
Do not promise historical Inbox replay. Saving an inactive version stops new
trigger delivery; it does not cancel executions that have already started.

Puente manages the shared Pub/Sub infrastructure, account routing, Gmail watches,
and renewal. Clients select and authorize their own Gmail connection; they do
not configure a topic or subscription for each mailbox. Do not call internal
trigger, webhook, watch, or execution routes, or request Nango or Google Cloud
administrator credentials through this Studio skill.

If saving returns `gmail_trigger_not_configured`, report that the target
environment needs operator configuration. For `gmail_reconnect_required`,
return to the normal connection flow. For `gmail_connection_not_accessible`,
select a connection available to the current team. For
`gmail_trigger_count_invalid` or `gmail_trigger_input_invalid`, correct the
saved definition. Preserve the returned status and error code.

## Editor behavior

The Puente workflow editor identifies `gmail.*` nodes as Gmail integrations, presents a Gmail connection selector for `connection_id`, and renders the remaining controls from the selected action's current catalog `input_schema`. It does not maintain a second Gmail field list. An active selected connection is required for mail actions. The New Email trigger does not permit standalone execution.

Catalog fields with `type: "json"`, such as recipients and attachments, are saved as JSON arrays or objects when their entered value is valid JSON. A complete workflow reference is preserved for runtime resolution instead of being parsed as JSON. When an optional field is left blank and the catalog publishes a default, the editor saves that default; this turns untouched `cc`, `bcc`, and `attachments` into `[]` and `reply_to` into `null` for the current compose contract.

The editor also applies catalog presentation constraints such as dropdown options, string maximum lengths, and integer minimums and maximums. Runtime validation still comes from the OpenAPI action `input_schema`; do not infer that an editor control relaxes that contract.

## Shared input rules

The mail actions permit standalone execution when their live metadata sets `manual_execution_allowed: true`. The New Email trigger sets it to `false`. Always rediscover this metadata before relying on it.

- `connection_id` is required, must be a non-empty string, and does not support workflow references.
- A field whose editor metadata says `supports_references: true` may contain a complete workflow reference such as `{{find_mail_1.messages[0].message_id}}`. Use the context-key rules in [nodes.md](nodes.md).
- Input objects reject unknown fields. Use only properties published in the current action `input_schema`.
- `message_id` is a non-empty string of at most 256 characters.

The compose actions, `gmail.send_email` and `gmail.create_draft`, share these fields. `gmail.reply_email` uses the same `body`, `body_type`, and `attachments` rules:

| Field | Required | Public contract |
|---|---:|---|
| `to` | yes | Non-empty array of email-address strings. |
| `cc` | no | Email-address string array; default `[]`. |
| `bcc` | no | Email-address string array; default `[]`. |
| `subject` | yes | Non-empty string, maximum 998 characters. |
| `body` | yes | Non-empty string. |
| `body_type` | no | `text/plain` or `text/html`; default `text/plain`. |
| `reply_to` | no | Email-address string or `null`; default `null`, maximum 998 characters. |
| `attachments` | no | Attachment-object array; default `[]`. |

Recipient and reply-to strings are trimmed. Each must be non-empty, contain `@`, and contain no carriage return or line feed. The public contract does not claim full RFC mailbox parsing.

Each attachment object accepts these fields:

| Field | Required | Public contract |
|---|---:|---|
| `name` | yes | Filename, 1–255 characters. It must be a basename, not a path, and cannot contain control characters or be `.` or `..`. |
| `attachment` | yes | Either a publicly reachable HTTPS URL, or an object with `base64` and `mime_type` plus optional `filename` and `size_bytes`. |
| `inline` | no | Boolean; default `false`. When `true`, the image is embedded in the HTML body instead of listed as a file attachment. |
| `content_id` | no | Content-ID used in `<img src="cid:...">`, 1–255 printable ASCII characters, excluding space, `<`, `>`, and `"`. Allowed only with `inline: true`; defaults to `name`. |

The content must be PDF, ZIP, GIF, JPEG, PNG, WebP, DOCX, XLSX, PPTX, DOC, XLS, PPT, CSV, TXT, or JSON. Redirects are not followed. The detected content type must agree with any meaningful response content type and filename extension. The complete message, including all attachments, is limited to 50 MB after MIME encoding. Duplicate final filenames are rejected.

### Inline images

To show an image inside an HTML email, set `body_type` to `text/html`, add the image with `"inline": true`, and reference it from the body as `<img src="cid:ID">`, where `ID` is the `content_id`, or the `name` when `content_id` is omitted. The message is sent as `multipart/related`, so email clients render the image in place instead of at the bottom as an attachment.

- Inline attachments require `body_type: "text/html"`.
- Inline attachments must be images (`image/*`).
- Content-IDs must be unique within the message.
- If `name` contains spaces, accented letters, or other disallowed characters, set an explicit `content_id`.
- Non-inline attachments in the same message remain regular file attachments.
- `gmail.find_email` reports inline images with a Content-ID as skipped attachments, not as downloadable files.

```json
{
  "body": "<p>Hola</p><img src=\"cid:banner.png\" alt=\"Banner\">",
  "body_type": "text/html",
  "attachments": [
    {
      "name": "banner.png",
      "attachment": "https://files.example.com/banner.png",
      "inline": true
    },
    {
      "name": "catalogo.pdf",
      "attachment": "https://files.example.com/catalogo.pdf"
    }
  ]
}
```

These URLs are compose inputs only. Do not put credentials, raw private-storage URLs, or short-lived signed URLs in them.

## Normalized message output

`gmail.find_email` returns an array of normalized messages, and `gmail.get_sent_message` returns one normalized message. Each message has exactly these required fields:

| Field | Type | Meaning |
|---|---|---|
| `message_id` | string | Gmail message identifier. |
| `thread_id` | string | Gmail thread identifier. |
| `label_ids` | string[] | Gmail labels on the message, such as `INBOX` or `SENT`. |
| `snippet` | string | Gmail's message snippet, or an empty string. |
| `headers` | object of strings | Present normalized headers, keyed in lowercase. |
| `text_body` | string | Decoded plain-text MIME content, or an empty string. |
| `html_body` | string | Decoded HTML MIME content, or an empty string. |
| `attachments` | array | Attachment metadata found throughout the MIME tree. |

`headers` includes only values present for `from`, `to`, `cc`, `bcc`, `subject`, `date`, and `message-id`. It is not the provider's raw header list.

Each attachment metadata object has `attachment_id`, `filename`, `mime_type`, and non-negative `size_bytes`. This is metadata only; use `gmail.get_attachment` to obtain a protected workflow file.

## Send email

`gmail.send_email` writes Gmail state (`mutates: true`). It accepts the shared compose contract above, builds either plain text or HTML email content, fetches any accepted URL attachments, and submits the message for sending.

Example node:

```json
{
  "label": "send_receipt",
  "node_id": "gmail.send_email",
  "inputs": {
    "connection_id": "conn_example_opaque",
    "to": ["customer@example.com"],
    "cc": [],
    "bcc": [],
    "subject": "Your receipt",
    "body": "<p>Thanks for your purchase.</p>",
    "body_type": "text/html",
    "reply_to": "support@example.com",
    "attachments": [
      {
        "name": "receipt.pdf",
        "attachment": "https://files.example.com/receipt.pdf"
      }
    ]
  },
  "on_error": "stop",
  "index_position": 1
}
```

Output fields:

- `message_id`: accepted Gmail message identifier;
- `thread_id`: Gmail thread identifier;
- `label_ids`: labels returned for the accepted message;
- `accepted`: always `true` for a successful action response.

`accepted: true` means the Gmail send request succeeded. It is not proof of inbox delivery, reading, opening, or link activity. Puente does not expose delivery or open tracking through this action.

## Find email

`gmail.find_email` is read-only (`mutates: false`).

Inputs:

- `connection_id` (required): shared opaque connection ID.
- `query` (required): Gmail API search query, 1–500 characters; workflow references are supported.
- `max_results` (optional): integer from 1 through 25; default `10`; workflow references are not supported.

`query` uses Gmail advanced-search syntax similar to the Gmail web search box, for example `from:billing@example.com has:attachment newer_than:30d`. The action searches individual messages, not whole threads. Gmail API search does not perform the Gmail UI's Google Workspace alias expansion or thread-wide matching. Date literals such as `after:2026/08/01` are interpreted from midnight PST; use epoch seconds when an exact timezone boundary matters.

Puente requests the first matching page, then returns normalized full content for at most `max_results` messages. It does not accept a page-token input. A returned `next_page_token` therefore indicates that Gmail reported another page, but this action cannot request that page directly.

Example node:

```json
{
  "label": "find_invoice",
  "node_id": "gmail.find_email",
  "inputs": {
    "connection_id": "conn_example_opaque",
    "query": "from:billing@example.com has:attachment newer_than:30d",
    "max_results": 5
  },
  "on_error": "stop",
  "index_position": 2
}
```

Output fields:

- `messages`: normalized message array described above;
- `next_page_token`: Gmail page token string or `null`; default `null` when absent.

## Get attachment

`gmail.get_attachment` is read-only with respect to Gmail (`mutates: false`). It turns one Gmail attachment into a protected Puente workflow file.

Inputs:

- `connection_id` (required): shared opaque connection ID.
- `message_id` (required): non-empty string, maximum 256 characters; references supported.
- `attachment_id` (required): non-empty opaque string, maximum 2,048 characters; references supported. Use the matching value returned in normalized message attachment metadata.

Example node using `gmail.find_email` output:

```json
{
  "label": "download_invoice",
  "node_id": "gmail.get_attachment",
  "inputs": {
    "connection_id": "conn_example_opaque",
    "message_id": "{{find_invoice_2.messages[0].message_id}}",
    "attachment_id": "{{find_invoice_2.messages[0].attachments[0].attachment_id}}"
  },
  "on_error": "stop",
  "index_position": 3
}
```

Output fields:

- `file_id`: opaque Puente workflow-file identifier;
- `file_url`: absolute authenticated Puente URL for that workflow file;
- `filename`: normalized attachment filename;
- `mime_type`: attachment media type;
- `size_bytes`: downloaded byte count, from 0 through 20 MiB.

`file_url` points to the protected `/workflow-files/{file_id}` API surface. Fetching it requires an authorized bearer session according to public OpenAPI. Treat it as an authenticated application URL: do not convert it to, request, or expose a raw storage URL or signed storage URL.

## Create draft

`gmail.create_draft` writes Gmail state (`mutates: true`) but does not send the message. It accepts exactly the same compose inputs, defaults, attachment rules, and limits as `gmail.send_email`.

Output fields:

- `draft_id`: Gmail draft identifier;
- `message_id`: identifier of the message inside the draft;
- `thread_id`: Gmail thread identifier.

A successful result confirms draft creation only. Sending, delivery, and opening are separate events and are not reported by this action.

## Get sent message

`gmail.get_sent_message` is read-only (`mutates: false`). It retrieves one full message and returns the normalized message output described above only when Gmail reports the `SENT` label.

Inputs:

- `connection_id` (required): shared opaque connection ID.
- `message_id` (required): non-empty string, maximum 256 characters; references supported. A typical value is `{{send_receipt_1.message_id}}`.

If the message does not have `SENT` in `label_ids`, the action fails instead of returning it as sent. A successful result is mailbox-state verification that Gmail labels that message as sent; it is not delivery, read, open, or engagement verification.

Output fields are the normalized message fields: `message_id`, `thread_id`, `label_ids`, `snippet`, `headers`, `text_body`, `html_body`, and `attachments`.
