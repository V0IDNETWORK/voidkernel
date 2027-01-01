import { ArrowUpRight, BookOpen, Code2, Github, Globe2, GraduationCap, Image, Instagram, Linkedin, Mail, Package, Send, ShieldCheck, Youtube } from 'lucide-react';
import NetworkBrand from './NetworkBrand';
import './maker-section.css';

const profiles = [
  { name: 'Website', fa: 'وب‌سایت', detail: 'voidnetwork.ir', href: 'https://voidnetwork.ir', icon: Globe2 },
  { name: 'GitHub', fa: 'گیت‌هاب', detail: 'V0IDNETWORK', href: 'https://github.com/V0IDNETWORK', icon: Github },
  { name: 'LinkedIn', fa: 'لینکدین', detail: 'ilianothing', href: 'https://linkedin.com/in/ilianothing', icon: Linkedin },
  { name: 'PyPI', fa: 'پای‌پی‌آی', detail: 'ilianothing', href: 'https://pypi.org/user/ilianothing/', icon: Package },
  { name: 'TryHackMe', fa: 'ترای‌هک‌می', detail: 'ilianothingg', href: 'https://tryhackme.com/p/ilianothingg', icon: GraduationCap },
  { name: 'Medium', fa: 'مدیوم', detail: '@ilianothingg', href: 'https://medium.com/@ilianothingg', icon: BookOpen },
  { name: 'YouTube', fa: 'یوتیوب', detail: '@voidnetw00rk', href: 'https://www.youtube.com/@voidnetw00rk', icon: Youtube },
  { name: 'Instagram', fa: 'اینستاگرام', detail: '@ilianothing', href: 'https://instagram.com/ilianothing', icon: Instagram },
  { name: 'Telegram', fa: 'تلگرام', detail: '@voidxMaster', href: 'https://t.me/voidxMaster', icon: Send },
  { name: 'Gravatar', fa: 'گراواتار', detail: 'profound851a01b866', href: 'https://gravatar.com/profound851a01b866', icon: Image },
  { name: 'Myket', fa: 'مایکت', detail: 'dev-97436', href: 'https://myket.ir/developer/dev-97436', icon: Code2 },
  { name: 'Email', fa: 'ایمیل', detail: 'ilianothingg@gmail.com', href: 'mailto:ilianothingg@gmail.com', icon: Mail },
];

const websites = [
  { name: 'ZEMX', domain: 'zemx.ir', href: 'https://zemx.ir', symbol: 'zemx' },
  { name: 'WEMBO', domain: 'wembo.ir', href: 'https://wembo.ir', symbol: 'wembo' },
];

function WebsiteSymbol({ type }) {
  return <svg viewBox="0 0 160 110" fill="none" aria-hidden="true" className="maker-website-art">
    {type === 'zemx' ? <>
      <path className="website-art-orbit" d="m80 8 62 36v28l-62 36-62-36V44L80 8Z" />
      <path className="website-art-line" d="m35 24 90 62M125 24 35 86" />
      <path className="website-art-solid" d="m60 30 20 17 20-17h17L89 55l28 25h-17L80 63 60 80H43l28-25-28-25h17Z" />
      <circle className="website-art-node" cx="18" cy="44" r="3" /><circle className="website-art-node" cx="142" cy="72" r="3" />
    </> : <>
      <ellipse className="website-art-orbit" cx="80" cy="57" rx="68" ry="32" transform="rotate(-18 80 57)" />
      <path className="website-art-line" d="M80 10v91M18 57h124" />
      <path className="website-art-solid" d="m34 32 14 48h16l16-29 16 29h16l14-48h-15l-9 32-15-27H73L58 64l-9-32H34Z" />
      <circle className="website-art-node" cx="16" cy="76" r="3" /><circle className="website-art-node" cx="144" cy="38" r="3" />
    </>}
  </svg>;
}

export default function MakerSection({ lang }) {
  const fa = lang === 'fa';
  return <section className="maker-section wrap section-space" id="maker" data-nav aria-labelledby="maker-title">
    <div className="maker-intro">
      <div className="maker-heading"><div><p className="maker-label">{fa ? 'دربارهٔ سازنده' : 'About the maker'}</p><h2 id="maker-title" dir="ltr"><NetworkBrand /></h2></div></div>
      <p className="maker-description">{fa ? 'V0IDNETWORK یک تلاش پژوهشی باز و مداوم برای مستندسازی دقیق و روشمندِ نحوهٔ کار فناوری‌های عبور از محدودیت و نظارت در اینترنت امروزی، در سطح پروتکل است؛ با هدف پشتیبانی از اینترنتی بازتر و تاب‌آورتر.' : "V0IDNETWORK is an ongoing, open research effort to document — rigorously and accurately — how the modern Internet's circumvention and surveillance technologies actually work at the protocol level, in support of a more open and resilient Internet."}</p>
      <div className="maker-principles"><span><Globe2 size={17} />{fa ? 'اینترنت باز' : 'An open Internet'}</span><span><ShieldCheck size={17} />{fa ? 'پژوهش در سطح پروتکل' : 'Protocol-level research'}</span></div>
    </div>
    <div className="maker-connections">
      <div className="maker-projects">
        <h3>{fa ? 'دیگر وب‌سایت‌ها' : 'More websites'}</h3>
        <div className="maker-websites">{websites.map(({ name, domain, href, symbol }) => <a className={'maker-website website-' + symbol} key={name} href={href} target="_blank" rel="noopener noreferrer" aria-label={fa ? 'بازدید از ' + domain : 'Visit ' + domain}>
          <div className="website-card-top"><span dir="ltr">{name}</span><ArrowUpRight size={20} /></div>
          <WebsiteSymbol type={symbol} />
          <div className="website-card-bottom"><bdi>{domain}</bdi><span>{fa ? 'بازدید از سایت' : 'Visit website'}</span></div>
        </a>)}</div>
      </div>
      <h3>{fa ? 'پژوهش‌ها، پروژه‌ها و راه‌های ارتباطی' : 'Research, projects & ways to connect'}</h3>
      <div className="maker-links">{profiles.map(({ name, fa: label, detail, href, icon: Icon }) => <a key={name} className="maker-link" href={href} {...(href.startsWith('https:') ? { target: '_blank', rel: 'noopener noreferrer' } : {})}><span className="maker-link-icon"><Icon size={20} /></span><span className="maker-link-text"><span>{fa ? label : name}</span><bdi>{detail}</bdi></span><ArrowUpRight className="maker-link-arrow" size={17} aria-hidden="true" /></a>)}</div>
    </div>
  </section>;
}
