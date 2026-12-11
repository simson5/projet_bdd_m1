import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Star, Clock, MapPin } from 'lucide-react';
import { restaurantApi } from './services/api';
import { DishCard } from './composant/Card';
import './RestaurantPage.css';

function RestaurantPage() {
    const { id } = useParams();
    const navigate = useNavigate();

    const [restaurant, setRestaurant] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        setLoading(true);
        restaurantApi.getRestaurantById(id).then((data) => {
            setRestaurant(data);
            setLoading(false);
        });
    }, [id]);

    if (loading) return <p>Chargement du menu...</p>;
    if (!restaurant) return <p>Restaurant introuvable.</p>;

    return (
        <div className="restaurant-page">
            <button className="back-btn" onClick={() => navigate(-1)}>
                <ArrowLeft size={16} /> Retour
            </button>

            <div className="restaurant-header">
                <img src={restaurant.image} alt={restaurant.name} className="restaurant-banner" />
                <div className="restaurant-info">
                    <h1>{restaurant.name}</h1>
                    <div className="restaurant-meta">
                        <span><Star size={16} /> {restaurant.rating}</span>
                        <span><Clock size={16} /> {restaurant.deliveryTime}</span>
                        <span><MapPin size={16} /> {restaurant.address}</span>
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
                                dish={dish} 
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