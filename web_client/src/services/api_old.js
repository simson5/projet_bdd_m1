// // src/services/api.js

// const FAKE_RESTOS = [
//     { id: 1, name: "Le Burger Tourangeau", rating: 4.9, deliveryTime: "20-30 min", image: "https://placeholder.com" },
//     { id: 2, name: "Pizza Luigi", rating: 4.8, deliveryTime: "25-35 min", image: "https://placeholder.com" },
//     { id: 3, name: "Sushi Sakura", rating: 4.7, deliveryTime: "30-40 min", image: "https://placeholder.com" },
// ];

// const FAKE_DISHES = [
//     { id: 101, name: "Double Cheese", restaurantName: "Le Burger Tourangeau", price: 12.5, rating: 4.9 },
//     { id: 102, name: "Margherita Truffe", restaurantName: "Pizza Luigi", price: 14.0, rating: 4.8 },
// ];

// // Simule un délai réseau de 300ms (à supprimer quand la vraie API sera là)
// const fakeDelay = (data) => new Promise((resolve) => setTimeout(() => resolve(data), 300));

// export const restaurantApi = {
//     // Plus tard : return fetch('/api/restaurants/top-rated?limit=10').then(res => res.json());
//     getTopRated: async () => {
//         return fakeDelay(FAKE_RESTOS);
//     },

//     // Plus tard : return fetch(`/api/restaurants/nearby?address=${encodeURIComponent(adresse)}`).then(res => res.json());
//     getNearby: async (adresse) => {
//         if (!adresse) return [];
//         return fakeDelay(FAKE_RESTOS);
//     },

//     // Plus tard : return fetch('/api/dishes/top-rated?limit=10').then(res => res.json());
//     getTopDishes: async () => {
//         return fakeDelay(FAKE_DISHES);
//     },

//     // Plus tard : return fetch('/api/restaurants/fast-delivery?limit=10').then(res => res.json());
//     getFastDelivery: async () => {
//         return fakeDelay(FAKE_RESTOS);
//     },

//     getSuggestions: async (query) => {
//         if (!query || query.trim().length < 2) return [];
//         const mockSuggestions = [
//             { id: 1, label: "Le Burger Tourangeau", type: "restaurant" },
//             { id: 101, label: "Double Cheese Burger", type: "plat" },
//             { id: 2, label: "Burger King", type: "restaurant" }
//         ];
//         return fakeDelay(mockSuggestions.filter(item => 
//             item.label.toLowerCase().includes(query.toLowerCase())
//         ));
//     },

//     // 2. Résultats complets pour la page de recherche (ex: /api/search?q=burger)
//     searchFull: async (query) => {
//         if (!query) return { restaurants: [], dishes: [] };
//         return fakeDelay({
//             restaurants: FAKE_RESTOS, // Vos restaurants correspondants
//             dishes: FAKE_DISHES        // Vos plats correspondants
//         });
//     }
// };





// /// lilalleo
// // src/services/api.js

// const FAKE_RESTOS = [
//     { id: 1, name: "Le Burger Tourangeau", rating: 4.9, deliveryTime: "20-30 min", address: "15 Rue Nationale, Tours", category: "Burgers", image: "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=500" },
//     { id: 2, name: "Pizza Luigi", rating: 4.8, deliveryTime: "25-35 min", address: "42 Avenue de Grammont, Tours", category: "Pizzas", image: "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=500" },
//     { id: 3, name: "Sushi Sakura", rating: 4.7, deliveryTime: "30-40 min", address: "8 Place Plumereau, Tours", category: "Sushis", image: "https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=500" },
// ];

