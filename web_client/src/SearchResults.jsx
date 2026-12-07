import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { RestaurantCard, DishCard } from './composant/Card';
import { restaurantApi } from './services/api';

function SearchResults() {
    const [searchParams] = useSearchParams();
    const query = searchParams.get('q') || ''; // Récupère le texte après ?q=
    
    const [results, setResults] = useState({ restaurants: [], dishes: [] });
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (!query) return;
        setLoading(true);
        restaurantApi.searchFull(query).then((data) => {
            setResults(data);
            setLoading(false);
        });
    }, [query]); // Se relance automatiquement si l'utilisateur fait une nouvelle recherche

    if (loading) return <p>Recherche de "{query}" en cours...</p>;

    return (
        <div className="search-results-page">
            <h1>Résultats pour "{query}"</h1>

            <h2>Restaurants ({results.restaurants.length})</h2>
            <div className="results-grid">
                {results.restaurants.map((resto) => (
                    <RestaurantCard key={resto.id} resto={resto} />
                ))}
            </div>

            <h2>Plats ({results.dishes.length})</h2>
            <div className="results-grid">
                {results.dishes.map((dish) => (
                    <DishCard key={dish.id} dish={dish} />
                ))}
            </div>
        </div>
    );
}

export default SearchResults;
