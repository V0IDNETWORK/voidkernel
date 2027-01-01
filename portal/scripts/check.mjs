import assert from 'node:assert/strict';
import { readFile, readdir, realpath, stat } from 'node:fs/promises';
import { dirname, extname, isAbsolute, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { guides } from '../src/data/guides.js';

const portalRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const repoRoot = await realpath(resolve(portalRoot, '..'));
const guideIds = ['start', 'install', 'kernel', 'architecture', 'releases', 'contribute'];
const within = (root, target) => {
  const path = relative(root, target);
  return path === '' || (!isAbsolute(path) && path !== '..' && !path.startsWith('..' + sep));
};

function bilingual(value, location) {
  assert.ok(value && typeof value === 'object', location + ': bilingual text is required');
  for (const language of ['en', 'fa']) {
    assert.equal(typeof value[language], 'string', location + '.' + language + ': expected text');
    assert.ok(value[language].trim(), location + '.' + language + ': text is empty');
  }
  assert.match(value.fa, /\p{Script=Arabic}/u, location + '.fa: Persian text is required');
}

async function validateGuides() {
  assert.deepEqual(Object.keys(guides).sort(), [...guideIds].sort(), 'Expected all six portal guides');
  for (const id of guideIds) {
    const guide = guides[id];
    bilingual(guide.title, id + '.title');
    bilingual(guide.subtitle, id + '.subtitle');
    assert.ok(Array.isArray(guide.sections) && guide.sections.length > 0, id + ': guide sections are required');
    for (const [index, section] of guide.sections.entries()) {
      const location = id + '.sections[' + index + ']';
      bilingual(section.heading, location + '.heading');
      bilingual(section.text, location + '.text');
      if (section.code !== undefined) {
        assert.ok(typeof section.code === 'string' && section.code.trim(), location + '.code: expected a nonempty command');
      }
    }
    assert.ok(guide.sourcePath, id + ': sourcePath is required to verify the public documentation snapshot');
    if (guide.sourcePath !== undefined) {
      assert.ok(typeof guide.sourcePath === 'string' && guide.sourcePath.trim(), id + ': invalid sourcePath');
      assert.ok(!isAbsolute(guide.sourcePath), id + ': sourcePath must be repository-relative');
      const source = resolve(repoRoot, guide.sourcePath);
      assert.ok(within(repoRoot, source), id + ': sourcePath escapes the repository');
      const actual = await realpath(source);
      assert.ok(within(repoRoot, actual), id + ': sourcePath points outside the repository');
      assert.ok((await stat(actual)).isFile(), id + ': sourcePath must identify a file');
      const snapshot = await realpath(resolve(portalRoot, 'public', 'docs', id + '.md'));
      assert.ok(within(await realpath(resolve(portalRoot, 'public', 'docs')), snapshot), id + ': documentation snapshot points outside public/docs');
      assert.deepEqual(await readFile(snapshot), await readFile(actual), id + ': public/docs/' + id + '.md is stale; review and refresh it from ' + guide.sourcePath);
    }
  }
  console.log('PASS: all six guides have English/Persian content, valid source links, and exact public documentation snapshots.');
}

async function validateConfiguration() {
  const config = JSON.parse(await readFile(resolve(portalRoot, 'vercel.json'), 'utf8'));
  const packageJson = JSON.parse(await readFile(resolve(portalRoot, 'package.json'), 'utf8'));
  assert.equal(config.framework, 'vite', 'Vercel must use the Vite framework');
  assert.equal(config.outputDirectory, 'dist', 'Vercel must publish only portal/dist');
  assert.equal(config.buildCommand, 'npm run build', 'Vercel build command must use the package build script');
  assert.match(packageJson.scripts?.build || '', /^vite build(?:\s|$)/, 'Missing Vite production build script');
  assert.equal(packageJson.type, 'module', 'The portal requires JavaScript modules');
  assert.ok(within(portalRoot, resolve(portalRoot, config.outputDirectory)), 'Build output escapes the portal');
  console.log('PASS: Vercel framework, build command, and output directory are consistent.');
  return resolve(portalRoot, config.outputDirectory);
}

async function validateBuild(outputRoot) {
  try {
    await stat(outputRoot);
  } catch (error) {
    if (error.code === 'ENOENT') {
      console.log('SKIP: no dist directory yet; run npm run build to check production asset references.');
      return;
    }
    throw error;
  }
  const canonicalOutput = await realpath(outputRoot);
  assert.ok(within(await realpath(portalRoot), canonicalOutput), 'Build output points outside the portal');
  for (const id of guideIds) {
    const builtDoc = resolve(outputRoot, 'docs', id + '.md');
    assert.deepEqual(await readFile(builtDoc), await readFile(resolve(portalRoot, 'public', 'docs', id + '.md')), id + ': built documentation snapshot is missing or stale; run npm run build');
  }
  const indexPath = resolve(outputRoot, 'index.html');
  const html = await readFile(indexPath, 'utf8');
  assert.match(html, /<script\b[^>]*\bsrc=["'][^"']+\.js(?:\?[^"']*)?["']/i, 'Built index has no JavaScript entry');
  const references = new Set();
  let fileCount = 0;

  async function checkReference(raw, owner, rootRelative = false) {
    const reference = raw.trim().replaceAll('&amp;', '&');
    if (!reference || /^(?:[a-z][a-z\d+.-]*:|\/\/|#)/i.test(reference)) return;
    const pathname = decodeURIComponent(reference.split(/[?#]/, 1)[0]);
    if (!pathname) return;
    const key = relative(outputRoot, owner) + ' -> ' + pathname;
    if (references.has(key)) return;
    references.add(key);
    const target = pathname.startsWith('/') || rootRelative
      ? resolve(outputRoot, pathname.replace(/^\/+/, ''))
      : resolve(dirname(owner), pathname);
    assert.ok(within(outputRoot, target), 'Asset reference escapes dist: ' + key);
    let canonical;
    try {
      canonical = await realpath(target);
    } catch (error) {
      if (error.code === 'ENOENT') throw new Error('Missing built asset: ' + key);
      throw error;
    }
    assert.ok(within(canonicalOutput, canonical), 'Asset points outside dist: ' + key);
    assert.ok((await stat(canonical)).isFile(), 'Asset reference is not a file: ' + key);
  }

  async function walk(directory) {
    for (const entry of await readdir(directory, { withFileTypes: true })) {
      const path = resolve(directory, entry.name);
      if (entry.isDirectory()) {
        await walk(path);
        continue;
      }
      assert.ok(entry.isFile(), 'Unexpected non-file build artifact: ' + path);
      fileCount += 1;
      const extension = extname(path);
      if (!['.html', '.css', '.js', '.mjs'].includes(extension)) continue;
      const source = await readFile(path, 'utf8');
      if (extension === '.html') {
        for (const match of source.matchAll(/\b(?:src|href)\s*=\s*(["'])([^"']+)\1/gi)) {
          await checkReference(match[2], path);
        }
      }
      if (extension === '.css') {
        for (const match of source.matchAll(/url\(\s*(["']?)([^"')]+)\1\s*\)/gi)) {
          await checkReference(match[2], path);
        }
        for (const match of source.matchAll(/@import\s+(["'])([^"']+)\1/gi)) {
          await checkReference(match[2], path);
        }
      }
      if (extension === '.js' || extension === '.mjs') {
        for (const match of source.matchAll(/\bimport\s*\(\s*(["'])([^"']+)\1\s*\)/g)) {
          await checkReference(match[2], path);
        }
        for (const match of source.matchAll(/\b(?:from|import)\s*(["'])(\.{1,2}\/[^"']+)\1/g)) {
          await checkReference(match[2], path);
        }
        for (const match of source.matchAll(/["'](\/?assets\/[^"'\s]+)["']/g)) {
          await checkReference(match[1], path, true);
        }
        for (const match of source.matchAll(/new URL\(\s*(["'])([^"']+)\1\s*,\s*import\.meta\.url\s*\)/g)) {
          await checkReference(match[2], path);
        }
      }
    }
  }

  await walk(outputRoot);
  assert.ok(references.size > 0, 'No production asset references were checked');
  console.log('PASS: ' + fileCount + ' production files and ' + references.size + ' local asset references are valid.');
}

try {
  await validateGuides();
  const outputRoot = await validateConfiguration();
  await validateBuild(outputRoot);
} catch (error) {
  console.error('FAIL: ' + error.message);
  process.exitCode = 1;
}
