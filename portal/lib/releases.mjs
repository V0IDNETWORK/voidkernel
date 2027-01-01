import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

export const GITHUB_RELEASES_URL = 'https://api.github.com/repos/V0IDNETWORK/voidkernel/releases?per_page=10';
const CACHE_MS = 5 * 60 * 1000;
const TIMEOUT_MS = 6000;
const SNAPSHOTS = [
  fileURLToPath(new URL('../public/releases.json', import.meta.url)),
  fileURLToPath(new URL('../dist/releases.json', import.meta.url)),
];
const REPOSITORY = '/V0IDNETWORK/voidkernel/';

function safeRepositoryUrl(value, kind) {
  if (typeof value !== 'string' || /[\u0000-\u0020\\]/.test(value)) return null;
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password || url.port || url.search || url.hash) return null;
    const path = decodeURIComponent(url.pathname);
    if (path.split('/').some(segment => segment === '.' || segment === '..')) return null;
    const github = url.hostname === 'github.com';
    const api = url.hostname === 'api.github.com';
    const allowed = kind === 'release'
      ? github && path.startsWith(REPOSITORY + 'releases/tag/')
      : kind === 'asset'
        ? github && path.startsWith(REPOSITORY + 'releases/download/')
        : (api && path.startsWith('/repos' + REPOSITORY + 'zipball/'))
          || (github && path.startsWith(REPOSITORY + 'archive/'));
    return allowed ? url.href : null;
  } catch {
    return null;
  }
}

const validDate = value => typeof value === 'string' && Number.isFinite(Date.parse(value));
const hasText = value => typeof value === 'string' && value.trim().length > 0;

function normalizeAsset(asset) {
  if (!asset || !hasText(asset.name) || !Number.isSafeInteger(asset.size) || asset.size < 0) return null;
  const url = safeRepositoryUrl(asset.url, 'asset');
  return url ? { name: asset.name, size: asset.size, url } : null;
}

function normalizeRelease(release) {
  if (!release || !hasText(release.tag) || !hasText(release.name)
      || !validDate(release.publishedAt) || typeof release.prerelease !== 'boolean') return null;
  const url = safeRepositoryUrl(release.url, 'release');
  const sourceUrl = safeRepositoryUrl(release.sourceUrl, 'source');
  if (!url || !sourceUrl || !Array.isArray(release.assets)) return null;
  const assets = release.assets.map(normalizeAsset).filter(Boolean);
  const track = assets.some(asset => /^void-os-(?:linux|desktop)-.*\.iso(?:\.part\d{2})?$/i.test(asset.name)) ? 'desktop' : 'kernel';
  return { tag: release.tag, name: release.name, publishedAt: release.publishedAt, prerelease: release.prerelease, url, sourceUrl, track, assets };
}

function normalizeGitHub(payload, checkedAt) {
  if (!Array.isArray(payload)) throw new Error('Unexpected release response');
  const releases = payload.slice(0, 10).filter(release => release && release.draft === false).map(release => normalizeRelease({
    tag: release.tag_name,
    name: release.name || release.tag_name,
    publishedAt: release.published_at,
    prerelease: release.prerelease,
    url: release.html_url,
    sourceUrl: hasText(release.tag_name)
      ? 'https://github.com' + REPOSITORY + 'archive/refs/tags/' + encodeURIComponent(release.tag_name) + '.zip'
      : null,
    assets: Array.isArray(release.assets) ? release.assets.filter(asset => asset.state === 'uploaded').map(asset => ({
      name: asset.name, size: asset.size, url: asset.browser_download_url,
    })) : [],
  })).filter(Boolean);
  return { checkedAt, source: 'github', releases };
}

async function readSnapshot(paths) {
  for (const path of paths) {
    try {
      const snapshot = JSON.parse(await readFile(path, 'utf8'));
      if (!validDate(snapshot.checkedAt) || !Array.isArray(snapshot.releases)) continue;
      const releases = snapshot.releases.map(normalizeRelease).filter(Boolean);
      if (releases.length !== snapshot.releases.length) continue;
      return { checkedAt: snapshot.checkedAt, source: 'snapshot', releases };
    } catch {
      // A deployment may contain public/, dist/, or both. Try the next curated copy.
    }
  }
  throw new Error('Release information is temporarily unavailable');
}

/** Fixed-repository public releases, with bounded requests and a clearly dated fallback. */
export function createReleaseLoader({
  fetchImpl = globalThis.fetch,
  snapshotPaths = SNAPSHOTS,
  now = Date.now,
  cacheMs = CACHE_MS,
  timeoutMs = TIMEOUT_MS,
} = {}) {
  let cached;
  let expiresAt = 0;
  let pending;

  async function refresh() {
    try {
      const response = await fetchImpl(GITHUB_RELEASES_URL, {
        method: 'GET',
        headers: {
          Accept: 'application/vnd.github+json',
          'X-GitHub-Api-Version': '2022-11-28',
          'User-Agent': 'VOIDKERNEL-Portal/1.0',
        },
        redirect: 'error',
        signal: AbortSignal.timeout(timeoutMs),
      });
      if (!response.ok) throw new Error('GitHub releases request failed');
      return normalizeGitHub(await response.json(), new Date(now()).toISOString());
    } catch {
      return readSnapshot(snapshotPaths);
    }
  }

  return async function releaseLoader() {
    if (cached && now() < expiresAt) return cached;
    if (!pending) {
      pending = refresh().then(result => {
        cached = result;
        expiresAt = now() + cacheMs;
        return result;
      }).finally(() => { pending = undefined; });
    }
    return pending;
  };
}

export const loadReleases = createReleaseLoader();
