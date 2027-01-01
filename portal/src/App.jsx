import { useEffect, useRef, useState } from 'react';
import { ArrowDown, ArrowRight, ArrowUpRight, AudioLines, BookOpen, Box, Check, ChevronDown, Code2, Command, Copy, Cpu, Download, ExternalLink, FileCode2, FileText, Folder, Github, Globe2, Layers3, Maximize2, Menu, Minus, Monitor, Play, Settings2, ShieldCheck, Sparkles, Terminal, X } from 'lucide-react';
import ReleaseDownloads from './components/ReleaseDownloads';
import MakerSection from './components/MakerSection';
import CoreStage from './components/CoreStage';
import ProjectShowcase from './components/ProjectShowcase';
import NetworkBrand from './components/NetworkBrand';
import { guides } from './data/guides';


const REPO = 'https://github.com/V0IDNETWORK/voidkernel';
const words = {
  lab: ['Repos & tools', 'ریپو و ابزارها'], maker: ['Maker', 'سازنده'], networkLine: ['Independent systems / Open possibilities', 'سیستم‌های مستقل / امکان‌های باز'],
  ecosystemLabel: ['The VOID ecosystem', 'اکوسیستم VOID'], buildersLabel: ['For the builders', 'برای سازنده‌ها'], enterLabel: ['Enter the VOID', 'به دنیای VOID قدم بگذار'],
  desktopLabel: ['VOID Desktop', 'دسکتاپ VOID'], openLabel: ['Open by nature', 'آزاد در ذات'],
  helloExplorer: ['Hello, explorer.', 'سلام، کاوشگر.'], desktopConcept: ['VOID OS / Desktop concept', 'VOID OS / طرح دسکتاپ'],
  workspaceLabel: ['VOID workspace', 'فضای کار VOID'], fieldNotes: ['VOID field notes', 'یادداشت‌های VOID'], builtYours: ['Built to be yours.', 'ساخته‌شده برای تو.'],
  documents: ['Documents', 'اسناد'], terminalWelcome: ['Welcome to VOID.', 'به VOID خوش آمدی.'],
  terminalAbout: ['VOID OS Desktop / V0IDNETWORK\nOpen source. In development.\nBrowser interface preview.', 'دسکتاپ VOID OS / V0IDNETWORK\nمتن‌باز. در حال توسعه.\nپیش‌نمایش رابط در مرورگر.'],
  developerProfile: ['Developer profile\nInspect the source profile before installing packages.\nSee the package manager documentation for current contents.', 'پروفایل توسعه‌دهنده\nپیش از نصب بسته‌ها، سورس پروفایل را بررسی کنید.\nبرای محتوای فعلی، مستندات مدیر بسته را ببینید.'],
  explore: ['Explore', 'کاوش'], ecosystem: ['Ecosystem', 'اکوسیستم'], developers: ['Developers', 'توسعه‌دهندگان'], resources: ['Resources', 'منابع'],
  getVoid: ['Get Void OS', 'دریافت Void OS'], preview: ['Launch preview', 'پیش‌نمایش تعاملی'], menu: ['Toggle navigation', 'باز کردن فهرست'],
  heroBadge: ['Independent by design. Open by nature.', 'مستقل در طراحی. آزاد در ذات.'], development: ['In development', 'در حال توسعه'],
  heroOne: ['Your machine.', 'سیستم تو.'], heroTwo: ['Your rules.', 'قوانین تو.'],
  heroDescription: ['An open source universe for developers, explorers, and people who build differently. Welcome to the other side of computing.', 'دنیایی متن‌باز برای توسعه‌دهنده‌ها، کاوشگرها و کسانی که متفاوت می‌سازند. به سوی دیگر دنیای کامپیوتر خوش آمدی.'],
  exploreSystem: ['Explore the system', 'کشف سیستم‌عامل'], openSource: ['Open source', 'متن‌باز'], builtDifferent: ['Built different', 'ساخته‌شده برای تفاوت'], byCommunity: ['Community driven', 'با مشارکت جامعه'],
  coreLabel: ['THE VOID CORE', 'هستهٔ وُید'], coreHint: ['Drag to explore', 'برای چرخش بکشید'], pause: ['Pause 3D animation', 'توقف انیمیشن سه‌بعدی'], resume: ['Resume 3D animation', 'ادامهٔ انیمیشن سه‌بعدی'],
  coreCaption: ['A different perspective changes everything.', 'یک نگاه متفاوت، همه‌چیز را تغییر می‌دهد.'], scroll: ['Scroll to discover', 'بیشتر کشف کن'],
  manifesto: ['Made for the way you think.', 'برای شیوهٔ فکر کردن تو.'],
  previewLabel: ['YOUR NEXT WORKSPACE', 'فضای کار بعدی تو'], experienceTitle: ['Less friction.\nMore possibility.', 'مانع کمتر.\nامکان بیشتر.'],
  experienceDescription: ['A considered desktop, tools that get out of your way, and the freedom to make it yours. Meet a workspace with a different energy.', 'یک دسکتاپ حساب‌شده، ابزارهایی که مسیرت را باز می‌کنند و آزادی برای ساختن فضای خودت. با حال‌وهوای تازه‌ای از کار آشنا شو.'],
  interactive: ['Interactive interface concept', 'طرح تعاملی رابط کاربری'], previewFootnote: ['Browser interface preview · not a running OS', 'پیش‌نمایش رابط در مرورگر · سیستم‌عامل واقعی نیست'],
  power: ['Power without the noise.', 'قدرت، بدون شلوغی.'], powerSub: ['Thoughtful by default. Yours by choice.', 'حساب‌شده از ابتدا. شخصی با انتخاب تو.'],
  featureDesktop: ['A space that feels like you.', 'فضایی شبیه خودت.'], featureDesktopDesc: ['VOID OS Desktop brings together Linux LTS, a Wayland workspace, and the tools to build your own environment.', 'دسکتاپ VOID، لینوکس LTS، محیط Wayland و ابزارهای لازم برای ساختن دنیای خودت را کنار هم می‌آورد.'],
  featureKernel: ['Down to the kernel.', 'تا عمق کرنل.'], featureKernelDesc: ['A separate research kernel. An x86_64 graphical desktop. ARM64 and RISC-V serial ports. Room to explore.', 'یک کرنل پژوهشی مستقل، دسکتاپ گرافیکی x86_64 و پورت‌های سریال ARM64 و RISC-V. فضایی برای کشف کردن.'],
  featurePackages: ['Your tools. In one place.', 'ابزارهای تو. یک‌جا.'], featurePackagesDesc: ['Explore software profiles and manage packages with the native VPM and VPK tools.', 'پروفایل‌های نرم‌افزاری را بررسی کن و بسته‌ها را با ابزارهای بومی VPM و VPK مدیریت کن.'],
  featureOpen: ['Nothing behind closed doors.', 'چیزی پشت درهای بسته نیست.'], featureOpenDesc: ['Read the source. Follow the decisions. Build something unexpected. The project source is MIT licensed.', 'سورس را بخوان. تصمیم‌ها را دنبال کن. چیزی غیرمنتظره بساز. کد پروژه با مجوز MIT در دسترس است.'],
  architecture: ['Explore the architecture', 'معماری را بشناس'], kernelGuide: ['Meet the research kernel', 'آشنایی با کرنل پژوهشی'], readSource: ['Read the source', 'مشاهدهٔ سورس'], learnMore: ['Learn more', 'بیشتر بدان'],
  buildTitle: ['Built for the\nbeautifully curious.', 'برای ذهن‌های\nکنجکاو و خلاق.'], buildDesc: ['From your first line to your next big idea. Go beneath the interface and make something that is entirely yours.', 'از اولین خط کد تا ایدهٔ بزرگ بعدی. از ظاهر فراتر برو و چیزی بساز که کاملاً مال خودت باشد.'],
  docs: ['Read the docs', 'مطالعهٔ مستندات'], copy: ['Copy command', 'کپی دستور'], copied: ['Copied to clipboard', 'در کلیپ‌بورد کپی شد'], copyFailed: ['Could not copy. Select and copy the command manually.', 'کپی انجام نشد. دستور را انتخاب و دستی کپی کنید.'],
  buildNote: ['Research kernel · Linux / Ubuntu on WSL', 'کرنل پژوهشی · لینوکس / اوبونتو در WSL'],
  downloadTitle: ['Step into\nsomething different.', 'به دنیایی\nمتفاوت قدم بگذار.'], downloadDesc: ['Start with the source. Explore the architecture. Be part of what comes next.', 'از سورس شروع کن. معماری را کشف کن. بخشی از اتفاق بعدی باش.'],
  desktopName: ['VOID OS Desktop', 'دسکتاپ VOID OS'], desktopTrack: ['The Linux desktop track', 'مسیر دسکتاپ لینوکسی'], sourceAvailable: ['Source available', 'سورس در دسترس است'], publicPending: ['Downloads via GitHub Releases', 'دانلود از GitHub Releases'],
  chooseBuild: ['Choose a download', 'انتخاب نسخه برای دانلود'], installGuide: ['Installation guide', 'راهنمای نصب'], requirements: ['Recommended virtual machine', 'ماشین مجازی پیشنهادی'], memory: ['Memory', 'حافظه'], storage: ['Blank disk', 'دیسک خالی'], processors: ['Virtual CPUs', 'پردازندهٔ مجازی'],
  releaseNotice: ['Explore published builds, release notes, and checksums on GitHub Releases.', 'نسخه‌های منتشرشده، یادداشت‌های انتشار و چک‌سام‌ها را در GitHub Releases ببین.'],
  resourcesTitle: ['Find your next rabbit hole.', 'مسیر بعدی کشفت را پیدا کن.'], gettingStarted: ['Getting started', 'شروع کار'], gettingStartedDesc: ['Find your way around the VOID.', 'مسیرت را در دنیای VOID پیدا کن.'], kernelDoc: ['Under the hood', 'پشت صحنهٔ سیستم'], kernelDocDesc: ['The architecture, explained.', 'معماری سیستم را بشناس.'], community: ['Build with us', 'با ما بساز'], communityDesc: ['The next chapter is open.', 'فصل بعدی برای همه باز است.'],
  footerLine: ['A different kind of operating system.', 'نگاهی متفاوت به سیستم‌عامل.'], backTop: ['Back to top', 'بازگشت به بالا'], madeBy: ['An independent project by', 'پروژه‌ای مستقل از'], license: ['MIT licensed source', 'کد با مجوز MIT'], releaseStatus: ['Release status', 'وضعیت انتشار'], close: ['Close dialog', 'بستن پنجره'],
  selectTrack: ['Choose your starting point.', 'نقطهٔ شروع خودت را انتخاب کن.'], selectTrackDesc: ['Two paths. One independent vision.', 'دو مسیر. یک نگاه مستقل.'], researchKernel: ['Research kernel', 'کرنل پژوهشی'],
  releasePendingTitle: ['Good things take building.', 'چیزهای خوب، ساخته می‌شوند.'], releasePendingDesc: ['The public desktop ISO is not released yet. Get the source now, read the installation guide, or explore the browser preview.', 'نسخهٔ عمومی ISO دسکتاپ هنوز منتشر نشده است. سورس را دریافت کن، راهنمای نصب را بخوان یا پیش‌نمایش مرورگر را تجربه کن.'],
  downloadSource: ['Download source ZIP', 'دانلود سورس ZIP'], viewRelease: ['View release status', 'مشاهدهٔ وضعیت انتشار'],
  researchDesc: ['Build and explore the independent kernel in QEMU. x86_64 has a graphical desktop; ARM64 and RISC-V have serial consoles.', 'کرنل مستقل را در QEMU بساز و تجربه کن. x86_64 دسکتاپ گرافیکی دارد؛ ARM64 و RISC-V از کنسول سریال استفاده می‌کنند.'],
  buildGuide: ['Build guide', 'راهنمای ساخت'], architectureLabel: ['Architecture', 'معماری'], guideOriginal: ['View original document', 'مشاهدهٔ سند اصلی'],
  desktopPreview: ['Desktop preview', 'پیش‌نمایش دسکتاپ'], workspace: ['Workspace', 'فضای کار'], welcomeOne: ['A little less ordinary.', 'کمی متفاوت‌تر.'], welcomeTwo: ['A lot more you.', 'خیلی بیشتر شبیه تو.'],
  welcomeSmall: ['Your space to think, create, and explore.', 'فضای تو برای فکر کردن، ساختن و کشف کردن.'], terminal: ['Terminal', 'ترمینال'], files: ['Files', 'فایل‌ها'], settings: ['Settings', 'تنظیمات'], home: ['Home', 'خانه'],
  previewOnly: ['Interface preview. Commands run locally in this browser only.', 'پیش‌نمایش رابط است. دستورها فقط در همین مرورگر اجرا می‌شوند.'], terminalPlaceholder: ['Type help to explore…', 'برای شروع help را بنویس…'],
  appearance: ['Make it yours.', 'شخصی‌سازیش کن.'], appearanceDesc: ['A small change. A whole new feeling.', 'یک تغییر کوچک. یک حس تازه.'], accent: ['Accent color', 'رنگ شاخص'], lime: ['Signal lime', 'سبز نئونی'], violet: ['Ultraviolet', 'بنفش روشن'], wallpaper: ['Workspace grid', 'شبکهٔ پس‌زمینه'],
  terminalHelp: ['Available: help, about, ls, date, clear, vpk profile info developer', 'دستورها: help، about، ls، date، clear، vpk profile info developer'], unknownCommand: ['Command not available in this preview. Type help.', 'این دستور در پیش‌نمایش در دسترس نیست. help را بنویس.'],
};

