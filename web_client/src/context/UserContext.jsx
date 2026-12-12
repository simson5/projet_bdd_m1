import { createContext, useState, useEffect } from 'react';

export const UserContext = createContext();

export const UserProvider = ({ children }) => {
    const [user, setUser] = useState(() => {
        const saved = localStorage.getItem('user_state');
        if (saved) {
            const parsed = JSON.parse(saved);
            // Sécurité si un ancien format sans tableau `orders` était sauvegardé
            return { adresse: '', cart: [], orders: [], ...parsed };
        }
        return { adresse: '', cart: [], orders: [] };
    });

    useEffect(() => {
        localStorage.setItem('user_state', JSON.stringify(user));
    }, [user]);

    const addToCart = (dish) => {
        setUser((prev) => {
            const existingIndex = prev.cart.findIndex((item) => item.id === dish.id);
            let updatedCart;

            if (existingIndex > -1) {
                updatedCart = [...prev.cart];
                updatedCart[existingIndex] = {
                    ...updatedCart[existingIndex],
                    quantity: updatedCart[existingIndex].quantity + 1,
                };
            } else {
                updatedCart = [...prev.cart, { ...dish, quantity: 1 }];
            }

            return { ...prev, cart: updatedCart };
        });
    };

    const updateQuantity = (dishId, delta) => {
        setUser((prev) => ({
            ...prev,
            cart: prev.cart
                .map((item) =>
                    item.id === dishId ? { ...item, quantity: item.quantity + delta } : item
                )
                .filter((item) => item.quantity > 0),
        }));
    };

    const removeFromCart = (dishId) => {
        setUser((prev) => ({
            ...prev,
            cart: prev.cart.filter((item) => item.id !== dishId),
        }));
    };

    const clearCart = () => {
        setUser((prev) => ({ ...prev, cart: [] }));
    };

    // Ajoute la nouvelle commande sans supprimer les précédentes
    const placeOrder = () => {
        setUser((prev) => {
            if (prev.cart.length === 0) return prev;
            const total = prev.cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
            const newOrder = {
                id: `CMD-${Math.floor(100000 + Math.random() * 900000)}`,
                items: prev.cart,
                total,
                adresse: prev.adresse || 'Adresse non renseignée',
                createdAt: new Date().toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }),
                status: 'En cours de préparation',
            };
            return {
                ...prev,
                orders: [newOrder, ...(prev.orders || [])],
                cart: [],
            };
        });
    };

    return (
        <UserContext.Provider
            value={{ user, setUser, addToCart, updateQuantity, removeFromCart, clearCart, placeOrder }}
        >
            {children}
        </UserContext.Provider>
    );
};