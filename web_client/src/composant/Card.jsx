import './Card.css';

function RestaurantCard({ resto }) {
    return (
        <div className="item-card">
            <img src={resto.image} alt={resto.name} className="card-img" />
            <h4>{resto.name}</h4>
            <div className="card-footer">
                <span>⭐ {resto.rating}</span>
                <span>🕒 {resto.deliveryTime}</span>
            </div>
        </div>
    );
}

function DishCard({ dish }) {
    return (
        <div key={dish.id} className="item-card">
            <h4>{dish.name}</h4>
            <p className="sub-text">Chez {dish.restaurantName}</p>
            <div className="card-footer">
                <span>{dish.price} €</span>
                <span>⭐ {dish.rating}</span>
            </div>
        </div>
    )
}

export { DishCard, RestaurantCard };