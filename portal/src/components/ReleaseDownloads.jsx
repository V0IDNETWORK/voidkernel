import { useEffect, useId, useRef, useState } from 'react';
import { AlertCircle, ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, Box, Check, Cpu, ExternalLink, FileArchive, FileCheck2, LoaderCircle, Monitor, RefreshCw, Tag } from 'lucide-react';
import './release-downloads.css';

const REPOSITORY_PATH = '/V0IDNETWORK/voidkernel';
const ARCHITECTURES = [{ id: 'x86_64', label: 'x86_64' }, { id: 'aarch64', label: 'ARM64' }, { id: 'riscv64', label: 'RISC-V' }];
const copy = {
  enter: ['Enter the VOID', 'به دنیای VOID قدم بگذار'],
  title: ['Choose your next frontier.', 'مسیر بعدی خودت را انتخاب کن.'],
  subtitle: ['Real release files. Direct from GitHub.', 'فایل‌های واقعی انتشار، مستقیم از گیت‌هاب.'],
  kernel: ['Research kernel', 'کرنل پژوهشی'], desktop: ['VOID OS Desktop', 'دسکتاپ VOID OS'], architecture: ['Architecture', 'معماری'],
  loading: ['Checking GitHub releases…', 'در حال بررسی انتشارهای گیت‌هاب…'],
  failed: ['Release information is temporarily unavailable.', 'اطلاعات انتشار فعلاً در دسترس نیست.'],
  failedHelp: ['Try again, or open the release guide for another way to get started.', 'دوباره تلاش کن یا از راهنمای انتشار برای شروع کمک بگیر.'],
  retry: ['Try again', 'تلاش دوباره'], snapshot: ['Checked release snapshot', 'نسخهٔ بررسی‌شدهٔ فهرست انتشار'],
  snapshotNote: ['Live release checks are unavailable. These links are from the checked release snapshot.', 'بررسی زندهٔ انتشار در دسترس نیست. این لینک‌ها از فهرست انتشار بررسی‌شده هستند.'],
  checked: ['Checked', 'بررسی‌شده در'],
  prerelease: ['Pre-release', 'پیش‌انتشار'], released: ['Release', 'انتشار'], published: ['Published', 'منتشرشده در'],
  researchNote: ['Experimental research builds for QEMU. These files are not the Linux desktop ISO.', 'ساخت‌های پژوهشی آزمایشی برای QEMU. این فایل‌ها ISO دسکتاپ لینوکسی نیستند.'],
  emptyTitle: ['The desktop is still taking shape.', 'دسکتاپ هنوز در حال ساخته‌شدن است.'],
  emptyText: ['A public VOID OS Desktop ISO has not been released. Explore the available research kernel builds while desktop release work continues.', 'ISO عمومی دسکتاپ VOID OS هنوز منتشر نشده است. تا آماده‌شدن نسخهٔ دسکتاپ، ساخت‌های موجود کرنل پژوهشی را تجربه کن.'],
  switchKernel: ['Explore research builds', 'مشاهدهٔ ساخت‌های پژوهشی'],
  emptyKernelTitle: ['No research release is available yet.', 'هنوز نسخهٔ پژوهشی در دسترس نیست.'],
  emptyKernelText: ['Read the build guide to build the research kernel from source.', 'برای ساخت کرنل پژوهشی از سورس، راهنمای ساخت را بخوان.'],
  noAssets: ['This release has no download for the selected architecture. Check the release notes or choose another architecture.', 'این انتشار برای معماری انتخاب‌شده فایل ندارد. یادداشت‌های انتشار را ببین یا معماری دیگری انتخاب کن.'],
  complete: ['Complete bootstrap bundle', 'بستهٔ کامل بوت‌استرپ'], bootstrap: ['Architecture bootstrap', 'بوت‌استرپ معماری'],
  image: ['Desktop ISO image', 'ایمیج ISO دسکتاپ'], imagePart: ['Desktop ISO part', 'بخش ایمیج ISO دسکتاپ'], releaseFile: ['Release file', 'فایل انتشار'],
  checksum: ['SHA-256 checksums', 'چک‌سام‌های SHA-256'], download: ['Download', 'دانلود'],
  notes: ['Release notes', 'یادداشت‌های انتشار'], source: ['Source archive', 'آرشیو سورس'],
  buildGuide: ['Build and boot guide', 'راهنمای ساخت و بوت'], installGuide: ['Installation guide', 'راهنمای نصب'], releaseGuide: ['Release guide', 'راهنمای انتشار'],
  fileList: ['Release downloads', 'فایل‌های انتشار'], unavailableSize: ['Size unavailable', 'اندازه مشخص نیست'],
};

