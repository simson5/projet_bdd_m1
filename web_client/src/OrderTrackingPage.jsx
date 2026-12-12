import { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapPin, Clock, CheckCircle2, Navigation, ArrowLeft } from 'lucide-react';
import { UserContext } from './context/UserContext';
import { ROUTES } from './routes';
import './OrderTrackingPage.css';

function OrderTrackingPage() {
    const { user } = useContext(UserContext);
    const navigate = useNavigate();
    const orders = user.orders || [];

    // Permet de sélectionner quelle commande afficher sur la carte à gauche (par défaut la plus récente)
    const [selectedOrderId, setSelectedOrderId] = useState(null);

    if (orders.length === 0) {
        return (
            <div className="order-empty-state">
                <h2>Aucune commande en cours</h2>
                <p>Ajoutez des plats à votre panier pour passer une commande.</p>
                <button className="back-home-btn" onClick={() => navigate(ROUTES.ACCUEIL)}>
                    <ArrowLeft size={16} /> Retour à l'accueil
                </button>
            </div>
        );
    }

    const activeOrder = orders.find((o) => o.id === selectedOrderId) || orders[0];

    return (
        <div className="order-tracking-page">
            <div className="order-split-container">
                {/* MOITIÉ GAUCHE : Zone réservée pour la future carte */}
                <div className="order-left-panel">
                    <div className="map-placeholder">
                        <div className="map-placeholder-badge">
                            <Navigation size={28} />
                        </div>
                        <h3>Suivi du livreur — #{activeOrder.id}</h3>
                        <p>Zone réservée pour la carte interactive (Leaflet / Mapbox / OSM)</p>
                        <div className="map-route-preview">
                            <span>Restaurant</span>
                            <div className="route-line"></div>
                            <span>{activeOrder.adresse}</span>
                        </div>
                    </div>
                </div>

                {/* MOITIÉ DROITE : Liste empilée de toutes les commandes */}
                <div className="order-right-panel">
                    <div className="orders-stack">
                        {orders.map((order) => {
                            const isSelected = order.id === activeOrder.id;
                            return (
                                <div
                                    key={order.id}
                                    className={`order-summary-card ${isSelected ? 'selected-order-card' : ''}`}
                                    onClick={() => setSelectedOrderId(order.id)}
                                >
                                    <div className="order-status-header">
                                        <div className="status-badge">
                                            <CheckCircle2 size={18} />
                                            <span>{order.status}</span>
                                        </div>
                                        <span className="order-number">#{order.id}</span>
                                    </div>

                                    <h2>Récapitulatif de votre commande</h2>

                                    <div className="order-delivery-info">
                                        <div className="info-row">
                                            <MapPin size={16} />
                                            <span>Livraison à : <strong>{order.adresse}</strong></span>
                                        </div>
                                        <div className="info-row">
                                            <Clock size={16} />
                                            <span>Commandé à <strong>{order.createdAt}</strong></span>
                                        </div>
                                    </div>

                                    <div className="order-items-section">
                                        <h3>Articles commandés</h3>
                                        <ul className="order-items-list">
                                            {order.items.map((item) => (
                                                <li key={item.id} className="order-item-row">
                                                    <div className="order-item-left">
                                                        <span className="item-qty">{item.quantity}x</span>
                                                        <div>
                                                            <p className="item-name">{item.name}</p>
                                                            <small className="item-resto">{item.restaurantName}</small>
                                                        </div>
                                                    </div>
                                                    <span className="item-subtotal">
                                                        {(item.price * item.quantity).toFixed(2)} €
                                                    </span>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>

                                    <div className="order-totals-section">
                                        <div className="total-line">
                                            <span>Sous-total</span>
                                            <span>{order.total.toFixed(2)} €</span>
                                        </div>
                                        <div className="total-line">
                                            <span>Frais de livraison</span>
                                            <span>Offerts</span>
                                        </div>
                                        <div className="total-line grand-total">
                                            <span>Total payé</span>
                                            <strong>{order.total.toFixed(2)} €</strong>
                                        </div>
                                    </div>
                                </div>
                            );
                        })}

                        <button
                            type="button"
                            className="back-home-btn full-width"
                            onClick={() => navigate(ROUTES.ACCUEIL)}
                        >
                            Commander d'autres plats
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default OrderTrackingPage;