function Mark({ small = false }) {
  return <svg className={'void-mark' + (small ? ' small' : '')} viewBox="0 0 44 42" fill="none" aria-hidden="true"><path d="m2 5 11 3 9 19 9-19 11-3-20 36L2 5Z" fill="currentColor" /><path d="M17 5h10l-5 11-5-11Z" fill="currentColor" /></svg>;
}

function useReducedMotion() {
  const [reduced, setReduced] = useState(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  useEffect(() => { const query = window.matchMedia('(prefers-reduced-motion: reduce)'); const listener = () => setReduced(query.matches); query.addEventListener('change', listener); return () => query.removeEventListener('change', listener); }, []);
  return reduced;
}

function Dialog({ title, children, onClose, viewKey, wide = false }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current; const previous = document.activeElement; const oldOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden'; dialog.showModal();
    return () => { dialog.close(); document.body.style.overflow = oldOverflow; previous?.focus(); };
  }, []);
  useEffect(() => {
    const frame = requestAnimationFrame(() => { ref.current.scrollTop = 0; ref.current.querySelector('#dialog-title')?.focus({ preventScroll: true }); });
    return () => cancelAnimationFrame(frame);
  }, [viewKey]);
  return <dialog ref={ref} className={'modal' + (wide ? ' modal-wide' : '')} aria-labelledby="dialog-title" onCancel={onClose} onClick={event => { if (event.target === event.currentTarget) onClose(); }}><div className="modal-inner"><div className="modal-top"><span className="modal-brand"><Mark small /> VOIDKERNEL</span><button className="icon-button" aria-label={title} onClick={onClose}><X size={20} /></button></div>{children}</div></dialog>;
}

