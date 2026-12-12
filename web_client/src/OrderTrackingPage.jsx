import { useState, useContext, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { MapPin, Clock, CheckCircle2, Navigation, ArrowLeft, Star, X } from 'lucide-react';
import { UserContext } from './context/UserContext';
import { apiService } from './services/apiService';
import { ROUTES } from './routes';
import './OrderTrackingPage.css';

/*
 * Suivi d'une commande, tout vient de l'API :
 * - Neo4j     : itineraire restaurant -> client (plus court chemin), lu une fois ;
 * - Cassandra : statut (Q1), etapes (Q3) et derniere position du livreur (Q4b), relus toutes les 2 s.
 * La livraison est simulee cote API : un point GPS par seconde entre DEPART et ARRIVE.
 */

const ETAPES = ['CREEE', 'ACCEPTEE', 'EN_PREPARATION', 'DEPART', 'ARRIVE'];
const LIBELLES = {
    CREEE: 'Commande reçue',
    ACCEPTEE: 'Acceptée par le restaurant',
    EN_PREPARATION: 'En préparation',
    DEPART: 'Le livreur est en route',
    ARRIVE: 'Livrée',
    ANNULEE: 'Annulée',
};
const FINIS = ['ARRIVE', 'ANNULEE'];

// Cassandra renvoie des dates UTC sans fuseau ("2026-12-12T18:00:00") : on precise UTC
const dateUtc = (d) => new Date(/[Zz]|[+-]\d\d:\d\d$/.test(d) ? d : d + 'Z');
const heure = (d) => dateUtc(d).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });

// Texte a droite du point, ou a gauche s'il sortirait du cadre
function Etiquette({ x, y, texte }) {
    const aGauche = x > 300;
    return (
        <text x={aGauche ? x - 10 : x + 10} y={y - 8} textAnchor={aGauche ? 'end' : 'start'} className="suivi-texte">
            {texte}
        </text>
    );
}

function CarteTrajet({ itineraire, position }) {
    const points = itineraire?.points ?? [];
    if (points.length < 2) {
        return (
            <div className="map-placeholder">
                <div className="map-placeholder-badge"><Navigation size={28} /></div>
                <p>Calcul de l'itinéraire…</p>
            </div>
        );
    }
    // Projection simple (equirectangulaire) des lat/lon dans un cadre de 400 x 300
    const tous = position ? [...points, position] : points;
    const lats = tous.map((p) => p.latitude);
    const lons = tous.map((p) => p.longitude);
    const k = Math.cos((47.39 * Math.PI) / 180); // 1° de longitude est plus court qu'1° de latitude
    const [minLa, maxLa, minLo, maxLo] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)];
    const echelle = Math.min(360 / (((maxLo - minLo) * k) || 1e-6), 260 / ((maxLa - minLa) || 1e-6));
    const xy = (p) => [20 + (p.longitude - minLo) * k * echelle, 280 - (p.latitude - minLa) * echelle];
    const trace = points.map((p) => xy(p).join(',')).join(' ');
    const [rx, ry] = xy(points[0]);
    const [cx, cy] = xy(points[points.length - 1]);
    const livreur = position && xy(position);

    return (
        <svg className="suivi-svg" viewBox="0 0 400 300" role="img" aria-label="Trajet du livreur">
            <polyline points={trace} className="suivi-trace" />
            <circle cx={rx} cy={ry} r="7" className="suivi-resto" />
            <Etiquette x={rx} y={ry} texte="Restaurant" />
            <circle cx={cx} cy={cy} r="7" className="suivi-client" />
            <Etiquette x={cx} y={cy} texte="Vous" />
            {livreur && <circle cx={livreur[0]} cy={livreur[1]} r="8" className="suivi-livreur" />}
        </svg>
    );
}

