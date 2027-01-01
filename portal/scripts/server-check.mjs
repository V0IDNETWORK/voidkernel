import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { readFile, readdir } from 'node:fs/promises';
import { request } from 'node:http';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createPortalServer, parseListenAddress } from '../server.mjs';
import { createReleaseLoader, GITHUB_RELEASES_URL } from '../lib/releases.mjs';

const portalRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const distRoot = resolve(portalRoot, 'dist');
const snapshotPath = resolve(portalRoot, 'public/releases.json');
const snapshot = JSON.parse(await readFile(snapshotPath, 'utf8'));
const offlineManifest = { ...snapshot, source: 'snapshot' };
let loads = 0;
const server = createPortalServer({ distRoot, releaseLoader: async () => { loads += 1; return offlineManifest; } });

function rawRequest(port, path, method = 'GET') {
  return new Promise((fulfill, reject) => {
    const req = request({ hostname: '127.0.0.1', port, path, method }, res => {
      const chunks = [];
      res.on('data', chunk => chunks.push(chunk));
      res.on('end', () => fulfill({ status: res.statusCode, headers: res.headers, body: Buffer.concat(chunks).toString('utf8') }));
    });
    req.on('error', reject);
    req.end();
  });
}

try {
  assert.deepEqual(parseListenAddress({}), { host: '127.0.0.1', port: 3101 }, 'Standalone service must default to loopback');
  assert.deepEqual(parseListenAddress({ HOST: '127.0.0.1', PORT: '3102' }), { host: '127.0.0.1', port: 3102 });
  assert.deepEqual(parseListenAddress({ HOST: '::1' }), { host: '::1', port: 3101 }, 'IPv6 loopback must be accepted');
  assert.deepEqual(parseListenAddress({ HOST: '172.19.0.1' }), { host: '172.19.0.1', port: 3101 }, 'An explicit private bridge IP must be accepted');
  for (const host of ['localhost', 'https://127.0.0.1', '127.0.0.1:3101', '[::1]', '127.0.0.999', '127.0.0.1 ']) {
    assert.throws(() => parseListenAddress({ HOST: host }), /HOST must be an IPv4 or IPv6 address/, 'Invalid HOST accepted: ' + host);
  }
  for (const port of ['0', '65536', '3101abc', '-1']) assert.throws(() => parseListenAddress({ PORT: port }), /PORT must be an integer/);
  const invalidHost = spawnSync(process.execPath, [resolve(portalRoot, 'server.mjs')], {
    env: { ...process.env, HOST: 'localhost', PORT: '3101' }, encoding: 'utf8', timeout: 5000, windowsHide: true,
  });
  assert.ifError(invalidHost.error);
  assert.equal(invalidHost.status, 1, 'CLI must fail before listening for an invalid HOST');
  assert.match(invalidHost.stderr, /HOST must be an IPv4 or IPv6 address/);
  assert.doesNotMatch(invalidHost.stdout, /listening/);
  console.log('PASS: default/explicit loopback and private bridge binding configuration; invalid HOST/PORT and invalid-host CLI startup are rejected.');
  await readFile(resolve(distRoot, 'index.html'), 'utf8').catch(() => { throw new Error('Build the portal first with npm run build.'); });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const port = server.address().port;
  const base = 'http://127.0.0.1:' + port;

  for (const mount of ['/', '/os/']) {
    const response = await fetch(base + mount);
    assert.equal(response.status, 200, mount + ': index must be available');
    assert.match(response.headers.get('content-type'), /^text\/html\b/);
    assert.equal(response.headers.get('x-content-type-options'), 'nosniff');
    assert.equal(response.headers.get('x-frame-options'), 'DENY');
    assert.match(response.headers.get('content-security-policy'), /default-src 'self'/);
    const html = await response.text();
    const script = html.match(/<script\b[^>]*\bsrc=["']([^"']+)["']/i)?.[1];
    const stylesheet = html.match(/<link\b[^>]*\bhref=["']([^"']+\.css)["']/i)?.[1];
    assert.ok(script && stylesheet, 'Built index must include JavaScript and CSS');
    for (const [asset, type] of [[script, /^text\/javascript\b/], [stylesheet, /^text\/css\b/]]) {
      const url = new URL(asset, base + mount);
      if (mount === '/os/') assert.ok(url.pathname.startsWith('/os/'), 'Build assets must resolve relative to /os/; use Vite base ./');
      const result = await fetch(url);
      assert.equal(result.status, 200, 'Missing mounted asset: ' + url.pathname);
      assert.match(result.headers.get('content-type'), type);
      assert.match(result.headers.get('cache-control'), /immutable/);
      assert.ok((await result.arrayBuffer()).byteLength > 0);
    }
    for (const [path, type] of [['favicon.svg', /^image\/svg\+xml\b/], ['docs/start.md', /^text\/markdown\b/], ['releases.json', /^application\/json\b/]]) {
      const result = await fetch(base + mount + path);
      assert.equal(result.status, 200, 'Missing mounted document: ' + mount + path);
      assert.match(result.headers.get('content-type'), type);
    }
    const head = await fetch(base + mount, { method: 'HEAD' });
    assert.equal(head.status, 200);
    assert.ok(Number(head.headers.get('content-length')) > 0);
    assert.equal(await head.text(), '');
    const health = await fetch(base + mount + 'healthz');
    assert.equal(health.status, 200);
    assert.deepEqual(await health.json(), { status: 'ok', service: 'voidkernel-portal' });
    const releases = await fetch(base + mount + 'api/releases');
    assert.equal(releases.status, 200);
    assert.deepEqual(await releases.json(), offlineManifest);
    const missing = await fetch(base + mount + 'assets/missing-production-file.js');
    assert.equal(missing.status, 404);
    assert.doesNotMatch(await missing.text(), /<html/i, 'Unknown files must not return the application shell');
  }
  assert.equal(loads, 2, 'Both API mounts must use the injected release loader');
  const font = (await readdir(resolve(distRoot, 'assets'))).find(name => name.endsWith('.woff2'));
  assert.ok(font, 'The build must include a local WOFF2 font');
  const fontResponse = await fetch(base + '/os/assets/' + font);
  assert.equal(fontResponse.status, 200);
  assert.equal(fontResponse.headers.get('content-type'), 'font/woff2');

  const redirect = await fetch(base + '/os', { redirect: 'manual' });
  assert.equal(redirect.status, 308);
  assert.equal(redirect.headers.get('location'), '/os/');
  const post = await rawRequest(port, '/', 'POST');
  assert.equal(post.status, 405);
  assert.equal(post.headers.allow, 'GET, HEAD');
  for (const path of ['/.env', '/os/.git/config', '/../README.md', '/os/%2e%2e/README.md', '/%252e%252e/README.md', '/os/%2e%2e%5cREADME.md']) {
    const result = await rawRequest(port, path);
    assert.equal(result.status, 403, 'Private/traversal path was not denied: ' + path);
    assert.equal(result.body, 'Forbidden\n');
  }
  assert.equal((await rawRequest(port, '/bad%ZZ')).status, 400);
  console.log('PASS: root and /os/ pages, relative assets, MIME types, security headers, API, health, HEAD, missing files, and path restrictions.');

  let upstreamCalls = 0;
  let clock = Date.parse(snapshot.checkedAt);
  const upstream = snapshot.releases.map(release => ({
    draft: false, tag_name: release.tag, name: release.name, published_at: release.publishedAt,
    prerelease: release.prerelease, html_url: release.url, zipball_url: release.sourceUrl,
    assets: release.assets.map(asset => ({ state: 'uploaded', name: asset.name, size: asset.size, browser_download_url: asset.url })),
  }));
  upstream.push({ ...upstream[0], draft: true });
  upstream[0].assets.push({ state: 'uploaded', name: 'untrusted-test-asset', size: 1, browser_download_url: 'https://example.invalid/asset' });
  upstream[0].assets.push({ state: 'new', name: 'pending-test-asset', size: 1, browser_download_url: snapshot.releases[0].assets[0].url });
  const loader = createReleaseLoader({ now: () => clock, fetchImpl: async (url, options) => {
    upstreamCalls += 1;
    assert.equal(url, GITHUB_RELEASES_URL);
    assert.equal(options.redirect, 'error');
    assert.ok(options.signal instanceof AbortSignal);
    return { ok: true, json: async () => upstream };
  } });
  const [first, concurrent] = await Promise.all([loader(), loader()]);
  assert.equal(first.source, 'github');
  const expectedLiveReleases = snapshot.releases.map(release => ({
    ...release,
    sourceUrl: 'https://github.com/V0IDNETWORK/voidkernel/archive/refs/tags/' + encodeURIComponent(release.tag) + '.zip',
  }));
  assert.deepEqual(first.releases, expectedLiveReleases, 'Live source links must use the repository archive URL; drafts, pending assets, and non-repository URLs must be excluded');
  assert.deepEqual(concurrent, first);
  await loader();
  assert.equal(upstreamCalls, 1, 'Fresh/concurrent requests must share cached data');
  clock += 5 * 60 * 1000 + 1;
  await loader();
  assert.equal(upstreamCalls, 2, 'Expired data must refresh after five minutes');
  const offline = createReleaseLoader({ fetchImpl: async () => { throw new Error('Offline test'); }, snapshotPaths: [snapshotPath] });
  assert.deepEqual(await offline(), offlineManifest, 'Upstream failure must identify and preserve the dated snapshot');
  console.log('PASS: fixed GitHub endpoint, draft/asset/URL filtering, concurrent request cache, five-minute expiry, and offline snapshot fallback; no external requests made.');

  const splitTag = 'desktop-split-regression';
  const splitNames = ['void-os-linux-x86_64-20270101.iso.part01', 'void-os-linux-x86_64-20270101.iso.part02'];
  const splitRelease = {
    ...upstream[0], tag_name: splitTag, name: 'VOID OS split desktop image',
    html_url: 'https://github.com/V0IDNETWORK/voidkernel/releases/tag/' + splitTag,
    zipball_url: 'https://api.github.com/repos/V0IDNETWORK/voidkernel/zipball/' + splitTag,
    assets: splitNames.map(name => ({ state: 'uploaded', name, size: 1024 ** 3,
      browser_download_url: 'https://github.com/V0IDNETWORK/voidkernel/releases/download/' + splitTag + '/' + name })),
  };
  const researchRelease = {
    ...splitRelease, tag_name: 'kernel-split-regression', name: 'VOID research kernel',
    html_url: 'https://github.com/V0IDNETWORK/voidkernel/releases/tag/kernel-split-regression',
    zipball_url: 'https://api.github.com/repos/V0IDNETWORK/voidkernel/zipball/kernel-split-regression',
    assets: [{ state: 'uploaded', name: 'voidkernel-x86_64-bootstrap.tar.gz', size: 4096,
      browser_download_url: 'https://github.com/V0IDNETWORK/voidkernel/releases/download/kernel-split-regression/voidkernel-x86_64-bootstrap.tar.gz' }],
  };
  const splitLoader = createReleaseLoader({ fetchImpl: async () => ({ ok: true, json: async () => [splitRelease, researchRelease] }) });
  const split = await splitLoader();
  assert.equal(split.releases[0].track, 'desktop', 'Numbered ISO parts must identify a desktop release');
  assert.deepEqual(split.releases[0].assets.map(asset => asset.name), splitNames, 'Both split download parts must be preserved');
  assert.equal(split.releases[1].track, 'kernel', 'A split desktop release must not displace the research kernel track');
  console.log('PASS: numbered desktop ISO parts retain both downloads and remain separate from the research kernel track.');
} catch (error) {
  console.error('FAIL: ' + error.message);
  process.exitCode = 1;
} finally {
  if (server.listening) {
    await new Promise((fulfill, reject) => server.close(error => error ? reject(error) : fulfill()));
  }
}
