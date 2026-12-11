import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, MapPin, Search, Save } from 'lucide-react';
import { api } from '../api';
import { ROUTES, fiche } from '../routes';

const VIDE = {
  nom: '', types_cuisine: '', ouvert: true,
  rue: '', code_postal: '37000', ville: 'Tours', latitude: '', longitude: '',
};

// Ajout (/restaurants/nouveau) ou modification (/restaurants/:id/modifier)
function FormulaireRestaurant() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [f, setF] = useState(VIDE);
  const [erreur, setErreur] = useState('');
  const [envoi, setEnvoi] = useState(false);
  const [adresses, setAdresses] = useState(null);

  useEffect(() => {
    if (!id) { setF(VIDE); return; }
    api.fiche(id).then((r) => setF({
      nom: r.nom, types_cuisine: r.types_cuisine.join(', '), ouvert: r.ouvert,
      rue: r.adresse.rue, code_postal: r.adresse.code_postal, ville: r.adresse.ville,
      latitude: r.adresse.position.latitude, longitude: r.adresse.position.longitude,
    })).catch((e) => setErreur(e.message));
  }, [id]);

  const champ = (nom) => ({ value: f[nom], onChange: (e) => setF({ ...f, [nom]: e.target.value }) });

  const chercherAdresse = async () => {
    setErreur('');
    try {
      const res = await api.geocodage(`${f.rue} ${f.code_postal} ${f.ville}`.trim());
      setAdresses(res);
    } catch (e) { setErreur(e.message); }
  };

  const choisir = (a) => {
    setF({ ...f, rue: a.rue, code_postal: a.code_postal, ville: a.ville, latitude: a.position.latitude, longitude: a.position.longitude });
    setAdresses(null);
  };

  const enregistrer = async (e) => {
    e.preventDefault();
    setErreur('');
    if (f.latitude === '' || f.longitude === '') {
      setErreur("Position manquante : cliquez sur « Trouver la position » pour localiser l'adresse.");
      return;
    }
    const resto = {
      nom: f.nom.trim(),
      types_cuisine: f.types_cuisine.split(',').map((t) => t.trim()).filter(Boolean),
      ouvert: f.ouvert,
      adresse: {
        rue: f.rue.trim(), code_postal: f.code_postal.trim(), ville: f.ville.trim(),
        position: { latitude: Number(f.latitude), longitude: Number(f.longitude) },
      },
    };
    setEnvoi(true);
    try {
      if (id) {
        await api.modifier(id, resto);
        navigate(fiche(id), { state: { succes: 'Restaurant modifié.' } });
      } else {
        const { id: nouveau } = await api.ajouter(resto);
        navigate(fiche(nouveau), { state: { succes: 'Restaurant ajouté. Ajoutez maintenant son menu et ses livreurs.' } });
      }
    } catch (err) {
      setErreur(err.message);
      setEnvoi(false);
    }
  };

  return (
    <div style={{ maxWidth: 720 }}>
      <Link to={id ? fiche(id) : ROUTES.RESTAURANTS} className="discret" style={{ display: 'inline-flex', gap: 4, alignItems: 'center' }}>
        <ArrowLeft size={14} /> Retour
      </Link>
      <h1 style={{ margin: '12px 0 4px' }}>{id ? 'Modifier le restaurant' : 'Ajouter un restaurant'}</h1>
      <p className="sous-titre">
        Enregistré dans MongoDB, puis placé dans le graphe routier Neo4j (relié à l'intersection la plus proche).
      </p>

      {erreur && <div className="message erreur">{erreur}</div>}

      <form className="carte grille" onSubmit={enregistrer}>
        <div className="champ">
          <label>Nom</label>
          <input required maxLength={120} {...champ('nom')} placeholder="Le Petit Tourangeau" />
        </div>
        <div className="champ">
          <label>Types de cuisine</label>
          <input {...champ('types_cuisine')} placeholder="francais, regional" />
          <small>Séparés par des virgules</small>
        </div>

        <div className="grille" style={{ gridTemplateColumns: '1fr 120px 1fr', gap: 12 }}>
          <div className="champ"><label>Rue</label><input required {...champ('rue')} placeholder="12 rue Colbert" /></div>
          <div className="champ"><label>Code postal</label><input required pattern="[0-9]{5}" {...champ('code_postal')} /></div>
          <div className="champ"><label>Ville</label><input required {...champ('ville')} /></div>
        </div>

        <div className="barre" style={{ margin: 0 }}>
          <button type="button" onClick={chercherAdresse} disabled={!f.rue.trim()}>
            <Search size={14} /> Trouver la position
          </button>
          <span className="discret" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
            <MapPin size={14} />
            {f.latitude !== '' ? `${Number(f.latitude).toFixed(5)}, ${Number(f.longitude).toFixed(5)}` : 'position non définie'}
          </span>
        </div>

        {adresses && (
          <div className="carte" style={{ padding: 8 }}>
            {adresses.length ? adresses.map((a) => (
              <button type="button" key={a.libelle} onClick={() => choisir(a)}
                style={{ width: '100%', border: 'none', justifyContent: 'flex-start' }}>
                <MapPin size={14} /> {a.libelle}
              </button>
            )) : <p className="discret" style={{ margin: 8 }}>Aucune adresse trouvée en Indre-et-Loire.</p>}
          </div>
        )}

        <label style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <button type="button" className={'interrupteur' + (f.ouvert ? ' actif' : '')} onClick={() => setF({ ...f, ouvert: !f.ouvert })} />
          {f.ouvert ? 'Ouvert (visible par les clients)' : 'Fermé'}
        </label>

        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <button type="submit" className="principal" disabled={envoi}>
            <Save size={16} /> {id ? 'Enregistrer' : 'Ajouter le restaurant'}
          </button>
        </div>
      </form>
    </div>
  );
}

export default FormulaireRestaurant;
