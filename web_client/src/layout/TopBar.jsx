import './TopBar.css';
import { useState, useContext } from 'react';
import { UserContext } from '../context/UserContext.jsx';
import { ShoppingBasket, Search, MapPin  } from 'lucide-react';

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
    const { user } = useContext(UserContext);

    console.log('rendu', user.adresse);

    // recoup la localisation de l'utilisateur et l'affiche dans le top bar
    // et pouvoire modifier
    return (
        <div className="location">
            <button>
                {user?.adresse?.trim() ? ( <div className="location-content"><MapPin size={16} /> <p>{user.adresse}</p></div> ) : ( <p>Renseigner adresse</p> )}
            </button>
        </div>
    )
}

function SearchManyRestaurantOrFood() {
    const [texte, setTexte] = useState('');

    const handleChange = (e) => {
        setTexte(e.target.value);
    };

    const handleSubmit = (e) => {
        e.preventDefault();
        console.log('Texte récupéré :', texte);
    };

    return (
        <div className="search-many-restaurant-food">
            <form onSubmit={handleSubmit}>
                <input type="text" placeholder="Enter nom du plat ou du restaurant" value={texte} onChange={handleChange} />
                <button type="submit">
                    rechercher <Search  size={12} />
                </button>
            </form>
        </div>
    )
}

function Cart() {
    return (
        <div className="cart">
            <button>Panier <ShoppingBasket size={18} /></button>
        </div>
    )
}

export default TopBar;