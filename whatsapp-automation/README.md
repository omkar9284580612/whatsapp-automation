# WhatsApp Geotech Updates → Google Sheets (n8n + WAHA + Gemini)

Field teams post drilling progress in a WhatsApp group as free-text photo/video captions.
This project turns that stream of messy messages into a clean, queryable Google Sheet — automatically.

```
WhatsApp group → WAHA → n8n webhook → LLM extraction → validation → Google Sheet
```

![Workflow](docs/images/workflow.png)

## What it does

- Listens to a WhatsApp group through a self-hosted gateway ([WAHA](https://waha.devlike.pro/)).
- Uses an LLM agent (Google Gemini) to extract structured fields from each message:
  project, chainage, borehole ID, borehole note, depth range, status.
- Ignores non-update chatter (greetings, questions, etc.).
- Validates and normalises the output in code, then appends one row per borehole.

## Output schema (Google Sheet: `Geotech Updates`)

| Column | Example | Notes |
|---|---|---|
| received_at | 2026-01-15T09:30:00.000Z | ISO timestamp of the message |
| group_name | Geotech Work Group | Friendly label set in the workflow |
| sender | Field Engineer | WhatsApp display name |
| sender_number | 919999999999 | Digits only |
| project | Alpha Highway Package 2 | |
| chainage | CH 12+450 | Normalised |
| borehole_id | BH-07 | Normalised |
| borehole_note | near culvert | Optional remark |
| depth_from_m | 0 | Metres |
| depth_to_m | 5.5 | Metres |
| status | Started / In Progress / Completed / Terminated / Other | Normalised |

![Sheet output](docs/images/sheet-output.png)

## Stack

| Layer | Tool |
|---|---|
| WhatsApp gateway | WAHA (Docker) |
| Orchestration | n8n (self-hosted, Docker) |
| LLM | Google Gemini via n8n AI Agent node |
| Storage | Google Sheets (service account) |

## Quick start

```bash
git clone <your-repo-url>
cd monarch-whatsapp-automation
cp .env.example .env        # fill in values
docker compose up -d
```

1. Open WAHA at `http://localhost:3000`, start session `default`, scan the QR with a **dedicated** WhatsApp number.
2. Open n8n at `http://localhost:5678`, import `workflows/geotech-updates.json`.
3. Add credentials (Gemini API key, Google service account), set the Sheet ID, and activate the workflow.

Full walkthrough: [docs/setup.md](docs/setup.md).

## Repository layout

```
├── docker-compose.yml          WAHA + n8n stack
├── .env.example                environment variable template
├── workflows/
│   └── geotech-updates.json    importable n8n workflow
├── prompts/
│   └── extraction-prompt.md    system prompt + design notes
├── scripts/
│   ├── prepare-message.js      n8n Code node: filter + clean webhook payload
│   ├── normalize-records.js    n8n Code node: validate/normalise LLM output
│   └── evaluate.py             tiny eval harness for the prompt
├── samples/                    test messages, expected output, example webhook
└── docs/                       architecture, setup, screenshots
```

## Evaluating the extraction

```bash
export GEMINI_API_KEY=...
python scripts/evaluate.py --run
```

Compares model output against `samples/expected-output.json` and prints record-count
and per-field accuracy. Add your own anonymised messages to `samples/` to grow the test set.

## Design decisions

- **Self-hosted gateway instead of the official WhatsApp Cloud API** — the official API
  can't read existing group conversations; a gateway like WAHA can.
- **LLM for extraction, code for guarantees** — the model handles messy wording; the
  normaliser guarantees consistent chainage/borehole/status formats before anything is stored.
- **Low temperature (0.1)** — deterministic extraction, not creative generation.
- **Empty result for chatter** — non-updates produce zero rows instead of junk.

## Limitations / ideas

- Gateway-based WhatsApp access is unofficial; use a dedicated number and respect WhatsApp's terms.
- No deduplication yet (same update posted twice = two rows).
- Photos without captions carry no text and are skipped.
- Possible next steps: dedupe by (project, chainage, borehole, status), error notifications, retry queue, a larger eval set.

## License

MIT — see [LICENSE](LICENSE).
