// OpenAI-compatible chat router for GEV typed chat: NIM first, OpenRouter free models as fallback.
// Listens on 127.0.0.1:4180. Keys come from env (NIM_API_KEY, OPENROUTER_API_KEY); the caller's own key is ignored.
import http from 'node:http';
const NIM = 'https://integrate.api.nvidia.com/v1/chat/completions';
const OR = 'https://openrouter.ai/api/v1/chat/completions';
const nim = (m) => ({ u: NIM, k: process.env.NIM_API_KEY, m });
const or = (m) => ({ u: OR, k: process.env.OPENROUTER_API_KEY, m });
const TEXT = [nim('nvidia/nemotron-3.5-lightning-30b-a3b'), or('nvidia/nemotron-3.5-lightning:free'), nim('qwen/qwen4-35b-a3b'), or('openrouter/free')];
const VISION = [nim('nvidia/nemotron-3.5-super-vl-120b-a12b'), or('nvidia/nemotron-3.5-super-vl:free'), or('openrouter/free')];
const hasImage = (b) => JSON.stringify(b.messages || []).includes('"image_url"');
function chain(b) {
  const m = String(b.model || 'auto');
  if (m.endsWith(':free') || m === 'openrouter/free') return [or(m)]; // explicit OpenRouter model
  if (hasImage(b)) return VISION; // NIM's text models take no images
  if (m !== 'auto') return [nim(m), ...TEXT.filter((t) => t.u === OR)]; // explicit NIM model, OpenRouter behind it
  return TEXT;
}
http.createServer(async (req, res) => {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  let body;
  try { body = JSON.parse(Buffer.concat(chunks)); } catch { res.writeHead(400).end('{}'); return; }
  let last = { status: 502, text: '{"error":"no upstream available"}' };
  for (const t of chain(body)) {
    if (!t.k) continue;
    try {
      const r = await fetch(t.u, { method: 'POST', signal: AbortSignal.timeout(30000), headers: { 'content-type': 'application/json', authorization: 'Bearer ' + t.k }, body: JSON.stringify({ ...body, model: t.m }) });
      const text = await r.text();
      if (r.ok || (r.status >= 400 && r.status < 500 && ![401, 402, 403, 404, 408, 429].includes(r.status))) { res.writeHead(r.status, { 'content-type': 'application/json' }).end(text); console.log('[router]', t.m, r.status); return; }
      last = { status: r.status, text };
      console.log('[router] fallback from', t.m, r.status);
    } catch (e) { console.log('[router] fallback from', t.m, String(e.message || e).slice(0, 60)); }
  }
  res.writeHead(last.status, { 'content-type': 'application/json' }).end(last.text);
}).listen(4180, '127.0.0.1');