function Minuteur({ statuts, itineraire, statut }) {
    const [maintenant, setMaintenant] = useState(() => Date.now());
    useEffect(() => {
        const t = setInterval(() => setMaintenant(Date.now()), 1000);
        return () => clearInterval(t);
    }, []);

    if (statut === 'ARRIVE') return <p className="suivi-timer fini">Votre commande est arrivée, bon appétit !</p>;
    if (statut === 'ANNULEE') return <p className="suivi-timer annule">Commande annulée.</p>;
    const depart = statuts.find((s) => s.statut === 'DEPART');
    if (!depart || !itineraire) return <p className="suivi-timer">Le restaurant prépare votre commande…</p>;

    const reste = Math.max(0, Math.round((dateUtc(depart.temps).getTime() + itineraire.duree_s * 1000 - maintenant) / 1000));
    return (
        <p className="suivi-timer">
            Arrivée dans <strong>{Math.floor(reste / 60)} min {String(reste % 60).padStart(2, '0')} s</strong>
        </p>
    );
}

function FenetreAvis({ commande, idClient, onFini, onFermer }) {
    const [note, setNote] = useState(5);
    const [commentaire, setCommentaire] = useState('');
    const [erreur, setErreur] = useState('');

    const envoyer = async (e) => {
        e.preventDefault();
        try {
            await apiService.noter(commande.id_restaurant, {
                id_client: idClient, id_commande: commande.id_commande, note, commentaire: commentaire.trim() || null,
            });
            onFini();
        } catch (err) {
            if (err.status === 409) onFini(); // deja note
            else setErreur(err.message);
        }
    };

    return (
        <div className="dish-modal-overlay" onClick={onFermer}>
            <form className="modal-avis" onClick={(e) => e.stopPropagation()} onSubmit={envoyer}>
                <button type="button" className="dish-modal-close" onClick={onFermer} aria-label="Fermer"><X size={20} /></button>
                <h2>Votre commande est arrivée !</h2>
                <p>Comment était « {commande.nom_restaurant} » ?</p>
                <div className="etoiles">
                    {[1, 2, 3, 4, 5].map((n) => (
                        <button type="button" key={n} onClick={() => setNote(n)} aria-label={`${n} étoile${n > 1 ? 's' : ''}`}>
                            <Star size={30} fill={n <= note ? '#fab005' : 'none'} color="#fab005" />
                        </button>
                    ))}
                </div>
                <textarea placeholder="Un commentaire ? (facultatif)" value={commentaire} maxLength={1000}
                    onChange={(e) => setCommentaire(e.target.value)} />
                {erreur && <p className="cart-erreur">{erreur}</p>}
                <button type="submit" className="add-to-cart-btn">Envoyer mon avis</button>
            </form>
        </div>
    );
}

// Partie gauche : trajet et etapes d'UNE commande. Remonte a chaque changement de commande (key).
function SuiviCommande({ commande, statut, idClient, onNotee }) {
    const [statuts, setStatuts] = useState([]); // Q3
    const [itineraire, setItineraire] = useState(null);
    const [position, setPosition] = useState(null);
    const [avisFerme, setAvisFerme] = useState(false);
    const id = commande.id_commande;

    // Itineraire (Neo4j) : une fois
    useEffect(() => {
        apiService.getItineraire(id).then(setItineraire).catch(() => {});
    }, [id]);

    // Etapes (Q3) et position du livreur (Q4b), toutes les 2 s tant que la commande n'est pas finie
    useEffect(() => {
        const charger = () => {
            apiService.getStatuts(id).then(setStatuts).catch(() => {});
            if (statut === 'DEPART') apiService.getPosition(id).then(setPosition).catch(() => {}); // pas de point avant le depart
        };
        charger();
        if (FINIS.includes(statut)) return;
        const t = setInterval(charger, 2000);
        return () => clearInterval(t);
    }, [id, statut]);

    const etapeCourante = ETAPES.indexOf(statut);
    const montrerAvis = statut === 'ARRIVE' && !commande.avis_envoye && !avisFerme;

    return (
        <div className="suivi-carte">
            <h3>{commande.nom_restaurant} → {commande.adresse}</h3>
            <CarteTrajet itineraire={itineraire} position={statut === 'ARRIVE' ? null : position} />
            {itineraire && (
                <p className="suivi-info">
                    {(itineraire.distance_m / 1000).toFixed(1)} km par la route · calculé par {itineraire.methode}
                </p>
            )}
            <Minuteur statuts={statuts} itineraire={itineraire} statut={statut} />
            <ol className="suivi-etapes">
                {ETAPES.map((e, i) => {
                    const s = statuts.find((x) => x.statut === e);
                    return (
                        <li key={e} className={i <= etapeCourante ? 'faite' : ''}>
                            <span>{LIBELLES[e]}</span>
                            {s && <small>{heure(s.temps)}</small>}
                        </li>
                    );
                })}
            </ol>
            {statut === 'ARRIVE' && !commande.avis_envoye && avisFerme && (
                <button className="add-to-cart-btn" onClick={() => setAvisFerme(false)}>Noter le restaurant</button>
            )}
            {montrerAvis && (
                <FenetreAvis commande={commande} idClient={idClient} onFini={onNotee} onFermer={() => setAvisFerme(true)} />
            )}
        </div>
    );
}

