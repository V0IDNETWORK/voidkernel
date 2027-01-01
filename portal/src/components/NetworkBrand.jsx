import networkLogo from '../assets/void.jpg';
import './network-brand.css';

/** The supplied V0IDNETWORK artwork; the surrounding caller owns navigation. */
export default function NetworkBrand({ compact = false, emblemOnly = false, className = '' }) {
  return <span className={['network-brand', compact && 'network-brand--compact', emblemOnly && 'network-brand--emblem', className].filter(Boolean).join(' ')} dir="ltr">
    <img className="network-brand__image" src={networkLogo} alt={emblemOnly ? 'V0IDNETWORK' : ''} width="480" height="480" decoding="async" />
    {!emblemOnly && <span className="network-brand__name">V0IDNETWORK</span>}
  </span>;
}
