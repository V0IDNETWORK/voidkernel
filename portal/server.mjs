import { createReadStream } from 'node:fs';
import { realpath, stat } from 'node:fs/promises';
import { createServer } from 'node:http';
import { dirname, extname, isAbsolute, relative, resolve, sep } from 'node:path';
import { pipeline } from 'node:stream/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { loadReleases } from './lib/releases.mjs';

const PORTAL_ROOT = dirname(fileURLToPath(import.meta.url));
const SECURITY_HEADERS = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data: blob:; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'",
};
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.ico': 'image/x-icon',
};

function within(root, target) {
  const path = relative(root, target);
  return path === '' || (!isAbsolute(path) && path !== '..' && !path.startsWith('..' + sep));
}

function send(req, res, status, value, type = 'text/plain; charset=utf-8') {
  const body = typeof value === 'string' ? value : JSON.stringify(value);
  res.statusCode = status;
  res.setHeader('Content-Type', type);
  res.setHeader('Content-Length', Buffer.byteLength(body));
  res.setHeader('Cache-Control', 'no-store');
  res.end(req.method === 'HEAD' ? undefined : body);
}

/** Serve the production directory at both / and /os/, with no repository access. */
export function createPortalServer({ distRoot = resolve(PORTAL_ROOT, 'dist'), releaseLoader = loadReleases } = {}) {
  const outputRoot = resolve(distRoot);
  return createServer(async (req, res) => {
    for (const [key, value] of Object.entries(SECURITY_HEADERS)) res.setHeader(key, value);
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.setHeader('Allow', 'GET, HEAD');
      send(req, res, 405, 'Method not allowed\n');
      return;
    }

    try {
      // Inspect the original path before URL parsers can normalize away traversal.
      const original = req.url || '/';
      const rawPath = original.split('?', 1)[0];
      if (!rawPath.startsWith('/') || rawPath.startsWith('//')) {
        send(req, res, 400, 'Invalid request path\n');
        return;
      }
      let path;
      try {
        path = decodeURIComponent(rawPath);
      } catch {
        send(req, res, 400, 'Invalid request path\n');
        return;
      }
      if (/[\u0000-\u001f\u007f\\:]/.test(path) || path.includes('//')
          || /%(?:2e|2f|5c|00)/i.test(path) || path.split('/').some(segment => segment.startsWith('.'))) {
        send(req, res, 403, 'Forbidden\n');
        return;
      }
      if (path === '/os') {
        res.statusCode = 308;
        res.setHeader('Location', '/os/');
        res.setHeader('Cache-Control', 'no-cache');
        res.setHeader('Content-Length', '0');
        res.end();
        return;
      }
      if (path.startsWith('/os/')) path = path.slice(3);

      if (path === '/healthz') {
        send(req, res, 200, { status: 'ok', service: 'voidkernel-portal' }, 'application/json; charset=utf-8');
        return;
      }
      if (path === '/api/releases') {
        try {
          const manifest = await releaseLoader();
          send(req, res, 200, manifest, 'application/json; charset=utf-8');
        } catch {
          res.setHeader('Retry-After', '60');
          send(req, res, 503, { error: 'Release information is temporarily unavailable.' }, 'application/json; charset=utf-8');
        }
        return;
      }

      const target = resolve(outputRoot, path === '/' ? 'index.html' : path.slice(1));
      if (!within(outputRoot, target)) {
        send(req, res, 403, 'Forbidden\n');
        return;
      }
      let canonicalRoot;
      let canonicalFile;
      let information;
      try {
        canonicalRoot = await realpath(outputRoot);
        canonicalFile = await realpath(target);
        if (!within(canonicalRoot, canonicalFile)) {
          send(req, res, 403, 'Forbidden\n');
          return;
        }
        information = await stat(canonicalFile);
      } catch (error) {
        if (['ENOENT', 'ENOTDIR'].includes(error.code)) {
          send(req, res, 404, 'Not found\n');
          return;
        }
        throw error;
      }
      if (!information.isFile()) {
        send(req, res, 404, 'Not found\n');
        return;
      }
      res.statusCode = 200;
      res.setHeader('Content-Type', MIME[extname(canonicalFile).toLowerCase()] || 'application/octet-stream');
      res.setHeader('Content-Length', information.size);
      res.setHeader('Last-Modified', information.mtime.toUTCString());
      res.setHeader('Cache-Control', path.startsWith('/assets/') ? 'public, max-age=31536000, immutable' : 'no-cache');
      if (req.method === 'HEAD') {
        res.end();
        return;
      }
      await pipeline(createReadStream(canonicalFile), res);
    } catch {
      if (!res.headersSent && !res.destroyed) send(req, res, 500, 'Server error\n');
      else if (!res.destroyed) res.destroy();
    }
  });
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const value = process.env.PORT || '3101';
  const port = Number(value);
  if (!/^\d+$/.test(value) || !Number.isInteger(port) || port < 1 || port > 65535) {
    console.error('PORT must be an integer between 1 and 65535.');
    process.exitCode = 1;
  } else {
    const server = createPortalServer();
    server.on('error', error => { console.error('Portal server failed: ' + error.code); process.exitCode = 1; });
    server.listen(port, '127.0.0.1', () => { console.log('VOIDKERNEL portal listening on http://127.0.0.1:' + port); });
    for (const signal of ['SIGINT', 'SIGTERM']) process.once(signal, () => { server.close(); server.closeIdleConnections(); });
  }
}