// Treat all release metadata as external input. Download buttons can only point
// to this project's GitHub release assets; source archives are labeled separately.
function githubUrl(value, kind) {
  if (typeof value !== 'string') return null;
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.hostname !== 'github.com' || url.port || url.username || url.password) return null;
    if (kind === 'asset' && !url.pathname.startsWith(REPOSITORY_PATH + '/releases/download/')) return null;
    if (kind === 'release' && !url.pathname.startsWith(REPOSITORY_PATH + '/releases/tag/')) return null;
    if (kind === 'source' && !url.pathname.startsWith(REPOSITORY_PATH + '/archive/')) return null;
    return url.href;
  } catch { return null; }
}

function normalize(payload) {
  if (!payload || !Array.isArray(payload.releases)) throw new Error('Invalid release response');
  const releases = payload.releases
    .filter(release => release && typeof release.tag === 'string' && ['kernel', 'desktop'].includes(release.track) && Array.isArray(release.assets))
    .map(release => ({
      tag: release.tag, name: typeof release.name === 'string' ? release.name : release.tag,
      track: release.track, publishedAt: typeof release.publishedAt === 'string' ? release.publishedAt : null,
      prerelease: release.prerelease === true, url: githubUrl(release.url, 'release'), sourceUrl: githubUrl(release.sourceUrl, 'source'),
      assets: release.assets.map(asset => ({ name: typeof asset?.name === 'string' ? asset.name : '', size: Number.isFinite(asset?.size) && asset.size >= 0 ? asset.size : null, url: githubUrl(asset?.url, 'asset') })).filter(asset => asset.name && asset.url),
    }))
    .sort((a, b) => (Date.parse(b.publishedAt) || 0) - (Date.parse(a.publishedAt) || 0));
  return { releases, source: payload.source === 'snapshot' ? 'snapshot' : 'github', checkedAt: typeof payload.checkedAt === 'string' && !Number.isNaN(Date.parse(payload.checkedAt)) ? payload.checkedAt : null };
}

async function fetchReleases(path, signal) {
  const controller = new AbortController();
  const abort = () => controller.abort();
  signal.addEventListener('abort', abort, { once: true });
  if (signal.aborted) controller.abort();
  const timer = window.setTimeout(abort, 6500);
  try {
    const response = await fetch(new URL(path, document.baseURI), { headers: { Accept: 'application/json' }, signal: controller.signal, cache: 'no-cache' });
    if (!response.ok) throw new Error('Release response unavailable');
    return normalize(await response.json());
  } finally {
    window.clearTimeout(timer);
    signal.removeEventListener('abort', abort);
  }
}

function formatSize(size, lang, fallback) {
  if (size === null) return fallback;
  const number = new Intl.NumberFormat(lang === 'fa' ? 'fa-IR' : 'en-US', { maximumFractionDigits: size >= 1024 ? 2 : 0 });
  if (size < 1024) return number.format(size) + ' B';
  if (size < 1024 ** 2) return number.format(size / 1024) + ' KiB';
  if (size < 1024 ** 3) return number.format(size / 1024 ** 2) + ' MiB';
  return number.format(size / 1024 ** 3) + ' GiB';
}

function matchesArchitecture(name, arch) {
  const lower = name.toLowerCase();
  const match = lower.match(/(?:^|[-_.])(x86_64|amd64|aarch64|arm64|riscv64|risc-v)(?:[-_.]|$)/);
  if (!match) return true; // Shared ZIP bundles and checksum manifests apply to every port.
  const canonical = { amd64: 'x86_64', arm64: 'aarch64', 'risc-v': 'riscv64' };
  return (canonical[match[1]] || match[1]) === arch;
}