function OrderTrackingPage() {
    const { user, marquerNotee } = useContext(UserContext);
    const navigate = useNavigate();
    const orders = user.orders || [];

    const [selectedOrderId, setSelectedOrderId] = useState(null);
    const [etats, setEtats] = useState({}); // id_commande -> statut courant (Q1)

    const activeOrder = orders.find((o) => o.id_commande === selectedOrderId) || orders[0];
    const idActive = activeOrder?.id_commande;

    // Statut courant de toutes les commandes pas encore terminees (Q1), toutes les 2 s
    const enCours = orders.filter((o) => !FINIS.includes(etats[o.id_commande])).map((o) => o.id_commande).join(',');
    useEffect(() => {
        if (!enCours) return;
        const charger = () => enCours.split(',').forEach((id) => {
            apiService.getCommande(id)
                .then((c) => setEtats((e) => (e[id] === c.statut ? e : { ...e, [id]: c.statut })))
                .catch(() => {});
        });
        charger();
        const t = setInterval(charger, 2000);
        return () => clearInterval(t);
    }, [enCours]);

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

    return (
        <div className="order-tracking-page">
            <div className="order-split-container">
                {/* MOITIE GAUCHE : trajet et etapes de la commande selectionnee */}
                <div className="order-left-panel">
                    <SuiviCommande
                        key={idActive}
                        commande={activeOrder}
                        statut={etats[idActive]}
                        idClient={user.id_client}
                        onNotee={() => marquerNotee(idActive)}
                    />
                </div>

                {/* MOITIE DROITE : toutes les commandes de ce navigateur */}
                <div className="order-right-panel">
                    <div className="orders-stack">
                        {orders.map((order) => {
                            const isSelected = order.id_commande === idActive;
                            const statut = etats[order.id_commande];
                            return (
                                <div
                                    key={order.id_commande}
                                    className={`order-summary-card ${isSelected ? 'selected-order-card' : ''}`}
                                    onClick={() => setSelectedOrderId(order.id_commande)}
                                >
                                    <div className="order-status-header">
                                        <div className="status-badge">
                                            <CheckCircle2 size={18} />
                                            <span>{LIBELLES[statut] ?? '…'}</span>
                                        </div>
                                        <span className="order-number">#{order.id_commande.slice(0, 8)}</span>
                                    </div>

                                    <h2>{order.nom_restaurant}</h2>

                                    <div className="order-delivery-info">
                                        <div className="info-row">
                                            <MapPin size={16} />
                                            <span>Livraison à : <strong>{order.adresse}</strong></span>
                                        </div>
                                        <div className="info-row">
                                            <Clock size={16} />
                                            <span>Commandé à <strong>{heure(order.date)}</strong></span>
                                        </div>
                                    </div>

                                    <div className="order-items-section">
                                        <h3>Articles commandés</h3>
                                        <ul className="order-items-list">
                                            {order.plats.map((item, i) => (
                                                <li key={i} className="order-item-row">
                                                    <div className="order-item-left">
                                                        <span className="item-qty">{item.quantite}x</span>
                                                        <p className="item-name">{item.nom}</p>
                                                    </div>
                                                    <span className="item-subtotal">{(item.prix * item.quantite).toFixed(2)} €</span>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>

                                    <div className="order-totals-section">
                                        <div className="total-line">
                                            <span>Frais de livraison</span>
                                            <span>Offerts</span>
                                        </div>
                                        <div className="total-line grand-total">
                                            <span>Total payé</span>
                                            <strong>{order.prix_total.toFixed(2)} €</strong>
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
