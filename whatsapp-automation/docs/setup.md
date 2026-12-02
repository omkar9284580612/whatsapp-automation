# Setup guide

## 1. Prerequisites

- Docker + Docker Compose
- A **dedicated** WhatsApp number (that account must be a member of the target group)
- A Google Gemini API key
- A Google Cloud service account with the Sheets API enabled

## 2. Configure and start

```bash
cp .env.example .env
# edit .env: set WAHA_API_KEY, dashboard password, GEMINI_API_KEY, etc.
docker compose up -d
docker compose ps
```

- WAHA dashboard: http://localhost:3000
- n8n: http://localhost:5678 (create the owner account on first visit)

## 3. Link WhatsApp (WAHA)

1. Open the WAHA dashboard and sign in with the credentials from `.env`.
2. Start the session named `default`.
3. Scan the QR code from the dedicated number: WhatsApp → Linked devices → Link a device.
4. Wait until the session status is `WORKING`.
5. Make sure that number is in the target group.

## 4. Prepare the Google Sheet

1. Create a spreadsheet; rename the first tab to `Geotech Updates`.
2. Put these headers in row 1:

```
received_at | group_name | sender | sender_number | project | chainage | borehole_id | borehole_note | depth_from_m | depth_to_m | status
```

3. In Google Cloud: create a service account, enable the **Google Sheets API**, create a JSON key.
4. Share the spreadsheet with the service account's e-mail (Editor).

## 5. Import and configure the workflow

1. n8n → **Workflows → Import from file** → `workflows/geotech-updates.json`.
2. **Google Gemini Chat Model** node → create a credential with your Gemini API key.
3. **Append Row to Sheet** node → create a *Google Service Account* credential, paste the JSON key,
   then replace `YOUR_GOOGLE_SHEET_ID` with the ID from the sheet URL
   (`https://docs.google.com/spreadsheets/d/<THIS_PART>/edit`).
4. **Prepare Message** node → optionally set `ALLOWED_GROUP_ID` (see step 6) and `GROUP_LABEL`.

## 6. Find your group ID (optional but recommended)

Send a message in the group, open the n8n webhook's last execution and read
`body.payload.from` (it ends with `@g.us`). Paste it into `ALLOWED_GROUP_ID`
so other groups are ignored.

## 7. Test, then activate

1. Open the **WAHA Webhook** node → **Listen for test event**.
2. For testing, temporarily set `WHATSAPP_HOOK_URL` in `docker-compose.yml` to
   `http://n8n:5678/webhook-test/waha` and run `docker compose up -d`.
3. Post a sample update in the group; confirm a row appears.
4. Switch the URL back to `/webhook/waha`, restart WAHA, and **activate** the workflow.

No group handy? POST the sample payload directly:

```bash
curl -X POST http://localhost:5678/webhook-test/waha \
  -H "Content-Type: application/json" \
  -d @samples/waha-webhook-example.json
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| WAHA can't reach n8n | Use `http://n8n:5678/...`, not `localhost`, in `WHATSAPP_HOOK_URL`. |
| 404 on webhook | Test URL only works while "Listen for test event" is active; production URL needs the workflow activated. |
| No rows written | Check **Prepare Message** isn't filtering the message (group ID, empty caption). |
| Sheet permission error | Share the sheet with the service-account e-mail as Editor. |
| Model returns prose | Re-check the system message; run `scripts/evaluate.py`. |
