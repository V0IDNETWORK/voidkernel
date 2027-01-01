import { Component, lazy, Suspense, useState } from 'react';
import { Box, MousePointer2, Pause, Play, Rotate3D } from 'lucide-react';

const CoreScene = lazy(() => import('./CoreScene'));

function CoreIllustration({ lang, structure }) {
  const fa = lang === 'fa';
  const color = structure ? '#b6a1ff' : '#d8ff42';
  return <div className="core-unavailable" role="status" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', padding: '64px 28px 118px', gap: 14 }}>
    <svg viewBox="0 0 440 330" role="img" aria-label={fa ? 'نمای ثابت هستهٔ VOIDKERNEL' : 'Still illustration of the VOIDKERNEL core'} style={{ width: '100%', maxHeight: 'calc(100% - 50px)', minHeight: 0 }} fill="none">
      <g transform="translate(220 165) rotate(-25)">
        <ellipse rx="190" ry="62" stroke={color} opacity=".25" />
        <ellipse rx="130" ry="110" stroke={color} strokeWidth={structure ? '2' : '28'} opacity={structure ? '.85' : '.2'} />
        <ellipse rx="112" ry="92" stroke={color} strokeWidth="2" />
        <ellipse rx="148" ry="128" stroke={color} opacity=".5" />
        {[0, 45, 90, 135, 180, 225, 270, 315].map(angle => <path key={angle} d="M112 0h36" stroke={color} transform={'rotate(' + angle + ')'} />)}
      </g>
    </svg>
    <p dir={fa ? 'rtl' : 'ltr'} style={{ maxWidth: '30ch', fontSize: 12, lineHeight: 1.8, color: 'var(--muted)', textAlign: 'center' }}>{fa ? 'نمای سه‌بعدی بارگیری نشد؛ نمای ثابت نمایش داده می‌شود.' : 'The 3D preview could not load. A still illustration is shown.'}</p>
  </div>;
}

class CoreBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onUnavailable(); }
  render() { return this.state.failed ? <CoreIllustration lang={this.props.lang} structure={this.props.structure} /> : this.props.children; }
}

export default function CoreStage({ lang, t, paused, suspended, reducedMotion, onPause }) {
  const [structure, setStructure] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const fa = lang === 'fa';
  return <div className={'hero-visual core-stage' + (structure ? ' is-structure' : '')} role="region" aria-label={fa ? 'کاوش هستهٔ سه‌بعدی' : 'Explore the 3D core'}>
    <div className="core-stage-heading"><span><Box size={17} /><bdi>VOID / CORE</bdi></span><span className="core-stage-type">{unavailable ? (fa ? 'نمای ثابت' : 'Still illustration') : (fa ? 'مدل تعاملی سه‌بعدی' : 'Interactive 3D study')}</span></div>
    <span className="core-backdrop" aria-hidden="true">VOID</span>
    <div className="core-stage-orbit" aria-hidden="true" />
    <div className="core-model"><CoreBoundary lang={lang} structure={structure} onUnavailable={() => setUnavailable(true)}><Suspense fallback={<div className="core-loading"><Rotate3D size={46} /></div>}><CoreScene lang={lang} paused={paused || suspended} reducedMotion={reducedMotion} structure={structure} /></Suspense></CoreBoundary></div>
    <div className="core-view-control" role="group" aria-label={fa ? 'حالت نمایش هسته' : 'Core display mode'}>
      <button aria-pressed={!structure} onClick={() => setStructure(false)}>{fa ? 'نمای فلزی' : 'Metal'}</button>
      <button aria-pressed={structure} onClick={() => setStructure(true)}>{fa ? 'ساختار سیمی' : 'Wireframe'}</button>
    </div>
    <div className="core-stage-footer"><span>{unavailable ? <Box size={14} /> : <MousePointer2 size={14} />}{unavailable ? (fa ? 'نمای ثابت هسته' : 'Still core illustration') : t('coreHint')}</span>{!unavailable && <button className="core-pause" aria-label={paused ? t('resume') : t('pause')} aria-pressed={paused} onClick={onPause}>{paused ? <Play size={15} /> : <Pause size={15} />}</button>}</div>
  </div>;
}