function Desktop({ t, lang, full = false, onGuide }) {
  const [app, setApp] = useState('home'); const [accent, setAccent] = useState('lime'); const [grid, setGrid] = useState(true); const [command, setCommand] = useState(''); const [history, setHistory] = useState([]); const logRef = useRef(null);
  const iconApps = [{ id: 'home', icon: Command }, { id: 'terminal', icon: Terminal }, { id: 'files', icon: Folder }, { id: 'settings', icon: Settings2 }];
  useEffect(() => { if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight; }, [history]);
  function runCommand(event) {
    event.preventDefault(); const entered = command.trim(); if (!entered) return;
    if (entered === 'clear') setHistory([]);
    else {
      let result;
      if (entered === 'help') result = t('terminalHelp');
      else if (entered === 'about') result = t('terminalAbout');
      else if (entered === 'ls') result = 'Documents/   Projects/   Downloads/   README.md';
      else if (entered === 'date') result = new Intl.DateTimeFormat(lang === 'fa' ? 'fa-IR' : 'en-US', { dateStyle: 'full' }).format(new Date());
      else if (entered === 'vpk profile info developer') result = t('developerProfile');
      else result = t('unknownCommand');
      setHistory(current => [...current.slice(-30), { command: entered, result }]);
    }
    setCommand('');
  }
  return <div className={'desktop ' + (full ? 'desktop-full ' : '') + (grid ? 'desktop-grid ' : '') + 'accent-' + accent}>
    <div className="desktop-menubar"><span><Mark small /><b>void</b><span className="desktop-workspace">{t('workspace')}</span></span><span><span className="workspace-dot" />{full ? t('interactive') : 'VOID OS'}<AudioLines size={13} /></span></div>
    <div className="desktop-wallpaper" aria-hidden="true"><span>V</span><span className="wallpaper-word">VOID</span></div>
    <div className={'desktop-window window-' + app}>
      <div className="window-top"><span className="traffic-lights"><i /><i /><i /></span><span>{app === 'home' ? t('workspace') : t(app)}</span><span className="window-controls"><Minus size={12} /><Maximize2 size={10} /></span></div>
      {app === 'home' && <div className="desktop-home"><span className="home-kicker">{t('helloExplorer')}</span><h3>{t('welcomeOne')}<br /><span>{t('welcomeTwo')}</span></h3><p>{t('welcomeSmall')}</p><button className="desktop-cta" onClick={() => setApp('terminal')}><Terminal size={15} />{t('terminal')}<ArrowUpRight size={15} /></button><span className="home-build">{t('desktopConcept')}</span></div>}
      {app === 'terminal' && <div className="desktop-terminal" dir="ltr"><div className="terminal-log" ref={logRef} role="log" aria-label={t('terminal')}><p className="terminal-success">{t('terminalWelcome')}</p><p className="muted">{t('previewOnly')}</p><p className="muted">{t('terminalHelp')}</p>{history.map((entry, i) => <div key={i}><p className="terminal-prompt">~ $ {entry.command}</p><pre>{entry.result}</pre></div>)}</div><form onSubmit={runCommand}><label htmlFor={full ? 'terminal-full' : 'terminal-inline'}>~ $</label><input id={full ? 'terminal-full' : 'terminal-inline'} autoComplete="off" spellCheck="false" aria-label={t('terminalPlaceholder')} placeholder={t('terminalPlaceholder')} value={command} onChange={e => setCommand(e.target.value)} /><button type="submit" className="icon-button" aria-label={t('terminal')}><ArrowRight size={16} /></button></form></div>}
      {app === 'files' && <div className="desktop-files"><div className="file-location"><Folder size={15} />{t('home')}<span>/</span>{t('documents')}</div>{[{ key: 'start', name: 'Getting started.md' }, { key: 'architecture', name: 'Architecture.md' }, { key: 'install', name: 'Installation.md' }].map(file => <button key={file.key} onClick={() => onGuide?.(file.key)}><FileText size={20} /><span>{lang === 'fa' ? ({ start: 'شروع کار', architecture: 'معماری', install: 'نصب' })[file.key] : file.name}</span><ArrowUpRight size={15} /></button>)}</div>}
      {app === 'settings' && <div className="desktop-settings"><h3>{t('appearance')}</h3><p>{t('appearanceDesc')}</p><div className="setting-row"><span>{t('accent')}</span><div className="accent-options"><button onClick={() => setAccent('lime')} className="swatch swatch-lime" aria-label={t('lime')} aria-pressed={accent === 'lime'}>{accent === 'lime' && <Check size={14} />}</button><button onClick={() => setAccent('violet')} className="swatch swatch-violet" aria-label={t('violet')} aria-pressed={accent === 'violet'}>{accent === 'violet' && <Check size={14} />}</button></div></div><div className="setting-row"><span>{t('wallpaper')}</span><button className="switch" role="switch" aria-checked={grid} aria-label={t('wallpaper')} onClick={() => setGrid(!grid)}><span /></button></div></div>}
    </div>
    <div className="desktop-dock" aria-label={t('workspace')}>{iconApps.map(({ id, icon: Icon }) => <button key={id} title={t(id)} aria-label={t(id)} aria-pressed={app === id} className={app === id ? 'selected' : ''} onClick={() => setApp(id)}><Icon size={full ? 23 : 20} /><i /></button>)}</div><span className="desktop-version">VOID / WORKSPACE</span>
  </div>;
}