// const FAKE_DISHES = [
//     { 
//         id: 101, 
//         restaurantId: 1, 
//         name: "Double Cheese", 
//         restaurantName: "Le Burger Tourangeau", 
//         description: "Double steak smashé, cheddar affiné, oignons caramélisés, sauce maison.", 
//         price: 12.5, 
//         rating: 4.9, 
//         category: "Burgers",
//         image: "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=500",
//         ingredients: ["Pain brioché", "2x Steak haché pur bœuf (100g)", "Cheddar affiné", "Oignons caramélisés", "Cornichons", "Sauce secrète maison"],
//         allergens: ["Gluten", "Lait", "Œuf", "Moutarde"],
//         calories: 780
//     },
//     { 
//         id: 102, 
//         restaurantId: 1, 
//         name: "Bacon Crispy", 
//         restaurantName: "Le Burger Tourangeau", 
//         description: "Steak 150g, bacon fumé croustillant, emmental, sauce barbecue.", 
//         price: 13.9, 
//         rating: 4.7, 
//         category: "Burgers",
//         image: "https://images.unsplash.com/photo-1553979459-d2229ba7433b?w=500",
//         ingredients: ["Pain sésame", "Steak 150g", "Poitrine fumée grillée", "Emmental", "Oignons frits", "Sauce BBQ"],
//         allergens: ["Gluten", "Sésame", "Lait"],
//         calories: 820
//     },
//     { 
//         id: 103, 
//         restaurantId: 1, 
//         name: "Frites Maison", 
//         restaurantName: "Le Burger Tourangeau", 
//         description: "Pommes de terre fraîches coupées au couteau, double cuisson.", 
//         price: 4.5, 
//         rating: 4.8, 
//         category: "Accompagnements",
//         image: "https://images.unsplash.com/photo-1576107232684-1279f390859f?w=500",
//         ingredients: ["Pommes de terre Bintje", "Huile de tournesol", "Fleur de sel"],
//         allergens: [],
//         calories: 390
//     },
//     { 
//         id: 104, 
//         restaurantId: 2, 
//         name: "Margherita Truffe", 
//         restaurantName: "Pizza Luigi", 
//         description: "Base tomate San Marzano, mozzarella fior di latte, crème de truffe noire.", 
//         price: 14.0, 
//         rating: 4.8, 
//         category: "Pizzas",
//         image: "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=500",
//         ingredients: ["Pâte fermentée 48h", "Tomates San Marzano DOP", "Mozzarella Fior di Latte", "Crème de truffe noire", "Basilic frais"],
//         allergens: ["Gluten", "Lait"],
//         calories: 890
//     },
//     { 
//         id: 105, 
//         restaurantId: 2, 
//         name: "4 Fromages", 
//         restaurantName: "Pizza Luigi", 
//         description: "Mozzarella, gorgonzola AOP, parmesan 24 mois, chèvre frais.", 
//         price: 13.5, 
//         rating: 4.6, 
//         category: "Pizzas",
//         image: "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=500",
//         ingredients: ["Pâte à pizza", "Mozzarella", "Gorgonzola AOP", "Parmigiano Reggiano 24 mois", "Fromage de chèvre"],
//         allergens: ["Gluten", "Lait"],
//         calories: 950
//     },
//     { 
//         id: 106, 
//         restaurantId: 3, 
//         name: "Plateau Saumon (18 pièces)", 
//         restaurantName: "Sushi Sakura", 
//         description: "6 sushis saumon, 6 makis saumon, 6 california saumon avocat.", 
//         price: 18.5, 
//         rating: 4.9, 
//         category: "Plateaux",
//         image: "https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=500",
//         ingredients: ["6 Nigiris Saumon", "6 Makis Saumon", "6 California Saumon Avocat", "Riz vinaigré", "Algue Nori", "Gingembre & Wasabi"],
//         allergens: ["Poisson", "Sésame", "Soja"],
//         calories: 640
//     },
// ];

// const fakeDelay = (data) => new Promise((resolve) => setTimeout(() => resolve(data), 300));

// export const restaurantApi = {
//     getTopRated: async () => fakeDelay(FAKE_RESTOS),

//     getNearby: async (adresse) => {
//         if (!adresse) return [];
//         return fakeDelay(FAKE_RESTOS);
//     },

//     getTopDishes: async () => fakeDelay(FAKE_DISHES),

//     getFastDelivery: async () => fakeDelay(FAKE_RESTOS),

//     getRestaurantById: async (id) => {
//         const numericId = Number(id);
//         const restaurant = FAKE_RESTOS.find((r) => r.id === numericId) || null;
//         if (!restaurant) return null;

//         const menu = FAKE_DISHES.filter((d) => d.restaurantId === numericId);
//         return fakeDelay({ ...restaurant, menu });
//     },

//     getSuggestions: async (query) => {
//         if (!query || query.trim().length < 2) return [];
//         const mockSuggestions = [
//             { id: 1, label: "Le Burger Tourangeau", type: "restaurant" },
//             { id: 101, label: "Double Cheese", type: "plat" },
//             { id: 2, label: "Pizza Luigi", type: "restaurant" }
//         ];
//         return fakeDelay(mockSuggestions.filter(item => 
//             item.label.toLowerCase().includes(query.toLowerCase())
//         ));
//     },

//     searchFull: async (query) => {
//         if (!query) return { restaurants: [], dishes: [] };
//         return fakeDelay({
//             restaurants: FAKE_RESTOS,
//             dishes: FAKE_DISHES
//         });
//     }
// };