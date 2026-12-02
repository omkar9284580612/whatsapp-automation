// n8n Code node: "Prepare Message"  (mode: Run Once for All Items)
// Turns the raw WAHA webhook payload into a clean message object and
// drops everything we don't want to process.

// ---- config ----
const ALLOWED_GROUP_ID = '';              // e.g. '1203630XXXXXXXX@g.us'. Empty = accept every group.
const GROUP_LABEL = 'Geotech Work Group'; // friendly name written to the sheet

const out = [];
for (const item of $input.all()) {
  const body = item.json.body || item.json;
  const p = body.payload || {};

  if (body.event && body.event !== 'message') continue; // only message events
  if (p.fromMe) continue;                               // ignore our own messages

  const from = p.from || '';
  if (!from.endsWith('@g.us')) continue;                // groups only
  if (ALLOWED_GROUP_ID && from !== ALLOWED_GROUP_ID) continue;

  // text messages use body, media messages carry the caption
  const text = (p.body || p.caption || (p._data && p._data.caption) || '').trim();
  if (!text) continue;

  const author = p.participant || p.author || (p._data && p._data.author) || '';
  const ts = p.timestamp ? p.timestamp * 1000 : Date.now();

  out.push({
    json: {
      received_at: new Date(ts).toISOString(),
      group_id: from,
      group_name: GROUP_LABEL,
      sender: (p._data && p._data.notifyName) || '',
      sender_number: String(author).split('@')[0],
      message_text: text,
    },
  });
}
return out;
