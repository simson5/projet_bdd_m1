import { useRef } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';

function HorizontalSection({ title, children }) {
    const scrollRef = useRef(null);

    const scroll = (direction) => {
        if (!scrollRef.current) return;
        const scrollAmount = 520; // Fait défiler d'environ 2 cartes à la fois
        scrollRef.current.scrollBy({
            left: direction === 'left' ? -scrollAmount : scrollAmount,
            behavior: 'smooth',
        });
    };

    return (
        <section className="home-section">
            <div className="section-header">
                <h2 className="section-title">{title}</h2>
                <div className="section-nav-buttons">
                    <button 
                        type="button" 
                        className="scroll-arrow-btn" 
                        onClick={() => scroll('left')}
                        aria-label="Défiler à gauche"
                    >
                        <ChevronLeft size={18} />
                    </button>
                    <button 
                        type="button" 
                        className="scroll-arrow-btn" 
                        onClick={() => scroll('right')}
                        aria-label="Défiler à droite"
                    >
                        <ChevronRight size={18} />
                    </button>
                </div>
            </div>

            <div className="horizontal-scroll-container" ref={scrollRef}>
                {children}
            </div>
        </section>
    );
}

export default HorizontalSection;