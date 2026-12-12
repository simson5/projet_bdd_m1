import { useEffect, useState } from 'react';
import { Bike } from 'lucide-react';
import { api } from '../api';

// Flotte commune de livreurs : noeuds (:Livreur {id, statut}) dans Neo4j.
// Pas de gestion par restaurant : a chaque commande, l'API prend un livreur disponible au hasard.
// Lecture seule, rafraichie toutes les 5 s pour voir les livraisons simulees partir et revenir.
function Livreurs() {
  const [liste, setListe] = useState(null);

  useEffect(() => {
    const charger = () => api.livreurs().then(setListe).catch(() => setListe(null));
    charger();
    const t = setInterval(charger, 5000);
    return () => clearInterval(t);
  }, []);

  if (!liste) return null;
  const enLivraison = liste.filter((l) => l.statut === 'en_livraison').length;

  return (
    <div className="carte" style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px' }}>
      <Bike size={18} color="#495057" />
      <strong>Livreurs</strong>
      <span className="badge vert">{liste.length - enLivraison} disponible{liste.length - enLivraison > 1 ? 's' : ''}</span>
      <span className="badge orange">{enLivraison} en livraison</span>
      <span className="discret">sur {liste.length} (Neo4j, attribués au hasard à chaque commande)</span>
    </div>
  );
}

export default Livreurs;
