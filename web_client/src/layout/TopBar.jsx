import './TopBar.css';
import { useState, useContext, useEffect } from 'react';
import { UserContext } from '../context/UserContext.jsx';
import { ShoppingBasket, Search, MapPin  } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { restaurantApi } from '../services/api';

function TopBar() {
    return (
        <div className="top-bar">
            <MenuBurger />
            <p>Logo</p>
            <Location />
            <div className="search-container">
                <SearchManyRestaurantOrFood />
            </div>
            <Cart />
        </div>
    )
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

    // Déclenche la recherche de suggestions avec un délai (Debounce)
    useEffect(() => {
        if (texte.trim().length < 2) {
            setSuggestions([]);
            return;
        }

        const timer = setTimeout(() => {
            restaurantApi.getSuggestions(texte).then((data) => {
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
        setTexte(suggestion.label);
        setShowDropdown(false);
        navigate(`/recherche?q=${encodeURIComponent(suggestion.label)}`);
    };

    return (
        <div className="search-many-restaurant-food" style={{ position: 'relative' }}>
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
                            <span>{item.label}</span>
                            <small className="suggestion-badge">{item.type}</small>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}

function Cart() {
    return (
        <div className="cart">
            <button>Panier <ShoppingBasket size={18} /></button>
        </div>
    )
}

export default TopBar;