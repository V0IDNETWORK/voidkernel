import { loadReleases } from '../lib/releases.mjs';

/** Vercel's Node function shares the production server's fixed-repository loader. */
export default async function handler(req, res) {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'");
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.statusCode = 405;
    res.setHeader('Allow', 'GET, HEAD');
    res.end(JSON.stringify({ error: 'Method not allowed.' }));
    return;
  }
  try {
    const manifest = await loadReleases();
    const body = JSON.stringify(manifest);
    res.statusCode = 200;
    res.setHeader('Content-Length', Buffer.byteLength(body));
    res.end(req.method === 'HEAD' ? undefined : body);
  } catch {
    res.statusCode = 503;
    res.setHeader('Retry-After', '60');
    res.end(req.method === 'HEAD' ? undefined : JSON.stringify({ error: 'Release information is temporarily unavailable.' }));
  }
}
