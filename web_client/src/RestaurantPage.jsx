import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Star, MapPin } from 'lucide-react';
import { apiService } from './services/apiService';
import { DishCard } from './composant/Card';
import './RestaurantPage.css';

function RestaurantPage() {
    const { id } = useParams();
    const navigate = useNavigate();

    const [restaurant, setRestaurant] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        setLoading(true);
        apiService.getRestaurantById(id)
            .then((data) => setRestaurant(data))
            .catch(() => setRestaurant(null))
            .finally(() => setLoading(false));
    }, [id]);

    if (loading) return <p>Chargement du menu...</p>;
    if (!restaurant) return <p>Restaurant introuvable.</p>;

    return (
        <div className="restaurant-page">
            <button className="back-btn" onClick={() => navigate(-1)}>
                <ArrowLeft size={16} /> Retour
            </button>

            {!restaurant.ouvert && (
                <p className="restaurant-ferme">Ce restaurant est fermé pour le moment : les commandes sont refusées.</p>
            )}

            <div className="restaurant-header">
                {/* <img src={restaurant.image} alt={restaurant.name} className="restaurant-banner" /> */}
                <div className="restaurant-info">
                    <h1>{restaurant.nom}</h1>
                    <div className="restaurant-meta">
                        <span>
                            <Star size={16} /> {(restaurant.note?.moyenne ?? 0).toFixed(1)} ({restaurant.note?.nb_avis ?? 0} avis)
                        </span>
                        {/* <span><Clock size={16} /> {restaurant.deliveryTime}</span> */}
                        <span>
                            <MapPin size={16} /> {[restaurant.adresse?.rue, restaurant.adresse?.code_postal, restaurant.adresse?.ville].filter(Boolean).join(', ')}
                        </span>
                    </div>
                </div>
            </div>

            <section className="restaurant-menu">
                <h2>À la carte ({restaurant.menu.length})</h2>
                
                {restaurant.menu.length === 0 ? (
                    <p>Aucun plat disponible pour le moment.</p>
                ) : (
                    <div className="menu-grid">
                        {restaurant.menu.map((dish) => (
                            <DishCard
                                key={dish.id}
                                dish={{ ...dish, restaurant_id: restaurant.id, restaurant_nom: restaurant.nom }}
                                showRestaurant={false}
                            />
                        ))}
                    </div>
                )}
            </section>
        </div>
    );
}

export default RestaurantPage;