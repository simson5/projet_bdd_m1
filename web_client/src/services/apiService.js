import { api } from "./api";

export const apiService = {
  getAll: () => api.get("/users/"),
  getById: (id) => api.get(`/users/${id}`),
  create: (payload) => api.post("/users/", payload),
  update: (id, payload) => api.put(`/users/${id}`, payload),
  remove: (id) => api.delete(`/users/${id}`),

  getTopRated: async () => api.get("/restaurants"),

  getCheapestDishes: (limite = 10) => api.get(`/restaurants/plats/moins-chers?limite=${limite}`),

  // getFastDelivery a envler /!\

  getRestaurantById: async (id) => api.get(`/restaurants/${id}`),

  getSuggestions: async (query) => {
    if (!query || query.trim().length < 2) return [];
    return api.get(`/restaurants/recherche?q=${encodeURIComponent(query.trim())}&limite=5`);
  },

  searchFull: async (query) => {
    // Évite une erreur 422 si la recherche est vide ou fait moins de 2 caractères
    if (!query || query.trim().length < 2) {
      return [];
    }
    return api.get(`/restaurants/recherche?q=${encodeURIComponent(query.trim())}`);
  },

  // getNearby: async (lat, lon, rayon = 1500) => {
  //   return api.get(`/restaurants/proches?lat=${lat}&lon=${lon}&rayon=${rayon}`);
  // },

  getNearby: async (adresse, rayon = 1500) => {
    if (!adresse) return [];
    // Coordonnées par défaut : centre de Tours
    let lat = 47.3941;
    let lon = 0.6848;
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5000);

    try {
      const url = new URL("https://data.geopf.fr/geocodage/search");
      url.searchParams.set("q", adresse);
      url.searchParams.set("limit", "1");
      url.searchParams.set("index", "address");

      const geoRes = await fetch(url.toString(), {
        signal: controller.signal
      });

      if (!geoRes.ok) {
        throw new Error(`Erreur géocodage HTTP : ${geoRes.status}`);
      }
      const geoData = await geoRes.json();
      if (geoData.features?.length > 0) {
        // GeoJSON : [longitude, latitude]
        [lon, lat] =
          geoData.features[0].geometry.coordinates;
      } else {
        console.warn("Adresse introuvable :", adresse);
      }

    } catch (error) {
      console.warn(
        "Géocodage indisponible, utilisation des coordonnées de Tours.",
        error
      );
    } finally {
      clearTimeout(timeoutId);
    }
    return api.get(`/restaurants/proches?lat=${lat}&lon=${lon}&rayon=${rayon}`);
  },
};
