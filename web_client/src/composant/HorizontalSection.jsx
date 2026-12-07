

function HorizontalSection({ title, children }) {
    return (
        <section className="home-section">
            <h2 className="section-title">{title}</h2>
            <div className="horizontal-scroll-container">
                {children}
            </div>
        </section>
    );
}

export default HorizontalSection;
