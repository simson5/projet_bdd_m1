import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Search, Plus, Pencil, Trash2, Star, ChevronLeft, ChevronRight } from 'lucide-react';
import { api } from '../api';
import Livreurs from '../composants/Livreurs';
import { ROUTES, fiche, modifier } from '../routes';

const TAILLE = 20;

function ListeRestaurants() {
  const navigate = useNavigate();
  const location = useLocation();
  const [texte, setTexte] = useState('');
  const [filtre, setFiltre] = useState({ q: '', ouvert: '', page: 1 });
  const [donnees, setDonnees] = useState({ total: 0, restaurants: [] });
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState('');
  const [succes, setSucces] = useState(location.state?.succes ?? '');

  const charger = useCallback(() => {
    setChargement(true);
    api.lister({ ...filtre, taille: TAILLE })
      .then((d) => { setDonnees(d); setErreur(''); })
      .catch((e) => setErreur(e.message))
      .finally(() => setChargement(false));
  }, [filtre]);

  useEffect(() => { charger(); }, [charger]);

  const rechercher = (e) => {
    e.preventDefault();
    setFiltre((f) => ({ ...f, q: texte.trim(), page: 1 }));
  };

  const basculer = async (e, r) => {
    e.stopPropagation();
    try {
      await api.ouvrirFermer(r.id, !r.ouvert);
      setDonnees((d) => ({ ...d, restaurants: d.restaurants.map((x) => (x.id === r.id ? { ...x, ouvert: !r.ouvert } : x)) }));
    } catch (err) { setErreur(err.message); }
  };

  const supprimer = async (e, r) => {
    e.stopPropagation();
    if (!window.confirm(`Supprimer « ${r.nom} » ?\n\nLe restaurant, son menu, ses avis (MongoDB) et son nœud (Neo4j) seront supprimés. L'historique des commandes (Cassandra) est conservé.`)) return;
    try {
      await api.supprimer(r.id);
      setSucces(`« ${r.nom} » a été supprimé.`);
      charger();
    } catch (err) { setErreur(err.message); }
  };

  const nbPages = Math.max(1, Math.ceil(donnees.total / TAILLE));

  return (
    <div>
      <div className="entete-carte">
        <div>
          <h1>Restaurants</h1>
          <p className="sous-titre" style={{ margin: 0 }}>{donnees.total} restaurant{donnees.total > 1 ? 's' : ''} à Tours</p>
        </div>
        <Link to={ROUTES.NOUVEAU} className="bouton principal"><Plus size={16} /> Ajouter un restaurant</Link>
      </div>

      {succes && <div className="message succes">{succes}</div>}
      {erreur && <div className="message erreur">{erreur}</div>}

      <Livreurs />

      <form className="barre" onSubmit={rechercher}>
        <input placeholder="Rechercher un restaurant par son nom" value={texte} onChange={(e) => setTexte(e.target.value)} />
        <select value={filtre.ouvert} onChange={(e) => setFiltre((f) => ({ ...f, ouvert: e.target.value, page: 1 }))}>
          <option value="">Tous</option>
          <option value="true">Ouverts</option>
          <option value="false">Fermés</option>
        </select>
        <button type="submit">rechercher <Search size={12} /></button>
      </form>

      <div className="carte">
        <table>
          <thead>
            <tr><th>Nom</th><th>Cuisine</th><th>Adresse</th><th>Menu</th><th>Note</th><th>Ouvert</th><th></th></tr>
          </thead>
          <tbody>
            {donnees.restaurants.map((r) => (
              <tr key={r.id} className="cliquable" onClick={() => navigate(fiche(r.id))}>
                <td><strong>{r.nom}</strong></td>
                <td><div className="badges">{r.types_cuisine.slice(0, 3).map((t) => <span key={t} className="badge">{t}</span>)}</div></td>
                <td className="discret">{r.rue || '—'}</td>
                <td>{r.nb_plats} plat{r.nb_plats > 1 ? 's' : ''}</td>
                <td>
                  {r.note.nb_avis ? (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      <Star size={14} fill="#fab005" color="#fab005" /> {r.note.moyenne.toFixed(1)}
                    </span>
                  ) : <span className="discret">—</span>}
                </td>
                <td>
                  <button className={'interrupteur' + (r.ouvert ? ' actif' : '')} title={r.ouvert ? 'Fermer' : 'Ouvrir'} onClick={(e) => basculer(e, r)} />
                </td>
                <td className="actions">
                  <button className="icone" title="Modifier" onClick={(e) => { e.stopPropagation(); navigate(modifier(r.id)); }}><Pencil size={14} /></button>
                  <button className="icone danger" title="Supprimer" onClick={(e) => supprimer(e, r)}><Trash2 size={14} /></button>
                </td>
              </tr>
            ))}
            {!chargement && !donnees.restaurants.length && (
              <tr><td colSpan={7} className="discret">Aucun restaurant</td></tr>
            )}
          </tbody>
        </table>

        <div className="barre" style={{ justifyContent: 'flex-end', margin: '12px 0 0' }}>
          <span className="discret">Page {filtre.page} / {nbPages}</span>
          <button className="icone" disabled={filtre.page <= 1} onClick={() => setFiltre((f) => ({ ...f, page: f.page - 1 }))}><ChevronLeft size={16} /></button>
          <button className="icone" disabled={filtre.page >= nbPages} onClick={() => setFiltre((f) => ({ ...f, page: f.page + 1 }))}><ChevronRight size={16} /></button>
        </div>
      </div>
    </div>
  );
}

export default ListeRestaurants;
