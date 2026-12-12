import { createContext, useState, useEffect } from 'react';
import { apiService } from '../services/apiService';

export const UserContext = createContext();

// Pas de compte client : un client = un UUID, garde dans le navigateur
const nouvelEtat = () => ({ id_client: crypto.randomUUID(), adresse: '', cart: [], orders: [] });

/*
 * Panier : un seul restaurant a la fois (une commande = un restaurant dans l'API).
 * Element du panier : { id, nom, prix, quantity, restaurant_id, restaurant_nom }
 * Commande gardee ici : { id_commande, id_restaurant, nom_restaurant, prix_total, adresse, date,
 *                         plats, avis_envoye } -> le suivi relit le reste dans l'API (Cassandra).
 */
export const UserProvider = ({ children }) => {
    const [user, setUser] = useState(() => {
        const saved = JSON.parse(localStorage.getItem('user_state') || 'null');
        // ancien format (avant le branchement sur l'API) : on repart de zero
        if (!saved?.id_client || saved.orders?.some((o) => !o.id_commande)) return nouvelEtat();
        return { ...nouvelEtat(), ...saved };
    });

    useEffect(() => {
        localStorage.setItem('user_state', JSON.stringify(user));
    }, [user]);

    // Geocodage une seule fois quand l'adresse change : resultat garde dans `adresse_geo`
    // (utilise pour la commande et pour "pres de chez vous")
    useEffect(() => {
        const texte = user.adresse?.trim();
        if (!texte || user.adresse_geo?.texte === texte) return;
        apiService.geocoder(texte).then((geo) => {
            if (geo) setUser((prev) => (prev.adresse?.trim() === texte ? { ...prev, adresse_geo: { ...geo, texte } } : prev));
        });
    }, [user.adresse, user.adresse_geo?.texte]);

    /** Ajoute un plat. Retourne false si le panier contient un autre restaurant et que l'utilisateur refuse de le vider. */
    const addToCart = (dish) => {
        if (!dish.restaurant_id) return false;
        const autre = user.cart.find((i) => i.restaurant_id !== dish.restaurant_id);
        if (autre && !window.confirm(
            `Votre panier contient des plats de « ${autre.restaurant_nom} ».\nVider le panier pour commander chez « ${dish.restaurant_nom} » ?`
        )) return false;

        setUser((prev) => {
            const cart = autre ? [] : prev.cart;
            const existe = cart.find((i) => i.id === dish.id);
            const updatedCart = existe
                ? cart.map((i) => (i.id === dish.id ? { ...i, quantity: i.quantity + 1 } : i))
                : [...cart, {
                    id: dish.id, nom: dish.nom, prix: Number(dish.prix),
                    restaurant_id: dish.restaurant_id, restaurant_nom: dish.restaurant_nom, quantity: 1,
                }];
            return { ...prev, cart: updatedCart };
        });
        return true;
    };

    const updateQuantity = (dishId, delta) => {
        setUser((prev) => ({
            ...prev,
            cart: prev.cart
                .map((item) => (item.id === dishId ? { ...item, quantity: item.quantity + delta } : item))
                .filter((item) => item.quantity > 0),
        }));
    };

    const removeFromCart = (dishId) => {
        setUser((prev) => ({ ...prev, cart: prev.cart.filter((item) => item.id !== dishId) }));
    };

    const clearCart = () => setUser((prev) => ({ ...prev, cart: [] }));

    /**
     * POST /commandes : MongoDB (prix), Neo4j (livreur), Cassandra (commande).
     * Leve une erreur avec le message de l'API (restaurant ferme, plus de livreur, adresse...).
     */
    const placeOrder = async () => {
        if (user.cart.length === 0) return null;
        const texte = user.adresse?.trim();
        const geo = user.adresse_geo?.texte === texte ? user.adresse_geo : await apiService.geocoder(texte);
        if (!geo) throw new Error("Adresse introuvable : vérifiez votre adresse de livraison (en haut de la page).");
        const adresse = { rue: geo.rue, code_postal: geo.code_postal, ville: geo.ville, position: geo.position };

        const commande = await apiService.passerCommande({
            id_client: user.id_client,
            id_restaurant: user.cart[0].restaurant_id,
            adresse_livraison: adresse,
            plats: user.cart.map((i) => ({ id_plat: i.id, quantite: i.quantity })),
        });

        const resume = {
            id_commande: commande.id_commande,
            id_restaurant: commande.id_restaurant,
            nom_restaurant: commande.nom_restaurant,
            prix_total: Number(commande.prix_total),
            adresse: [adresse.rue, adresse.code_postal, adresse.ville].filter(Boolean).join(', '),
            date: commande.date_commande,
            plats: commande.plats.map((p) => ({ nom: p.nom, quantite: p.quantite, prix: Number(p.prix_unitaire) })),
            avis_envoye: false,
        };
        setUser((prev) => ({ ...prev, cart: [], orders: [resume, ...(prev.orders || [])] }));
        return resume;
    };

    const marquerNotee = (idCommande) => {
        setUser((prev) => ({
            ...prev,
            orders: prev.orders.map((o) => (o.id_commande === idCommande ? { ...o, avis_envoye: true } : o)),
        }));
    };

    return (
        <UserContext.Provider
            value={{ user, setUser, addToCart, updateQuantity, removeFromCart, clearCart, placeOrder, marquerNotee }}
        >
            {children}
        </UserContext.Provider>
    );
};
