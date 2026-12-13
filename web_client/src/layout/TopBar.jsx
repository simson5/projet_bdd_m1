import './TopBar.css';
import { useState, useContext, useEffect, useRef } from 'react';
import { UserContext } from '../context/UserContext.jsx';
import { ShoppingBasket, Search, MapPin, Trash2, Plus, Minus, X, Bike } from 'lucide-react';
import { useNavigate, Link } from 'react-router-dom';
import { ROUTES } from '../routes';
import { apiService } from '../services/apiService.js';


function TopBar() {
    return (
        <div className="top-bar">
            <MenuBurger />
            <Link to={ROUTES.ACCUEIL} className="logo-link">
                <p>Logo</p>
            </Link>
            <Location />
            <div className="search-container">
                <SearchManyRestaurantOrFood />
            </div>
            <ActiveOrderButton />
            <Cart />
        </div>
    );
}

function MenuBurger() {
    return (
        <div className="menu-burger">
            <button>Menu</button>
        </div>
    )
}

function Location() {
    // Récupérez la fonction de mise à jour depuis votre Context (ex: setUser ou updateAdresse)
    const { user, setUser } = useContext(UserContext); 
    
    // État pour ouvrir/fermer le popup
    const [isOpen, setIsOpen] = useState(false);
    // État pour le champ texte (pré-rempli avec l'adresse actuelle si elle existe)
    const [nouvelleAdresse, setNouvelleAdresse] = useState(user?.adresse || '');

    const handleSave = (e) => {
        e.preventDefault();
        // Met à jour l'adresse dans le UserContext
        if (setUser) {
            setUser({ ...user, adresse: nouvelleAdresse });
        }
        setIsOpen(false); // Ferme le popup après sauvegarde
    };

    return (
        <div className="location">
            {/* Bouton qui ouvre le popup */}
            <button type="button" onClick={() => setIsOpen(true)}>
                {user?.adresse?.trim() ? (
                    <div className="location-content">
                        <MapPin size={16} /> <p>{user.adresse}</p>
                    </div>
                ) : (
                    <p>Renseigner adresse</p>
                )}
            </button>

            {/* Le Popup s'affiche uniquement si isOpen est true */}
            {isOpen && (
                <div className="location-modal-overlay" onClick={() => setIsOpen(false)}>
                    {/* e.stopPropagation() empêche de fermer le popup quand on clique à l'intérieur */}
                    <div className="location-modal-content" onClick={(e) => e.stopPropagation()}>
                        <h3>Votre adresse de livraison</h3>
                        <form onSubmit={handleSave}>
                            <input
                                type="text"
                                placeholder="Ex: 12 Rue Nationale, Tours"
                                value={nouvelleAdresse}
                                onChange={(e) => setNouvelleAdresse(e.target.value)}
                                autoFocus
                            />
                            <div className="location-modal-content .location-modal-actions">
                                <button type="button" onClick={() => setIsOpen(false)}>
                                    Annuler
                                </button>
                                <button type="submit">
                                    Enregistrer
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}


function SearchManyRestaurantOrFood() {
    const [texte, setTexte] = useState('');
    const [suggestions, setSuggestions] = useState([]);
    const [showDropdown, setShowDropdown] = useState(false);
    const navigate = useNavigate();

    const searchContainerRef = useRef(null);
    const ignoreNextFetch = useRef(false);

    // Ferme la liste si on clique en dehors du composant
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (searchContainerRef.current && !searchContainerRef.current.contains(event.target)) {
                setShowDropdown(false);
            }
        };

        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    // Déclenche la recherche de suggestions avec un délai (Debounce)
    useEffect(() => {
        if (ignoreNextFetch.current) {
            ignoreNextFetch.current = false;
            return;
        }

        if (texte.trim().length < 2) {
            setSuggestions([]);
            setShowDropdown(false);
            return;
        }

        const timer = setTimeout(() => {
            apiService.getSuggestions(texte).then((data) => {
                setSuggestions(data);
                setShowDropdown(true);
            });
        }, 300); // Attend 300ms après la dernière lettre tapée

        return () => clearTimeout(timer); // Annule le timer précédent si l'utilisateur tape encore
    }, [texte]);

    // Quand on valide le formulaire (Entrée ou clic sur bouton)
    const handleSubmit = (e) => {
        e.preventDefault();
        if (!texte.trim()) return;
        setShowDropdown(false);
        // Redirige vers la page de résultats avec le mot-clé dans l'URL
        navigate(`/recherche?q=${encodeURIComponent(texte.trim())}`);
    };

    // Quand on clique sur une proposition dans la liste déroulante
    const handleSelectSuggestion = (suggestion) => {
        ignoreNextFetch.current = true;
        setTexte(suggestion.nom);
        setShowDropdown(false);
        navigate(`/recherche?q=${encodeURIComponent(suggestion.nom)}`);
    };

    return (
        <div ref={searchContainerRef} className="search-many-restaurant-food" style={{ position: 'relative' }}>
            <form onSubmit={handleSubmit}>
                <input
                    type="text"
                    placeholder="Entrez nom du plat ou du restaurant"
                    value={texte}
                    onChange={(e) => setTexte(e.target.value)}
                    onFocus={() => suggestions.length > 0 && setShowDropdown(true)}
                />
                <button type="submit">
                    rechercher <Search size={12} />
                </button>
            </form>

            {/* Liste déroulante des propositions */}
            {showDropdown && suggestions.length > 0 && (
                <ul className="search-suggestions-dropdown">
                    {suggestions.map((item) => (
                        <li 
                            key={`${item.type}-${item.id}`} 
                            onClick={() => handleSelectSuggestion(item)}
                        >
                            <span>{item.nom}</span>
                            <small className="suggestion-badge">{item.types_cuisine?.join(', ')}</small>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}

function Cart() {
    const { user, updateQuantity, removeFromCart, placeOrder } = useContext(UserContext);
    const [isCartOpen, setIsCartOpen] = useState(false);
    const [envoi, setEnvoi] = useState(false);
    const [erreur, setErreur] = useState('');
    const navigate = useNavigate();

    const totalItems = user.cart.reduce((sum, item) => sum + item.quantity, 0);
    const totalPrice = user.cart.reduce((sum, item) => sum + item.prix * item.quantity, 0);

    // POST /commandes : le prix final est recalcule par l'API a partir de MongoDB
    const handleOrder = async () => {
        setErreur('');
        setEnvoi(true);
        try {
            await placeOrder();
            setIsCartOpen(false);
            navigate(ROUTES.COMMANDE);
        } catch (e) {
            setErreur(e.message);
        } finally {
            setEnvoi(false);
        }
    };

    return (
        <div className="cart">
            <button className="cart-trigger-btn" onClick={() => setIsCartOpen(true)}>
                Panier <ShoppingBasket size={18} />
                {totalItems > 0 && <span className="cart-badge">{totalItems}</span>}
            </button>

            {isCartOpen && (
                <div className="cart-drawer-overlay" onClick={() => setIsCartOpen(false)}>
                    <div className="cart-drawer" onClick={(e) => e.stopPropagation()}>
                        <div className="cart-drawer-header">
                            <h3>Votre panier ({totalItems})</h3>
                            <button className="icon-btn" onClick={() => setIsCartOpen(false)}>
                                <X size={20} />
                            </button>
                        </div>

                        <div className="cart-drawer-body">
                            {user.cart.length === 0 ? (
                                <p className="empty-cart-msg">Votre panier est vide.</p>
                            ) : (
                                <ul className="cart-items-list">
                                    {user.cart.map((item) => (
                                        <li key={item.id} className="cart-item">
                                            <div className="cart-item-info">
                                                <strong>{item.nom}</strong>
                                                <small>{item.restaurant_nom}</small>
                                                <span>{(item.prix * item.quantity).toFixed(2)} €</span>
                                            </div>
                                            <div className="cart-item-controls">
                                                <button onClick={() => updateQuantity(item.id, -1)}>
                                                    <Minus size={14} />
                                                </button>
                                                <span>{item.quantity}</span>
                                                <button onClick={() => updateQuantity(item.id, 1)}>
                                                    <Plus size={14} />
                                                </button>
                                                <button 
                                                    className="delete-item-btn" 
                                                    onClick={() => removeFromCart(item.id)}
                                                >
                                                    <Trash2 size={14} />
                                                </button>
                                            </div>
                                        </li>
                                    ))}
                                </ul>
                            )}
                        </div>

                        {user.cart.length > 0 && (
                            <div className="cart-drawer-footer">
                                <div className="cart-total">
                                    <span>Total</span>
                                    <strong>{totalPrice.toFixed(2)} €</strong>
                                </div>
                                <small className="cart-adresse">
                                    Livraison : {user.adresse?.trim() || 'renseignez votre adresse en haut de la page'}
                                </small>
                                {erreur && <p className="cart-erreur">{erreur}</p>}
                                <button className="checkout-btn" onClick={handleOrder} disabled={envoi || !user.adresse?.trim()}>
                                    {envoi ? 'Envoi de la commande…' : 'Commander'}
                                </button>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

function ActiveOrderButton() {
    const { user } = useContext(UserContext);
    const navigate = useNavigate();

    const orderCount = user?.orders?.length || 0; // commandes passees depuis ce navigateur
    if (orderCount === 0) return null;

    return (
        <button 
            type="button" 
            className="active-order-btn"
            onClick={() => navigate(ROUTES.COMMANDE)}
        >
            <Bike size={18} />
            <span>
                {orderCount > 1 ? `Suivre mes commandes (${orderCount})` : 'Suivre la commande'}
            </span>
            <span className="pulse-dot"></span>
        </button>
    );
}

export default TopBar;