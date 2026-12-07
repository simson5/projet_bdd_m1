import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { ROUTES } from './routes';
import StartPage from './StartPage';
import HomePage from './HomePage';
import Layout from './layout/Layout';
import SearchResults from './SearchResults';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path={ROUTES.START} element={<StartPage />} />
        <Route element={<Layout />}>
          <Route path={ROUTES.ACCUEIL} element={<HomePage />} />
          <Route path={ROUTES.RECHERCHE} element={<SearchResults />} />
        </Route>
        
      </Routes>
    </BrowserRouter>
  );
}

export default App;