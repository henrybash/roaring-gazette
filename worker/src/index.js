/**
 * Roaring Gazette heart counter: a tiny Cloudflare Worker + KV store.
 *
 *   GET    /hearts?ids=slug-a,slug-b   -> { counts: { "slug-a": 3, "slug-b": 0 }, liked: ["slug-a"] }
 *   POST   /hearts/:slug               -> { count, liked: true }   (one heart per visitor per article)
 *   DELETE /hearts/:slug               -> { count, liked: false }  (take your heart back)
 *
 * Visitors are told apart by a salted hash of their IP address. Raw IPs are never stored.
 * KV is eventually consistent, so two hearts landing in the same instant can occasionally
 * be counted once. That's fine for a school newspaper.
 */

const SLUG_RE = /^[\p{L}\p{N}][\p{L}\p{N}_-]{0,199}$/u;
const MAX_IDS = 60;
const VISITOR_TTL = 60 * 60 * 24 * 365; // remember a visitor's heart for a year
const RATE_LIMIT = 30; // heart/unheart actions per visitor per hour

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') ?? '';
    const allowed = (env.ALLOWED_ORIGINS ?? '').split(',').map((s) => s.trim()).filter(Boolean);
    const cors = {
      'Access-Control-Allow-Origin': allowed.includes(origin) ? origin : allowed[0] ?? '*',
      'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Access-Control-Max-Age': '86400',
      Vary: 'Origin',
    };
    const json = (body, status = 200) =>
      new Response(JSON.stringify(body), { status, headers: { ...cors, 'Content-Type': 'application/json' } });

    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });

    // Only the newspaper's own pages may write.
    if (request.method !== 'GET' && allowed.length && !allowed.includes(origin)) {
      return json({ error: 'origin not allowed' }, 403);
    }

    const url = new URL(request.url);
    const parts = url.pathname.replace(/\/+$/, '').split('/').filter(Boolean);
    if (parts[0] !== 'hearts') return json({ error: 'not found' }, 404);

    const visitor = await visitorId(request, env);

    if (request.method === 'GET' && parts.length === 1) {
      const ids = [...new Set((url.searchParams.get('ids') ?? '').split(',').map(decodeSafe).filter((id) => SLUG_RE.test(id)))].slice(0, MAX_IDS);
      const counts = {};
      const liked = [];
      await Promise.all(
        ids.map(async (id) => {
          const [count, mine] = await Promise.all([env.HEARTS.get(`count:${id}`), env.HEARTS.get(`v:${visitor}:${id}`)]);
          counts[id] = Number(count) || 0;
          if (mine) liked.push(id);
        }),
      );
      return json({ counts, liked });
    }

    if (parts.length === 2 && (request.method === 'POST' || request.method === 'DELETE')) {
      const id = decodeSafe(parts[1]);
      if (!SLUG_RE.test(id)) return json({ error: 'bad article id' }, 400);

      // Light rate limit per visitor per hour.
      const hour = Math.floor(Date.now() / 3_600_000);
      const rlKey = `rl:${visitor}:${hour}`;
      const actions = Number(await env.HEARTS.get(rlKey)) || 0;
      if (actions >= RATE_LIMIT) return json({ error: 'slow down' }, 429);
      await env.HEARTS.put(rlKey, String(actions + 1), { expirationTtl: 3600 * 2 });

      const markKey = `v:${visitor}:${id}`;
      const countKey = `count:${id}`;
      const already = Boolean(await env.HEARTS.get(markKey));
      let count = Number(await env.HEARTS.get(countKey)) || 0;

      if (request.method === 'POST' && !already) {
        count += 1;
        await Promise.all([env.HEARTS.put(countKey, String(count)), env.HEARTS.put(markKey, '1', { expirationTtl: VISITOR_TTL })]);
      } else if (request.method === 'DELETE' && already) {
        count = Math.max(0, count - 1);
        await Promise.all([env.HEARTS.put(countKey, String(count)), env.HEARTS.delete(markKey)]);
      }
      return json({ count, liked: request.method === 'POST' });
    }

    return json({ error: 'not found' }, 404);
  },
};

function decodeSafe(s) {
  try {
    return decodeURIComponent(s).trim();
  } catch {
    return '';
  }
}

async function visitorId(request, env) {
  const ip = request.headers.get('CF-Connecting-IP') ?? 'unknown';
  const data = new TextEncoder().encode(`${env.SALT ?? 'roaring-gazette'}:${ip}`);
  const digest = await crypto.subtle.digest('SHA-256', data);
  return [...new Uint8Array(digest)].slice(0, 12).map((b) => b.toString(16).padStart(2, '0')).join('');
}
