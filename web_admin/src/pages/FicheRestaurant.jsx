import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, MapPin, Star, Pencil, Trash2 } from 'lucide-react';
import { api } from '../api';
import { ROUTES, modifier } from '../routes';
import Menu from '../composants/Menu';
import Livreurs from '../composants/Livreurs';

function FicheRestaurant() {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const [resto, setResto] = useState(null);
  const [avis, setAvis] = useState([]);
  const [erreur, setErreurBrute] = useState('');
  const [succes, setSucces] = useState(location.state?.succes ?? '');
  const setErreur = useCallback((e) => { setErreurBrute(e); if (e) setSucces(''); }, []);

  useEffect(() => {
    api.fiche(id).then(setResto).catch((e) => setErreur(e.message));
    api.avis(id).then(setAvis).catch(() => setAvis([]));
  }, [id, setErreur]);

  const basculer = async () => {
    try {
      await api.ouvrirFermer(id, !resto.ouvert);
      setResto((r) => ({ ...r, ouvert: !r.ouvert }));
    } catch (e) { setErreur(e.message); }
  };

  const supprimer = async () => {
    if (!window.confirm(`Supprimer « ${resto.nom} » ?\n\nLe restaurant, son menu, ses avis (MongoDB) et ses livreurs (Neo4j) seront supprimés. L'historique des commandes (Cassandra) est conservé.`)) return;
    try {
      await api.supprimer(id);
      navigate(ROUTES.RESTAURANTS, { state: { succes: `« ${resto.nom} » a été supprimé.` } });
    } catch (e) { setErreur(e.message); }
  };

  if (!resto) return erreur ? <div className="message erreur">{erreur}</div> : <p className="discret">Chargement…</p>;

  const a = resto.adresse;
  return (
    <div>
      <Link to={ROUTES.RESTAURANTS} className="discret" style={{ display: 'inline-flex', gap: 4, alignItems: 'center' }}>
        <ArrowLeft size={14} /> Restaurants
      </Link>

      <div className="entete-carte" style={{ margin: '12px 0 20px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <h1 style={{ margin: 0 }}>{resto.nom}</h1>
            <button className={'interrupteur' + (resto.ouvert ? ' actif' : '')} title={resto.ouvert ? 'Fermer' : 'Ouvrir'} onClick={basculer} />
            <span className={'badge ' + (resto.ouvert ? 'vert' : 'rouge')}>{resto.ouvert ? 'ouvert' : 'fermé'}</span>
          </div>
          <p className="discret" style={{ margin: '6px 0 0', display: 'flex', gap: 16, flexWrap: 'wrap' }}>
            <span style={{ display: 'inline-flex', gap: 4, alignItems: 'center' }}>
              <MapPin size={14} /> {[a.rue, `${a.code_postal} ${a.ville}`].filter((x) => x.trim()).join(', ')}
            </span>
            <span style={{ display: 'inline-flex', gap: 4, alignItems: 'center' }}>
              <Star size={14} fill="#fab005" color="#fab005" />
              {resto.note.nb_avis ? `${resto.note.moyenne.toFixed(1)} (${resto.note.nb_avis} avis)` : 'pas encore noté'}
            </span>
            {resto.types_cuisine.length > 0 && <span>{resto.types_cuisine.join(' · ')}</span>}
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <Link to={modifier(id)} className="bouton"><Pencil size={14} /> Modifier</Link>
          <button className="danger" onClick={supprimer}><Trash2 size={14} /> Supprimer</button>
        </div>
      </div>

      {succes && <div className="message succes">{succes}</div>}
      {erreur && <div className="message erreur">{erreur}</div>}

      <div className="grille" style={{ gridTemplateColumns: '2fr 1fr', alignItems: 'start' }}>
        <Menu resto={{ ...resto, id }} setResto={setResto} setErreur={setErreur} />
        <div className="grille">
          <Livreurs idRestaurant={id} setErreur={setErreur} />
          <div className="carte">
            <h2 style={{ marginBottom: 8 }}>Derniers avis</h2>
            {avis.length ? avis.map((x, i) => (
              <div key={i} style={{ padding: '8px 0', borderBottom: '1px solid #e9ecef' }}>
                <div>{'★'.repeat(x.note)}<span style={{ color: '#dee2e6' }}>{'★'.repeat(5 - x.note)}</span></div>
                {x.commentaire && <div>{x.commentaire}</div>}
                <small className="discret">{new Date(x.date).toLocaleString('fr-FR')}</small>
              </div>
            )) : <p className="discret" style={{ margin: 0 }}>Aucun avis</p>}
          </div>
        </div>
      </div>
    </div>
  );
}

export default FicheRestaurant;