export default function ReleaseDownloads({ lang = 'en', onGuide }) {
  const t = key => copy[key][lang === 'fa' ? 1 : 0];
  const [track, setTrack] = useState('kernel');
  const [arch, setArch] = useState('x86_64');
  const [attempt, setAttempt] = useState(0);
  const [data, setData] = useState({ status: 'loading', releases: [], snapshot: false, checkedAt: null });
  const tabRefs = useRef({});
  const id = useId();

  useEffect(() => {
    const controller = new AbortController();
    setData({ status: 'loading', releases: [], snapshot: false, checkedAt: null });
    (async () => {
      try {
        const result = await fetchReleases('api/releases', controller.signal);
        if (!controller.signal.aborted) setData({ ...result, status: 'ready', snapshot: result.source === 'snapshot' });
      } catch {
        if (controller.signal.aborted) return;
        try {
          const result = await fetchReleases('releases.json', controller.signal);
          if (!controller.signal.aborted) setData({ ...result, status: 'ready', source: 'snapshot', snapshot: true });
        } catch {
          if (!controller.signal.aborted) setData({ status: 'error', releases: [], snapshot: false, checkedAt: null });
        }
      }
    })();
    return () => controller.abort();
  }, [attempt]);

  function selectTrack(next) { setTrack(next); if (next === 'desktop') setArch('x86_64'); }
  function tabKey(event) {
    const order = ['kernel', 'desktop'];
    let index = order.indexOf(track);
    if (event.key === 'Home') index = 0;
    else if (event.key === 'End') index = order.length - 1;
    else if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      const direction = (event.key === 'ArrowRight' ? 1 : -1) * (lang === 'fa' ? -1 : 1);
      index = (index + direction + order.length) % order.length;
    } else return;
    event.preventDefault();
    selectTrack(order[index]);
    tabRefs.current[order[index]]?.focus();
  }

  const release = data.releases.find(item => item.track === track);
  const assetOrder = asset => /^sha(?:256|512)sums/i.test(asset.name) ? 2 : /\.zip$/i.test(asset.name) ? 1 : 0;
  const assets = release?.assets.filter(asset => matchesArchitecture(asset.name, arch)).sort((a, b) => assetOrder(a) - assetOrder(b)) || [];
  const date = release?.publishedAt && !Number.isNaN(Date.parse(release.publishedAt))
    ? new Intl.DateTimeFormat(lang === 'fa' ? 'fa-IR' : 'en-US', { dateStyle: 'medium', timeZone: 'UTC' }).format(new Date(release.publishedAt)) : null;
  const checkedDate = data.checkedAt ? new Intl.DateTimeFormat(lang === 'fa' ? 'fa-IR' : 'en-US', { dateStyle: 'medium', timeZone: 'UTC' }).format(new Date(data.checkedAt)) : null;

  return <div className="download-modal-content release-downloads" dir={lang === 'fa' ? 'rtl' : 'ltr'}>
    <span className="eyebrow">{t('enter')}</span>
    <h2 id="dialog-title" tabIndex={-1}>{t('title')}</h2>
    <p className="modal-description">{t('subtitle')}</p>
    <div className="track-tabs" role="tablist" aria-label={t('title')} onKeyDown={tabKey}>
      {['kernel', 'desktop'].map(item => <button key={item} ref={node => { tabRefs.current[item] = node; }} role="tab" type="button" id={`${id}-${item}-tab`} aria-controls={`${id}-${item}-panel`} aria-selected={track === item} tabIndex={track === item ? 0 : -1} onClick={() => selectTrack(item)}>{item === 'kernel' ? <Cpu size={17} /> : <Monitor size={17} />}{t(item)}</button>)}
    </div>
    {['kernel', 'desktop'].map(item => <div key={item} role="tabpanel" id={`${id}-${item}-panel`} aria-labelledby={`${id}-${item}-tab`} hidden={track !== item} tabIndex={0}>
      {track === item && <>
        <div className="arch-selector rd-architecture"><span>{t('architecture')}</span><div role="group" aria-label={t('architecture')}>{(track === 'kernel' ? ARCHITECTURES : ARCHITECTURES.slice(0, 1)).map(option => <button key={option.id} type="button" aria-pressed={arch === option.id} onClick={() => setArch(option.id)}><span dir="ltr">{option.label}</span>{arch === option.id && <Check size={12} />}</button>)}</div></div>
        {data.status === 'loading' && <div className="rd-state" role="status"><LoaderCircle size={25} className="rd-loader" /><p>{t('loading')}</p></div>}
        {data.status === 'error' && <div className="rd-state rd-error" role="alert"><AlertCircle size={27} /><h3>{t('failed')}</h3><p>{t('failedHelp')}</p><button className="button button-outline" type="button" onClick={() => setAttempt(value => value + 1)}><RefreshCw size={15} />{t('retry')}</button></div>}
        {data.status === 'ready' && !release && <div className="release-panel rd-empty"><span className="release-icon">{track === 'desktop' ? <Box size={29} /> : <Cpu size={29} />}</span><h3>{t(track === 'desktop' ? 'emptyTitle' : 'emptyKernelTitle')}</h3><p>{t(track === 'desktop' ? 'emptyText' : 'emptyKernelText')}</p>{track === 'desktop' && <button className="button button-outline" type="button" onClick={() => { selectTrack('kernel'); tabRefs.current.kernel?.focus(); }}>{t('switchKernel')}<ArrowRight size={15} /></button>}</div>}
        {data.status === 'ready' && release && <div className="rd-release">
          <div className="rd-release-heading"><div><span className="rd-release-tag"><Tag size={13} /><span dir="ltr">{release.tag}</span></span><h3>{release.name}</h3>{date && <p>{t('published')} <time dateTime={release.publishedAt}>{date}</time></p>}</div><span className={'source-badge' + (release.prerelease ? ' rd-prerelease' : '')}>{release.prerelease && <span className="status-dot" />}{t(release.prerelease ? 'prerelease' : 'released')}</span></div>
          {track === 'kernel' && <p className="rd-research-note"><Cpu size={14} /><span>{t('researchNote')}</span></p>}
          {assets.length ? <ul className="rd-assets" aria-label={t('fileList')}>{assets.map(asset => {
            const checksum = /^sha(?:256|512)sums(?:\.txt)?(?:\.asc)?$/i.test(asset.name);
            const bundle = /\.zip$/i.test(asset.name) && !/(?:x86_64|aarch64|riscv64)/i.test(asset.name);
            const label = checksum ? 'checksum' : track === 'desktop'
              ? /\.iso\.part\d{2}$/i.test(asset.name) ? 'imagePart' : /\.iso$/i.test(asset.name) ? 'image' : 'releaseFile'
              : bundle ? 'complete' : 'bootstrap';
            return <li key={asset.url}><a href={asset.url} target="_blank" rel="noreferrer" className={checksum ? 'rd-asset rd-checksum' : 'rd-asset'} aria-label={`${t('download')}: ${asset.name}`}><span className="rd-file-icon">{checksum ? <FileCheck2 size={20} /> : <FileArchive size={20} />}</span><span className="rd-file-content"><b>{t(label)}</b><span className="rd-filename" dir="ltr">{asset.name}</span></span><span className="rd-file-meta"><span dir="ltr">{formatSize(asset.size, lang, t('unavailableSize'))}</span><ArrowDownToLine size={16} /></span></a></li>;
          })}</ul> : <p className="rd-no-assets">{t('noAssets')}</p>}
          <div className="rd-secondary-links">{release.url && <a href={release.url} target="_blank" rel="noreferrer">{t('notes')}<ExternalLink size={13} /></a>}{release.sourceUrl && <a href={release.sourceUrl} target="_blank" rel="noreferrer">{t('source')}<ArrowUpRight size={14} /></a>}</div>
        </div>}
        {data.status === 'ready' && data.snapshot && <p className="rd-snapshot" role="status"><span className="status-dot" /><span><b>{t('snapshot')}</b><span>{t('snapshotNote')}</span>{checkedDate && <time className="rd-checked-date" dateTime={data.checkedAt}>{t('checked')} {checkedDate}</time>}</span><button type="button" className="icon-button" aria-label={t('retry')} onClick={() => setAttempt(value => value + 1)}><RefreshCw size={14} /></button></p>}
        <button className="download-guide rd-guide" type="button" onClick={() => onGuide?.(data.status === 'error' ? 'releases' : track === 'kernel' ? 'kernel' : 'install')}><BookOpen size={15} />{t(data.status === 'error' ? 'releaseGuide' : track === 'kernel' ? 'buildGuide' : 'installGuide')}<ArrowRight size={14} /></button>
      </>}
    </div>)}
  </div>;
}
