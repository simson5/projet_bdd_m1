import { useContext } from 'react';
import { X } from 'lucide-react';
import { UserContext } from '../context/UserContext';

function DishModal({ dish, onClose }) {
    const { addToCart } = useContext(UserContext);

    if (!dish) return null;

    return (
        <div className="dish-modal-overlay" onClick={onClose}>
            <div className="dish-modal-content" onClick={(e) => e.stopPropagation()}>
                <button
                    type="button"
                    className="dish-modal-close"
                    onClick={onClose}
                    aria-label="Fermer"
                >
                    <X size={20} />
                </button>

                {/* {dish.image && (
                    <img
                        src={dish.image}
                        alt={dish.name}
                        className="dish-modal-img"
                    />
                )} */}

                <div className="dish-modal-body">
                    <div className="dish-modal-header">
                        <div>
                            {dish.categorie && (
                                <span className="dish-category">{dish.categorie}</span>
                            )}
                            <h2>{dish.nom}</h2>
                            {dish.restaurant_nom && (
                                <p className="sub-text" style={{ margin: '4px 0 0 0' }}>
                                    Chez {dish.restaurant_nom}
                                </p>
                            )}
                        </div>
                        <span className="dish-modal-price">
                            {Number(dish.prix ?? 0).toFixed(2)} €
                        </span>
                    </div>

                    <div className="dish-modal-meta">
                        <span>⭐ {/* {dish.rating} */ }</span>
                        {/* {dish.calories && <span>🔥 {dish.calories} kcal</span>} */}
                    </div>

                    {dish.description && (
                        <p className="dish-modal-desc">{dish.description}</p>
                    )}

                    {dish.ingredients?.length > 0 && (
                        <div className="dish-modal-section">
                            <h4>Composition / Ingrédients</h4>
                            <ul className="dish-ingredients-list">
                                {dish.ingredients.map((item, idx) => (
                                    <li key={idx}>{item}</li>
                                ))}
                            </ul>
                        </div>
                    )}

                    {dish.allergens && (
                        <div className="dish-modal-section">
                            <h4>Allergènes</h4>
                            <p className="dish-allergens">
                                {dish.allergens.length > 0
                                    ? dish.allergens.join(', ')
                                    : 'Aucun allergène majeur signalé'}
                            </p>
                        </div>
                    )}

                    <button
                        type="button"
                        className="add-to-cart-btn dish-modal-cta"
                        onClick={() => {
                            addToCart(dish);
                            onClose();
                        }}
                    >
                        Ajouter au panier • {Number(dish.prix ?? 0).toFixed(2)} €
                    </button>
                </div>
            </div>
        </div>
    );
}

export default DishModal;