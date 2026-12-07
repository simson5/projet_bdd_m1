import './TopBar.css';
import { useEffect, useState } from 'react';
import { NavLink, Link } from 'react-router-dom';
import { ShieldCheck, Store, Plus, Database } from 'lucide-react';
import { api } from '../api';
import { ROUTES } from '../routes';

function TopBar() {
  return (
    <div className="top-bar">
      <Link to={ROUTES.RESTAURANTS} className="logo">DropMeal</Link>
      <span className="admin-tag"><ShieldCheck size={14} /> Admin</span>
      <nav className="top-nav">
        <NavLink to={ROUTES.RESTAURANTS} end><Store size={16} /> Restaurants</NavLink>
        <NavLink to={ROUTES.NOUVEAU}><Plus size={16} /> Ajouter un restaurant</NavLink>
      </nav>
      <EtatBases />
    </div>
  );
}

// Pastilles vertes / rouges : l'API joint-elle MongoDB, Cassandra et Neo4j ?
function EtatBases() {
  const [etat, setEtat] = useState(null);
  useEffect(() => {
    api.sante().then(setEtat).catch(() => setEtat({ api: 'injoignable' }));
  }, []);
  if (!etat) return null;
  return (
    <div className="etat-bases" title={Object.entries(etat).map(([b, e]) => `${b} : ${e}`).join('\n')}>
      <Database size={14} />
      {Object.entries(etat).map(([base, e]) => (
        <span key={base} className={'pastille ' + (e.startsWith('ok') ? 'ok' : 'ko')}>{base}</span>
      ))}
    </div>
  );
}

export default TopBar;
