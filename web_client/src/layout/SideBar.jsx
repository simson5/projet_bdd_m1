import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom'; // Ou un bouton si vous filtrez sur la même page
import './SideBar.css';

// Données temporaires en attendant l'API
const FAKE_CATEGORIES = [
    { id: 1, name: 'Burgers', slug: 'burgers', icon: '🍔' },
    { id: 2, name: 'Pizzas', slug: 'pizzas', icon: '🍕' },
    { id: 3, name: 'Sushis', slug: 'sushis', icon: '🍣' },
    { id: 4, name: 'Tacos', slug: 'tacos', icon: '🌮' },
    { id: 5, name: 'Desserts', slug: 'desserts', icon: '🍰' },
    { id: 6, name: 'Boissons', slug: 'boissons', icon: '🥤' },
];

function SideBar() {
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        // Simulation d'un chargement API (à remplacer par fetch() plus tard)
        setCategories(FAKE_CATEGORIES);
        setLoading(false);

        /* PLUS TARD AVEC VOTRE API, VOUS FEREZ JUSTE CECI :
        fetch('https://votre-api.com')
            .then(res => res.json())
            .then(data => {
                setCategories(data);
                setLoading(false);
            });
        */
    }, []);

    if (loading) {
        return <div className="sidebar-loading">Chargement...</div>;
    }

    return (
        <nav className="sidebar-nav">
            <h3 className="sidebar-title">Catégories</h3>
            <ul className="sidebar-list">
                {categories.map((cat) => (
                    <li key={cat.id} className="sidebar-item">
                        {/* Utilisez Link si chaque catégorie a une URL (ex: /categorie/pizzas) */}
                        <Link to={`/categorie/${cat.slug}`} className="sidebar-link">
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
