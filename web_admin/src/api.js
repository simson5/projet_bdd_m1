// Appels a l'API FastAPI (via le proxy Vite : /api -> http://localhost:8000).
// Routes admin : api/app/routers/admin.py ; fiche et ouverture : api/app/routers/restaurants.py

async function appel(methode, chemin, corps) {
  let rep;
  try {
    rep = await fetch('/api' + chemin, {
      method: methode,
      headers: corps ? { 'Content-Type': 'application/json' } : undefined,
      body: corps ? JSON.stringify(corps) : undefined,
    });
  } catch {
    throw new Error("API injoignable : est-elle lancee (docker compose up) ?");
  }
  if (!rep.ok) {
    const detail = await rep.json().catch(() => null);
    let msg = detail?.detail ?? `Erreur ${rep.status}`;
    if (Array.isArray(msg)) msg = msg.map((e) => `${e.loc?.slice(1).join('.')} : ${e.msg}`).join(' ; '); // erreur 422
    if (rep.status >= 500 && !detail) msg = "API injoignable : est-elle lancee (docker compose up) ?";
    throw new Error(msg);
  }
  return rep.status === 204 ? null : rep.json();
}

export const api = {
  sante: () => appel('GET', '/sante'),

  // Restaurants
  lister: ({ q = '', ouvert = '', page = 1, taille = 20 } = {}) =>
    appel('GET', `/admin/restaurants?${new URLSearchParams({ q, page, taille, ...(ouvert !== '' && { ouvert }) })}`),
  fiche: (id) => appel('GET', `/restaurants/${id}?disponibles=false`),
  ajouter: (resto) => appel('POST', '/admin/restaurants', resto),
  modifier: (id, resto) => appel('PUT', `/admin/restaurants/${id}`, resto),
  supprimer: (id) => appel('DELETE', `/admin/restaurants/${id}`),
  ouvrirFermer: (id, ouvert) => appel('PATCH', `/restaurants/${id}`, { ouvert }),

  // Menu
  ajouterPlat: (id, plat) => appel('POST', `/admin/restaurants/${id}/plats`, plat),
  modifierPlat: (id, idPlat, plat) => appel('PUT', `/admin/restaurants/${id}/plats/${idPlat}`, plat),
  supprimerPlat: (id, idPlat) => appel('DELETE', `/admin/restaurants/${id}/plats/${idPlat}`),
  disponibilite: (id, idPlat, disponible) => appel('PATCH', `/restaurants/${id}/plats/${idPlat}`, { disponible }),

  // Livreurs (Neo4j)
  livreurs: (id) => appel('GET', `/admin/restaurants/${id}/livreurs`),
  ajouterLivreur: (id) => appel('POST', `/admin/restaurants/${id}/livreurs`),
  supprimerLivreur: (idLivreur) => appel('DELETE', `/admin/livreurs/${idLivreur}`),

  // Avis
  avis: (id) => appel('GET', `/restaurants/${id}/avis?limite=10`),

  // Adresse -> position
  geocodage: (q) => appel('GET', `/admin/geocodage?q=${encodeURIComponent(q)}`),
};
