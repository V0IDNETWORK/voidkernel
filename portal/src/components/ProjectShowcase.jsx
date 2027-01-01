import { useState } from 'react';
import { ArrowUpRight, Boxes, Code2, Cpu, GitBranch, Github, Package, Terminal } from 'lucide-react';
import './project-showcase.css';

const base = 'https://github.com/V0IDNETWORK/voidkernel';
const projects = [
  { id: 'kernel', type: 'repository', title: 'VOIDKERNEL', path: 'V0IDNETWORK / voidkernel', href: base, icon: Github, tags: ['C / Assembly', 'MIT'], description: { en: 'Explore the source of the independent research kernel and the VOID OS desktop track.', fa: 'سورس کرنل پژوهشی مستقل و مسیر دسکتاپ VOID OS را از نزدیک ببین.' } },
  { id: 'vpm', type: 'tool', title: 'VPM', path: 'userland / vpm.py', href: base + '/blob/HEAD/userland/vpm.py', icon: Terminal, tags: ['Python', 'CLI'], description: { en: 'Inspect package sources and manage native and isolated compatibility environments.', fa: 'منابع بسته‌ها را بررسی کن و محیط بومی و محیط‌های سازگاری جداگانه را مدیریت کن.' } },
  { id: 'vpk', type: 'tool', title: 'VPK', path: 'userland / vpk.py', href: base + '/blob/HEAD/userland/vpk.py', icon: Package, tags: ['Python', 'CLI'], description: { en: 'Work with software profiles, modular collections, and package verification.', fa: 'با پروفایل‌های نرم‌افزاری، مجموعه‌های ماژولار و بررسی بسته‌ها کار کن.' } },
  { id: 'build', type: 'tool', title: 'Build tools', fa: 'ابزار ساخت', path: 'tools / build_local.py', href: base + '/blob/HEAD/tools/build_local.py', icon: Cpu, tags: ['Python', 'QEMU'], description: { en: 'Build local kernel images and record validation against the exact artifacts.', fa: 'ایمیج‌های محلی کرنل را بساز و نتیجهٔ اعتبارسنجی همان خروجی‌ها را ثبت کن.' } },
];

function tilt(event) {
  if (event.pointerType !== 'mouse' || !window.matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)').matches) return;
  const element = event.currentTarget;
  const bounds = element.getBoundingClientRect();
  element.style.setProperty('--artifact-y', ((event.clientX - bounds.left) / bounds.width - 0.5) * 18 + 'deg');
  element.style.setProperty('--artifact-x', -((event.clientY - bounds.top) / bounds.height - 0.5) * 12 + 'deg');
}

function resetTilt(event) {
  event.currentTarget.style.removeProperty('--artifact-x');
  event.currentTarget.style.removeProperty('--artifact-y');
}

function Artifact({ type }) {
  if (type === 'kernel') return <div className="artifact-repository"><div className="repo-spine"><GitBranch size={21} /><span>VOIDKERNEL</span></div><div className="repo-cover"><span className="repo-cover-top"><Github size={19} /><Code2 size={19} /></span><span className="repo-cover-emblem">V<span>/</span></span><b>voidkernel</b><span className="repo-cover-bottom">&lt; / &gt; <span>source</span></span></div><div className="repo-page-edge" /></div>;
  if (type === 'vpm') return <div className="artifact-terminal"><div className="artifact-terminal-back" /><div className="artifact-terminal-front"><div className="artifact-terminal-toolbar"><span><i /><i /><i /></span><Terminal size={16} /></div><div className="artifact-command"><span>~ $</span> vpm<span className="artifact-terminal-line" /><i /><i /><i /></div><b>VPM<span>_</span></b></div><div className="artifact-terminal-base" /></div>;
  if (type === 'vpk') return <div className="artifact-packages">{[0, 1, 2].map(index => <div className={'artifact-package package-layer-' + index} key={index}><span className="package-top"><Boxes size={35} /></span><span className="package-front">{index === 2 ? 'VPK' : index === 1 ? 'profiles' : 'packages'}</span><span className="package-side"><i /><i /></span></div>)}</div>;
  return <div className="artifact-build"><div className="build-board board-lower" /><div className="build-board board-upper"><span className="build-trace trace-one" /><span className="build-trace trace-two" /><span className="build-chip"><Cpu size={42} /><b>BUILD</b></span><span className="build-pin pin-one" /><span className="build-pin pin-two" /></div><span className="build-code">&lt;/&gt;</span></div>;
}

export default function ProjectShowcase({ lang = 'en' }) {
  const fa = lang === 'fa';
  const [filter, setFilter] = useState('all');
  const visible = projects.filter(project => filter === 'all' || project.type === filter);
  const count = new Intl.NumberFormat(fa ? 'fa-IR' : 'en-US').format(visible.length);
  return <section className="project-showcase wrap section-space" id="lab" data-nav aria-labelledby="lab-title">
    <div className="showcase-heading"><div><p className="showcase-intro"><GitBranch size={17} />{fa ? 'از ایده تا کد' : 'From idea to source'}</p><h2 id="lab-title">{fa ? 'آزمایشگاه متن‌باز.' : 'The open source lab.'}</h2></div><p>{fa ? 'ریپو را باز کن. ابزارها را بشناس. از دل کد، چیز تازه‌ای بساز.' : 'Open the repository. Meet the tools. Build something from the inside out.'}</p></div>
    <div className="showcase-toolbar"><div className="showcase-filters" role="group" aria-label={fa ? 'فیلتر پروژه‌ها و ابزارها' : 'Filter projects and tools'}>{[{ id: 'all', en: 'All', fa: 'همه' }, { id: 'repository', en: 'Repository', fa: 'ریپو' }, { id: 'tool', en: 'Tools', fa: 'ابزارها' }].map(item => <button key={item.id} type="button" aria-pressed={filter === item.id} onClick={() => setFilter(item.id)}>{fa ? item.fa : item.en}</button>)}</div><span className="showcase-count" role="status" aria-live="polite">{fa ? count + ' مورد' : count + (visible.length === 1 ? ' item' : ' items')}</span></div>
    <div className={'showcase-grid showcase-filter-' + filter}>{visible.map(({ id, type, title, fa: faTitle, path, href, icon: Icon, tags, description }) => <article className={'showcase-item showcase-' + id} key={id} onPointerMove={tilt} onPointerLeave={resetTilt} onPointerCancel={resetTilt}>
      <a className="showcase-artifact-link" href={href} target="_blank" rel="noopener noreferrer" aria-label={(fa ? 'مشاهدهٔ سورس ' : 'View source for ') + title}><div className="showcase-stage" aria-hidden="true"><span className="artifact-floor" /><div className="artifact-turntable"><Artifact type={id} /></div><span className="artifact-source-badge"><Icon size={14} />{type === 'repository' ? (fa ? 'مخزن کد' : 'Repository') : (fa ? 'ابزار' : 'Tool')}</span><span className="artifact-open"><ArrowUpRight size={20} /></span></div></a>
      <div className="showcase-item-copy"><div className="showcase-item-heading"><h3>{fa && faTitle ? faTitle : title}</h3><div className="showcase-tags">{tags.map(tag => <span key={tag} dir="ltr">{tag}</span>)}</div></div><p>{description[fa ? 'fa' : 'en']}</p><a className="showcase-source" href={href} target="_blank" rel="noopener noreferrer"><span dir="ltr">{path}</span><ArrowUpRight size={16} aria-hidden="true" /></a></div>
    </article>)}</div>
  </section>;
}
