// n8n Code node: "Normalize Records"  (mode: Run Once for All Items)
// Parses the AI Agent's JSON, validates/cleans every field and emits one
// item per sheet row. Non-update chatter produces zero rows.

const STATUSES = ['Started', 'In Progress', 'Completed', 'Terminated', 'Other'];

function parseAgentOutput(raw) {
  if (raw && typeof raw === 'object') return raw;
  const cleaned = String(raw || '').replace(/```json|```/gi, '').trim();
  try { return JSON.parse(cleaned); } catch (e) { return null; }
}

function num(v) {
  if (v === null || v === undefined || v === '') return '';
  const n = Number(String(v).replace(/[^0-9.\-]/g, ''));
  return Number.isFinite(n) ? n : '';
}

function status(v) {
  if (!v) return '';
  const hit = STATUSES.find(s => s.toLowerCase() === String(v).trim().toLowerCase());
  return hit || 'Other';
}

const rows = [];
const items = $input.all();
const metas = $('Prepare Message').all();

for (let i = 0; i < items.length; i++) {
  const meta = (metas[i] && metas[i].json) || {};
  const parsed = parseAgentOutput(items[i].json.output ?? items[i].json.text);
  const records = parsed && Array.isArray(parsed.records) ? parsed.records : [];

  for (const r of records) {
    rows.push({
      json: {
        received_at: meta.received_at || '',
        group_name: meta.group_name || '',
        sender: meta.sender || '',
        sender_number: meta.sender_number || '',
        project: (r.project || '').toString().trim(),
        chainage: (r.chainage || '').toString().trim().toUpperCase(),
        borehole_id: (r.borehole_id || '').toString().trim().toUpperCase(),
        borehole_note: (r.borehole_note || '').toString().trim(),
        depth_from_m: num(r.depth_from_m),
        depth_to_m: num(r.depth_to_m),
        status: status(r.status),
      },
    });
  }
}
return rows;
