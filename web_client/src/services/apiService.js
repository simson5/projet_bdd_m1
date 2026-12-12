import { api } from "./api";

// Centre de Tours (place Jean Jaures) : position par defaut si l'adresse est introuvable
const TOURS = { latitude: 47.3941, longitude: 0.6848 };

/**
 * Adresse libre -> { rue, code_postal, ville, position } avec la Base Adresse Nationale (IGN).
 * Renvoie null si le service ne repond pas ou ne trouve rien.
 */
async function geocoder(adresse) {
  if (!adresse?.trim()) return null;
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 10000);
  try {
    const url = new URL("https://data.geopf.fr/geocodage/search");
    url.searchParams.set("q", adresse);
    url.searchParams.set("limit", "1");
    url.searchParams.set("index", "address");
    const rep = await fetch(url.toString(), { signal: controller.signal });
    if (!rep.ok) return null;
    const f = (await rep.json()).features?.[0];
    if (!f) return null;
    const [longitude, latitude] = f.geometry.coordinates; // GeoJSON : [lon, lat]
    const p = f.properties;
    return {
      rue: p.name || adresse,
      code_postal: p.postcode || "37000",
      ville: p.city || "Tours",
      position: { latitude, longitude },
    };
  } catch {
    return null;
  } finally {
    clearTimeout(timeoutId);
  }
}

export const apiService = {
  geocoder,

  // --- Restaurants (MongoDB)
  getTopRated: () => api.get("/restaurants?limite=20"), // R1 : mieux notes d'abord
  getCheapestDishes: (limite = 10) => api.get(`/restaurants/plats/moins-chers?limite=${limite}`),
  getRestaurantById: (id) => api.get(`/restaurants/${id}`), // R5

  getSuggestions: async (query) => {
    if (!query || query.trim().length < 2) return [];
    return api.get(`/restaurants/recherche?q=${encodeURIComponent(query.trim())}&limite=5`);
  },

  searchFull: async (query) => {
    // Evite une erreur 422 si la recherche est vide ou fait moins de 2 caracteres
    if (!query || query.trim().length < 2) return [];
    return api.get(`/restaurants/recherche?q=${encodeURIComponent(query.trim())}`); // R3
  },

  // `position` : deja geocodee (UserContext.adresse_geo) ; sinon centre de Tours
  getNearby: async (position, rayon = 1500) => {
    const { latitude, longitude } = position ?? TOURS;
    return api.get(`/restaurants/proches?lat=${latitude}&lon=${longitude}&rayon=${rayon}`); // R2
  },

  noter: (idRestaurant, avis) => api.post(`/restaurants/${idRestaurant}/avis`, avis), // R6

  // --- Commandes (MongoDB + Neo4j + Cassandra)
  passerCommande: (commande) => api.post("/commandes", commande),
  getCommande: (id) => api.get(`/commandes/${id}`), // Q1 : statut courant
  getStatuts: (id) => api.get(`/commandes/${id}/statuts`), // Q3 : chronologie
  getItineraire: (id) => api.get(`/commandes/${id}/itineraire`), // Neo4j : plus court chemin
  getPosition: (id) => api.get(`/commandes/${id}/position`), // Q4b : derniere position du livreur
};
