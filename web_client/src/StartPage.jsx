import { useNavigate } from 'react-router-dom';
import './StartPage.css'
import { Search } from 'lucide-react';
import { ROUTES } from './routes';
import { useContext } from 'react';
import { UserContext } from './context/UserContext.jsx';


function SearchAdress() {


  const { user, setUser } = useContext(UserContext);
  const navigate = useNavigate();

  const handleSubmit = (event) => {
    event.preventDefault();

    const nouvelleAdresse = event.target.elements.adresse.value;

    setUser({
      ...user,
      adresse: nouvelleAdresse,
    })
    
    navigate(ROUTES.ACCUEIL);
    console.log('Texte récupéré :', user.adresse);

  };

  
  console.log('🔄 Rendu du composant | État actuel de texte :', user.adresse);

  return (
    <div className="search">
      <form onSubmit={handleSubmit}>
        <input type="text" name="adresse" placeholder="Enter votre adresse" defaultValue={user.adresse || ''} />
      <button type="submit">
        rechercher <Search size={12} />
      </button>
      </form>
      
    </div>
  )
}

function StartPage() {
  const navigate = useNavigate();

  const adresseIgnorer = () => {
    navigate(ROUTES.ACCUEIL);
  }

  return (
    <div className="start-page">
      <SearchAdress />
      
      <div className="ligne-verticale"></div>

      <div className="adresse-ignorer">
        <button onClick={adresseIgnorer}>Accéder sans adresse</button>
      </div>
      
    </div>
  )
}

export default StartPage
