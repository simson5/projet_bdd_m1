import { useEffect, useState } from 'react';
import { Bike, Plus, Trash2 } from 'lucide-react';
import { api } from '../api';

// Livreurs rattaches au restaurant : noeuds (:Livreur {id_restaurant}) dans Neo4j
function Livreurs({ idRestaurant, setErreur }) {
  const [liste, setListe] = useState([]);

  useEffect(() => {
    api.livreurs(idRestaurant).then(setListe).catch((e) => setErreur(e.message));
  }, [idRestaurant, setErreur]);

  const ajouter = async () => {
    setErreur('');
    try {
      const l = await api.ajouterLivreur(idRestaurant);
      setListe((x) => [...x, l]);
    } catch (e) { setErreur(e.message); }
  };

  const supprimer = async (l) => {
    if (!window.confirm(`Supprimer le livreur ${l.id.slice(0, 8)}… ?`)) return;
    setErreur('');
    try {
      await api.supprimerLivreur(l.id);
      setListe((x) => x.filter((y) => y.id !== l.id));
    } catch (e) { setErreur(e.message); }
  };

  const dispo = liste.filter((l) => l.statut === 'disponible').length;

  return (
    <div className="carte">
      <div className="entete-carte">
        <h2>Livreurs <span className="discret" style={{ fontWeight: 400 }}>(Neo4j)</span></h2>
        <button onClick={ajouter}><Plus size={14} /> Ajouter</button>
      </div>
      {liste.length ? (
        <>
          <p className="discret" style={{ marginTop: 0 }}>{dispo} disponible{dispo > 1 ? 's' : ''} sur {liste.length}</p>
          <table>
            <tbody>
              {liste.map((l) => (
                <tr key={l.id}>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Bike size={16} color="#495057" />
                      <span className="mono" title={l.id}>{l.id.slice(0, 8)}…</span>
                    </div>
                  </td>
                  <td>
                    <span className={'badge ' + (l.statut === 'disponible' ? 'vert' : 'orange')}>
                      {l.statut === 'disponible' ? 'disponible' : 'en livraison'}
                    </span>
                  </td>
                  <td className="actions">
                    <button className="icone danger" title="Supprimer" disabled={l.statut !== 'disponible'} onClick={() => supprimer(l)}>
                      <Trash2 size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <p className="message erreur" style={{ margin: 0 }}>Aucun livreur : les commandes de ce restaurant seront refusées.</p>
      )}
    </div>
  );
}

export default Livreurs;
