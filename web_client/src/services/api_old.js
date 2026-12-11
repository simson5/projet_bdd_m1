// src/services/api.js

const FAKE_RESTOS = [
    { id: 1, name: "Le Burger Tourangeau", rating: 4.9, deliveryTime: "20-30 min", image: "https://placeholder.com" },
    { id: 2, name: "Pizza Luigi", rating: 4.8, deliveryTime: "25-35 min", image: "https://placeholder.com" },
    { id: 3, name: "Sushi Sakura", rating: 4.7, deliveryTime: "30-40 min", image: "https://placeholder.com" },
];

const FAKE_DISHES = [
    { id: 101, name: "Double Cheese", restaurantName: "Le Burger Tourangeau", price: 12.5, rating: 4.9 },
    { id: 102, name: "Margherita Truffe", restaurantName: "Pizza Luigi", price: 14.0, rating: 4.8 },
];

// Simule un délai réseau de 300ms (à supprimer quand la vraie API sera là)
const fakeDelay = (data) => new Promise((resolve) => setTimeout(() => resolve(data), 300));

export const restaurantApi = {
    // Plus tard : return fetch('/api/restaurants/top-rated?limit=10').then(res => res.json());
    getTopRated: async () => {
        return fakeDelay(FAKE_RESTOS);
    },

    // Plus tard : return fetch(`/api/restaurants/nearby?address=${encodeURIComponent(adresse)}`).then(res => res.json());
    getNearby: async (adresse) => {
        if (!adresse) return [];
        return fakeDelay(FAKE_RESTOS);
    },

    // Plus tard : return fetch('/api/dishes/top-rated?limit=10').then(res => res.json());
    getTopDishes: async () => {
        return fakeDelay(FAKE_DISHES);
    },

    // Plus tard : return fetch('/api/restaurants/fast-delivery?limit=10').then(res => res.json());
    getFastDelivery: async () => {
        return fakeDelay(FAKE_RESTOS);
    },

    getSuggestions: async (query) => {
        if (!query || query.trim().length < 2) return [];
        const mockSuggestions = [
            { id: 1, label: "Le Burger Tourangeau", type: "restaurant" },
            { id: 101, label: "Double Cheese Burger", type: "plat" },
            { id: 2, label: "Burger King", type: "restaurant" }
        ];
        return fakeDelay(mockSuggestions.filter(item => 
            item.label.toLowerCase().includes(query.toLowerCase())
        ));
    },

    // 2. Résultats complets pour la page de recherche (ex: /api/search?q=burger)
    searchFull: async (query) => {
        if (!query) return { restaurants: [], dishes: [] };
        return fakeDelay({
            restaurants: FAKE_RESTOS, // Vos restaurants correspondants
            dishes: FAKE_DISHES        // Vos plats correspondants
        });
    }
};




