import { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, Check } from 'lucide-react';
import { UserContext } from '../context/UserContext';
import DishModal from './DishModal';
import './Card.css';

function RestaurantCard({ resto }) {
    const navigate = useNavigate();

    return (
        <div
            className="item-card clickable-card"
            onClick={() => navigate(`/restaurant/${resto.id}`)}
        >
            {/* <img src={resto.image} alt={resto.nom} className="card-img" /> */}
            <h4>{resto.nom}</h4>
            {resto.types_cuisine?.length > 0 && (
                <p className="sub-text">{resto.types_cuisine.slice(0, 3).join(' · ')}</p>
            )}
            <div className="card-footer">
                <span>⭐ {resto.note?.nb_avis ? `${resto.note.moyenne.toFixed(1)} (${resto.note.nb_avis})` : 'nouveau'}</span>
                {resto.distance_m != null && <span>📍 {(resto.distance_m / 1000).toFixed(1)} km</span>}
            </div>
        </div>
    );
}

function DishCard({ dish, showRestaurant = true }) {
    const { user, addToCart } = useContext(UserContext);
    const [isModalOpen, setIsModalOpen] = useState(false);

    const itemInCart = user.cart.find((i) => i.id === dish.id);
    const qtyInCart = itemInCart ? itemInCart.quantity : 0;

    return (
        <>
            <div className="item-card dish-card">
                <div className="dish-card-content">
                    <div className="dish-card-top">
                        <h4>{dish.nom}</h4>
                        <div className="dish-card-actions">
                            {dish.categorie && (
                                <span className="dish-category">{dish.categorie}</span>
                            )}
                            <button
                                type="button"
                                className="eye-btn"
                                title="Voir les détails du plat"
                                onClick={() => setIsModalOpen(true)}
                            >
                                <Eye size={16} />
                            </button>
                        </div>
                    </div>

                    {showRestaurant && dish.restaurant_nom && (
                        <p className="sub-text">Chez {dish.restaurant_nom}</p>
                    )}

                    {dish.description && (
                        <p className="dish-card-desc">{dish.description}</p>
                    )}
                </div>

                <div className="dish-card-bottom">
                    <div className="card-footer">
                        <span className="dish-price">{Number(dish.prix ?? 0).toFixed(2)} €</span>
                    </div>

                    <button
                        type="button"
                        className="add-to-cart-btn"
                        onClick={() => addToCart(dish)}
                    >
                        {qtyInCart > 0 ? (
                            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                                <Check size={16} /> Ajouté ({qtyInCart}) — +1
                            </span>
                        ) : (
                            'Ajouter au panier'
                        )}
                    </button>
                </div>
            </div>

            {isModalOpen && (
                <DishModal dish={dish} onClose={() => setIsModalOpen(false)} />
            )}
        </>
    );
}

export { DishCard, RestaurantCard };