function App() {
  const [lang, setLang] = useState(() => {
    try { const saved = localStorage.getItem('void-language'); if (saved === 'fa' || saved === 'en') return saved; } catch { /* Storage is optional. */ }
    return navigator.languages?.some(language => /^fa(?:-|$)/i.test(language)) ? 'fa' : 'en';
  });
  const [menuOpen, setMenuOpen] = useState(false); const [modal, setModal] = useState(null); const [paused, setPaused] = useState(false); const [toast, setToast] = useState(''); const [active, setActive] = useState('explore');
  const reducedMotion = useReducedMotion();
  const t = key => words[key]?.[lang === 'fa' ? 1 : 0] || key;
  const local = value => value?.[lang] || value?.en;
  const openGuide = guide => setModal({ type: 'guide', guide });
  const openDownload = () => setModal({ type: 'download' });
  useEffect(() => {
    document.documentElement.lang = lang; document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr'; document.title = lang === 'fa' ? 'VOIDKERNEL — سیستم تو. قوانین تو.' : 'VOIDKERNEL — Your machine. Your rules.';
    try { localStorage.setItem('void-language', lang); } catch { /* Storage is optional. */ }
  }, [lang]);
  useEffect(() => { if (!toast) return undefined; const timer = setTimeout(() => setToast(''), 3200); return () => clearTimeout(timer); }, [toast]);
  useEffect(() => { const observer = new IntersectionObserver(entries => { entries.forEach(entry => { if (entry.isIntersecting) setActive(entry.target.id); }); }, { rootMargin: '-15% 0px -50% 0px' }); document.querySelectorAll('section[data-nav]').forEach(section => observer.observe(section)); return () => observer.disconnect(); }, []);
  useEffect(() => { const onKey = event => { if (event.key === 'Escape') setMenuOpen(false); }; window.addEventListener('keydown', onKey); return () => window.removeEventListener('keydown', onKey); }, []);
  async function copyCommand(value) { try { await navigator.clipboard.writeText(value); setToast(t('copied')); } catch { setToast(t('copyFailed')); } }
  const buildCommand = 'python3 -B tools/build_local.py --validate';
  const guide = modal?.type === 'guide' ? guides[modal.guide] : null;
  const toastElement = <div className={'toast' + (toast ? ' is-visible' : '')} role="status" aria-live="polite"><Check size={16} />{toast}</div>;
  return <>
    <a className="skip-link" href="#main">{lang === 'fa' ? 'پرش به محتوا' : 'Skip to content'}</a>
    <div className="network-bar"><div className="wrap"><a href="https://voidnetwork.ir"><NetworkBrand compact /><ArrowUpRight size={12} /></a><span>{t('networkLine')}</span><a href="#download">VOID OS <span className="status-dot" /></a></div></div>
    <header className="site-header"><div className="header-inner wrap"><a className="brand" href="#" aria-label={lang === 'fa' ? 'صفحهٔ اصلی VOIDKERNEL' : 'VOIDKERNEL home'}><Mark /><span>VOID<span className="brand-light">KERNEL</span><sup>OS</sup></span></a>
      <nav className={menuOpen ? 'main-nav is-open' : 'main-nav'} aria-label={lang === 'fa' ? 'منوی اصلی' : 'Main navigation'} id="main-navigation">{['explore', 'ecosystem', 'lab', 'developers', 'maker'].map(item => <a key={item} className={active === item ? 'active' : ''} href={'#' + item} onClick={() => setMenuOpen(false)}>{t(item)}<span /></a>)}</nav>
      <div className="header-actions"><button className="language-button" aria-label={lang === 'fa' ? 'Switch to English' : 'تغییر زبان به فارسی'} onClick={() => setLang(lang === 'fa' ? 'en' : 'fa')}><Globe2 size={15} /><span>{lang === 'fa' ? 'English' : 'فارسی'}</span></button><a className="github-header icon-button" href={REPO} target="_blank" rel="noreferrer" aria-label="GitHub"><Github size={19} /></a><button className="button button-small header-download" onClick={openDownload}>{t('getVoid')}<ArrowUpRight size={15} /></button><button className="menu-toggle icon-button" onClick={() => setMenuOpen(!menuOpen)} aria-label={t('menu')} aria-expanded={menuOpen} aria-controls="main-navigation">{menuOpen ? <X /> : <Menu />}</button></div>
    </div></header>
    <main id="main">
      <section className="hero wrap" id="explore" data-nav>
        <div className="hero-copy"><div className="hero-badge"><span className="status-dot" />{t('heroBadge')}<ArrowUpRight size={13} /></div><h1><span>{t('heroOne')}</span><span>{t('heroTwo')}</span></h1><p className="hero-description">{t('heroDescription')}</p><div className="hero-actions"><button className="button" onClick={openDownload}><Download size={17} />{t('getVoid')}<ArrowUpRight size={17} /></button><button className="text-button hero-preview" onClick={() => setModal({ type: 'preview' })}><Play size={15} />{t('preview')}</button></div><div className="hero-principles"><span><Code2 size={14} />{t('openSource')}</span><span><Sparkles size={14} />{t('builtDifferent')}</span><span><Globe2 size={14} />{t('byCommunity')}</span></div></div>
        <CoreStage lang={lang} t={t} paused={paused} suspended={Boolean(modal)} reducedMotion={reducedMotion} onPause={() => setPaused(value => !value)} />
        <div className="hero-footer"><a href="#experience"><span className="scroll-line" /><span>{t('scroll')}</span><ArrowDown size={13} /></a><span>{t('coreCaption')}<span className="tiny-star">✳</span></span></div>
      </section>
      <div className="foundation-strip"><div className="wrap foundation-inner"><span className="foundation-label">{t('manifesto')}</span><div><span><Cpu size={18} />Linux LTS</span><span><Layers3 size={18} />Wayland</span><span className="arch-word">arch<span>linux</span></span><span><Box size={18} />VPM + VPK</span><span className="mit-word">&lt;/&gt; <b>MIT</b></span></div></div></div>
      <section className="experience-section wrap section-space" id="experience"><div className="experience-copy"><span className="eyebrow"><span className="small-square" />{t('previewLabel')}</span><h2 className="multiline">{t('experienceTitle')}</h2><p>{t('experienceDescription')}</p><button className="text-button preview-link" onClick={() => setModal({ type: 'preview' })}><span className="play-circle"><Play size={11} fill="currentColor" /></span>{t('preview')}<ArrowUpRight size={16} /></button><div className="experience-chips"><span>Linux LTS</span><span>Wayland</span><span>x86_64</span></div></div><div className="desktop-preview-area"><Desktop t={t} lang={lang} onGuide={openGuide} /><div className="desktop-caption"><span><span className="status-dot" />{t('previewFootnote')}</span><button aria-label={t('preview')} onClick={() => setModal({ type: 'preview' })}><Maximize2 size={14} /></button></div></div></section>
      <section className="ecosystem-section wrap section-space" id="ecosystem" data-nav><div className="section-heading"><div><span className="eyebrow"><span className="small-square" />{t('ecosystemLabel')}</span><h2>{t('power')}</h2></div><p>{t('powerSub')}</p></div><div className="feature-grid">
        <article className="feature-card feature-desktop"><div className="feature-card-top"><Monitor size={22} /><span>{t('desktopLabel')}</span><ArrowUpRight size={18} /></div><div className="mini-workspaces" aria-hidden="true"><div className="mini-workspace workspace-a"><div /><span><Mark /></span><i /></div><div className="mini-workspace workspace-b"><div /><span><Mark /></span><i /></div><div className="mini-workspace workspace-c"><div /><span><Mark /></span><i /></div></div><h3>{t('featureDesktop')}</h3><p>{t('featureDesktopDesc')}</p><button className="card-link" onClick={() => openGuide('architecture')}>{t('architecture')}<ArrowUpRight size={15} /></button></article>
        <article className="feature-card feature-kernel"><div className="feature-card-top"><Cpu size={22} /><span>VOIDKERNEL</span><ArrowUpRight size={18} /></div><div className="chip-art" aria-hidden="true"><div className="chip-pins pins-top" /><div className="chip-pins pins-bottom" /><div className="chip-pins pins-left" /><div className="chip-pins pins-right" /><div className="chip-core"><Mark /><span>VOIDKERNEL</span></div><span className="chip-orbit" /></div><h3>{t('featureKernel')}</h3><p>{t('featureKernelDesc')}</p><button className="card-link" onClick={() => openGuide('kernel')}>{t('kernelGuide')}<ArrowUpRight size={15} /></button></article>
        <article className="feature-card feature-packages"><div className="feature-card-top"><Box size={22} /><span>VPM + VPK</span><ArrowUpRight size={18} /></div><div className="package-art" aria-hidden="true"><span><Code2 /></span><span><Terminal /></span><span><Box /></span><span><FileCode2 /></span></div><h3>{t('featurePackages')}</h3><p>{t('featurePackagesDesc')}</p><button className="card-link" onClick={() => openGuide('start')}>{t('learnMore')}<ArrowUpRight size={15} /></button></article>
        <article className="feature-card feature-open"><div className="feature-card-top"><Github size={22} /><span>{t('openLabel')}</span><ArrowUpRight size={18} /></div><div className="open-art" aria-hidden="true"><span>&lt;</span><Mark /><span>/&gt;</span><i>MIT LICENSED</i></div><h3>{t('featureOpen')}</h3><p>{t('featureOpenDesc')}</p><a className="card-link" href={REPO} target="_blank" rel="noreferrer">{t('readSource')}<ArrowUpRight size={15} /></a></article>
      </div></section>
      <ProjectShowcase lang={lang} />
      <section className="developer-section wrap section-space" id="developers" data-nav><div className="developer-copy"><span className="eyebrow"><span className="small-square" />{t('buildersLabel')}</span><h2 className="multiline">{t('buildTitle')}</h2><p>{t('buildDesc')}</p><button className="text-button" onClick={() => openGuide('kernel')}>{t('docs')}<ArrowUpRight size={16} /></button></div><div className="code-card"><div className="code-card-top"><span className="traffic-lights"><i /><i /><i /></span><span><Terminal size={13} />hello-void.sh</span><Code2 size={15} /></div><div className="code-lines" dir="ltr"><div><span>01</span><code><em># A new perspective starts here.</em></code></div><div><span>02</span><code><b>git</b> clone https://github.com/</code></div><div className="code-continuation"><span /><code>V0IDNETWORK/voidkernel.git</code></div><div><span>03</span><code><b>cd</b> voidkernel</code></div><div><span>04</span><code> </code></div><div><span>05</span><code><em># Build. Validate. Explore.</em></code></div><div><span>06</span><code><b>python3</b> -B tools/build_local.py <i>--validate</i></code></div><div><span>07</span><code className="code-cursor">▍</code></div></div><div className="code-card-bottom"><span><span className="status-dot" />{t('buildNote')}</span><button className="icon-button" aria-label={t('copy')} onClick={() => copyCommand('git clone ' + REPO + '.git\ncd voidkernel\n' + buildCommand)}><Copy size={15} /></button></div></div></section>
      <section className="download-section section-space" id="download"><div className="wrap download-inner"><div className="download-copy"><span className="eyebrow"><span className="small-square" />{t('enterLabel')}</span><h2 className="multiline">{t('downloadTitle')}</h2><p>{t('downloadDesc')}</p><a className="text-button" href={REPO} target="_blank" rel="noreferrer"><Github size={17} />V0IDNETWORK / voidkernel<ArrowUpRight size={15} /></a></div><div className="download-card"><div className="download-card-heading"><span className="download-logo"><Mark /></span><span><h3>{t('desktopName')}</h3><p>{t('desktopTrack')}</p></span><span className="source-badge"><span className="status-dot" />{t('sourceAvailable')}</span></div><div className="download-spec"><span>x86_64</span><span>Linux LTS</span><span>{t('development')}</span></div><div className="release-message"><span className="status-dot" /><span>{t('publicPending')}</span><button onClick={() => openGuide('releases')} aria-label={t('viewRelease')}><ArrowUpRight size={15} /></button></div><button className="button download-main-button" onClick={openDownload}><Download size={17} />{t('chooseBuild')}<ArrowUpRight size={18} /></button><button className="download-guide" onClick={() => openGuide('install')}><BookOpen size={14} />{t('installGuide')}<ArrowRight size={14} /></button><details className="requirements"><summary>{t('requirements')}<ChevronDown size={14} /></summary><div><span><b>2 GB</b>{t('memory')}</span><span><b>20 GiB</b>{t('storage')}</span><span><b>2</b>{t('processors')}</span></div></details></div></div><div className="wrap download-note"><ShieldCheck size={14} /><span>{t('releaseNotice')}</span></div></section>
      <section className="resources-section wrap section-space" id="resources" data-nav><div className="section-heading"><h2>{t('resourcesTitle')}</h2><span className="resource-star" aria-hidden="true">✳</span></div><div className="resource-grid">{[{ key: 'start', icon: BookOpen, title: 'gettingStarted', description: 'gettingStartedDesc' }, { key: 'architecture', icon: Layers3, title: 'kernelDoc', description: 'kernelDocDesc' }, { key: 'contribute', icon: Github, title: 'community', description: 'communityDesc' }].map(({ key, icon: Icon, title, description }) => <button className="resource-card" key={key} onClick={() => openGuide(key)}><Icon size={22} /><span><b>{t(title)}</b><span>{t(description)}</span></span><ArrowUpRight size={20} /></button>)}</div></section>
      <MakerSection lang={lang} />
    </main>
    <footer className="site-footer"><div className="wrap footer-main"><div><a className="brand" href="#"><Mark /><span>VOID<span className="brand-light">KERNEL</span></span></a><p>{t('footerLine')}</p></div><div className="footer-links"><a href={REPO} target="_blank" rel="noreferrer">GitHub<ArrowUpRight size={13} /></a><button onClick={() => openGuide('start')}>{t('docs')}<ArrowUpRight size={13} /></button><button onClick={() => openGuide('releases')}>{t('releaseStatus')}<span className="status-dot violet-dot" /></button></div><a className="back-top" href="#">{t('backTop')}<ArrowUpRight size={15} /></a></div><div className="wrap footer-bottom"><span>© {new Date().getFullYear()} VOIDKERNEL. <span>{t('madeBy')} <a href="https://github.com/V0IDNETWORK" target="_blank" rel="noreferrer">V0IDNETWORK</a>.</span></span><a href={REPO + '/blob/HEAD/LICENSE'} target="_blank" rel="noreferrer">{t('license')}<ExternalLink size={11} /></a><span className="footer-coordinate">{t('builtYours')} <span className="status-dot" /></span></div><div className="footer-wordmark" aria-hidden="true">VOIDKERNEL<span>✳</span></div></footer>
    {modal && <Dialog viewKey={modal.type + ':' + (modal.guide || '')} title={t('close')} onClose={() => setModal(null)} wide={modal.type === 'preview'}>
      {modal.type === 'preview' && <><div className="preview-modal-heading"><div><span className="eyebrow">{t('workspaceLabel')}</span><h2 id="dialog-title" tabIndex={-1}>{t('desktopPreview')}</h2></div><span>{t('previewFootnote')}</span></div><Desktop t={t} lang={lang} full onGuide={openGuide} /></>}
      {modal.type === 'download' && <ReleaseDownloads lang={lang} onGuide={openGuide} />}
      {guide && <div className="guide-content"><span className="eyebrow">{t('fieldNotes')}</span><h2 id="dialog-title" tabIndex={-1}>{local(guide.title)}</h2><p className="modal-description">{local(guide.subtitle)}</p>{guide.sections.map((section, index) => <section className="guide-section" key={index}><h3>{local(section.heading)}</h3><p>{local(section.text)}</p>{section.code && <div className="guide-code" dir="ltr"><pre>{section.code}</pre><button className="icon-button" aria-label={t('copy')} onClick={() => copyCommand(section.code)}><Copy size={15} /></button></div>}</section>)}{guide.sourcePath && <a className="button button-outline" href={new URL('docs/' + modal.guide + '.md', document.baseURI).href} target="_blank" rel="noreferrer">{t('guideOriginal')}<ArrowUpRight size={16} /></a>}<div className="guide-footer"><button onClick={() => openGuide('start')}>{t('gettingStarted')}</button><button onClick={openDownload}>{t('getVoid')}<ArrowRight size={13} /></button></div></div>}
    {toastElement}</Dialog>}
    {!modal && toastElement}
  </>;
}

export default App;
