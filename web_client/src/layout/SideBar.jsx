import { Link } from 'react-router-dom';
import './SideBar.css';

// Categories fixes : un clic lance la recherche plein texte (R3) sur ce mot
const CATEGORIES = [
    { id: 1, name: 'Burgers', recherche: 'burger', icon: '🍔' },
    { id: 2, name: 'Pizzas', recherche: 'pizza', icon: '🍕' },
    { id: 3, name: 'Sushis', recherche: 'sushi', icon: '🍣' },
    { id: 4, name: 'Kebabs', recherche: 'kebab', icon: '🥙' },
    { id: 5, name: 'Crêpes', recherche: 'crepe', icon: '🥞' },
    { id: 6, name: 'Asiatique', recherche: 'asian', icon: '🍜' },
];

function SideBar() {
    return (
        <nav className="sidebar-nav">
            <h3 className="sidebar-title">Catégories</h3>
            <ul className="sidebar-list">
                {CATEGORIES.map((cat) => (
                    <li key={cat.id} className="sidebar-item">
                        <Link to={`/recherche?q=${encodeURIComponent(cat.recherche)}`} className="sidebar-link">
                            <span className="sidebar-icon">{cat.icon}</span>
                            <span>{cat.name}</span>
                        </Link>
                    </li>
                ))}
            </ul>
        </nav>
    );
}

export default SideBar;
