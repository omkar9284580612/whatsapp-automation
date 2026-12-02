# Architecture

```mermaid
flowchart LR
    G[WhatsApp group] --> W[WAHA container]
    W -- "POST /webhook/waha (event: message)" --> N1[n8n: WAHA Webhook]
    N1 --> N2[Prepare Message<br/>filter + clean]
    N2 --> N3[AI Agent<br/>Gemini, temp 0.1]
    N3 --> N4[Normalize Records<br/>validate + normalise]
    N4 --> N5[Google Sheets<br/>append row]
```

## Components

| Component | Responsibility |
|---|---|
| **WAHA** | Holds the WhatsApp Web session; pushes every message event to a webhook. |
| **WAHA Webhook** (n8n) | Receives the raw event. |
| **Prepare Message** | Drops non-message events, own messages, non-group chats, and empty text; builds a clean object (`received_at`, `sender`, `message_text`…). Optionally restricts to one group ID. |
| **AI Agent** | Extracts a JSON list of boreholes from the text. See `prompts/extraction-prompt.md`. |
| **Normalize Records** | Parses the JSON safely, normalises chainage / borehole ID / numbers / status, and emits one item per row (zero for chatter). |
| **Append Row** | Writes the row to the sheet (auto-mapped by column name). |

## Data flow example

Input caption:

```
Alpha Highway Package 2
ch.13+100 bh 9 (near culvert)
Depth 10 - 15.5 m, terminated at refusal
```

Agent output → normalised row:

```json
{"project":"Alpha Highway Package 2","chainage":"CH 13+100","borehole_id":"BH-09",
 "borehole_note":"near culvert","depth_from_m":10,"depth_to_m":15.5,"status":"Terminated"}
```

## Networking

Both containers sit on the `monarch` Docker network. WAHA reaches n8n at
`http://n8n:5678` (service name, not `localhost`). From your browser use `localhost`.

## Failure handling

- Invalid / non-JSON model output → parsed as `null` → zero rows (nothing bad stored).
- Unknown status words → mapped to `Other`.
- Non-numeric depths → blank cell.

## Security notes

- Secrets live only in `.env` and n8n's credential store — never in the repo.
- Use a dedicated WhatsApp number for the gateway.
- Do not expose WAHA (port 3000) or n8n (5678) to the internet without auth and HTTPS.
