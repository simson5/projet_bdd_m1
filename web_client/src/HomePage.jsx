import './HomePage.css'
import { useState, useEffect, useContext } from 'react';
import { UserContext } from './context/UserContext';
import HorizontalSection from './composant/HorizontalSection';
import { RestaurantCard, DishCard } from './composant/Card';
//import { restaurantApi } from './services/api';
import { apiService } from './services/apiService';

function HomePage() {
  	const { user } = useContext(UserContext);
    const hasAddress = Boolean(user?.adresse?.trim());

    // États qui reçoivent directement les données triées par l'API
    const [topRestos, setTopRestos] = useState([]);
    const [nearbyRestos, setNearbyRestos] = useState([]);
    const [cheapestDishes, setCheapestDishes] = useState([]);
    const [fastRestos, setFastRestos] = useState([]);
    const [loading, setLoading] = useState(true);

    // 1. Chargement des sections générales au montage de la page
    useEffect(() => {
        async function loadGeneralData() {
            setLoading(true);
            const [top, dishes, fast] = await Promise.all([
                apiService.getTopRated(),
                apiService.getCheapestDishes(),
                [],
                //restaurantApi.getFastDelivery(),
            ]);
            setTopRestos(top);
            setCheapestDishes(dishes);
            setFastRestos(fast);
            setLoading(false);
        }
        loadGeneralData();
    }, []);

    // 2. Appel API spécifique dès que l'utilisateur renseigne ou modifie son adresse
    useEffect(() => {
        if (!hasAddress) {
            setNearbyRestos([]);
            return;
        }
        apiService.getNearby(user.adresse_geo?.position).then((data) => {
            setNearbyRestos(data);
        });
    }, [user?.adresse_geo?.position, hasAddress]);

    if (loading) return <p>Chargement des restaurants...</p>;

    return (
        <div className="home-page">
            {/* SECTION 1 : Près de chez vous */}
            <section className="home-section">
                <h2 className="section-title">📍 Près de chez vous</h2>
                {!hasAddress ? (
                    <div className="address-prompt-card">
                        <p>Renseignez votre adresse en haut pour voir les restaurants à proximité.</p>
                    </div>
                ) : nearbyRestos.length > 0 ? (
                    <div className="horizontal-scroll-container">
                        {nearbyRestos.map((resto) => (
                            <RestaurantCard key={resto.id} resto={resto} />
                        ))}
                    </div>
                ) : (
                    <p>Aucun restaurant disponible à cette adresse.</p>
                )}
            </section>

            {/* SECTION 2 : Mieux notés */}
            <HorizontalSection title="⭐ Les restaurants les mieux notés">
                {topRestos.map((resto) => (
                    <RestaurantCard key={resto.id} resto={resto} />
                ))}
            </HorizontalSection>

            {/* SECTION 3 : Plats populaires */}
            <HorizontalSection title="🔥 Les plats les moins chers">
                {cheapestDishes.map((dish) => (
                    <DishCard key={dish.id} dish={dish} />
                ))}
            </HorizontalSection>

            {/* SECTION 4 : Livraison rapide */}
            {/* <HorizontalSection title="⚡ Livraison rapide">
                {fastRestos.map((resto) => (
                    <RestaurantCard key={resto.id} resto={resto} />
                ))}
            </HorizontalSection> */}
        </div>
    );
}

export default HomePage;