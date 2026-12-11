import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { RestaurantCard, DishCard } from './composant/Card';
import { apiService } from './services/apiService';

function SearchResults() {
    const [searchParams] = useSearchParams();
    const query = searchParams.get('q') || ''; // Récupère le texte après ?q=
    
    const [results, setResults] = useState({ restaurants: [], dishes: [] });
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        if (!query) {
            setLoading(false);
            return;
        }
        setLoading(true);
        apiService.searchFull(query).then((data) => {
            // Si data est un tableau (renvoyé par /restaurants/recherche), on le met dans restaurants
            if (Array.isArray(data)) {
                setResults({ restaurants: data, dishes: [] });
            } else {
                setResults({
                    restaurants: data?.restaurants ?? [],
                    dishes: data?.dishes ?? [],
                });
            }
            setLoading(false);
        });
    }, [query]); // Se relance automatiquement si l'utilisateur fait une nouvelle recherche

    if (loading) return <p>Recherche de "{query}" en cours...</p>;

    return (
        <div className="search-results-page">
            <h1>Résultats pour "{query}"</h1>

            <h2>Restaurants ({results?.restaurants?.length ?? 0})</h2>
            <div className="results-grid">
                {results?.restaurants?.map((resto) => (
                    <RestaurantCard key={resto.id} resto={resto} />
                ))}
            </div>

            {/* <h2>Plats ({results?.dishes?.length ?? 0})</h2>
            <div className="results-grid">
                {results?.dishes?.map((dish) => (
                    <DishCard key={dish.id} dish={dish} />
                ))}
            </div> */}
        </div>
    );
}

export default SearchResults;
