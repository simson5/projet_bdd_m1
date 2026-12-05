import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { ROUTES } from './routes';
import Layout from './layout/Layout';
import ListeRestaurants from './pages/ListeRestaurants';
import FicheRestaurant from './pages/FicheRestaurant';
import FormulaireRestaurant from './pages/FormulaireRestaurant';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path={ROUTES.RESTAURANTS} element={<ListeRestaurants />} />
          <Route path={ROUTES.NOUVEAU} element={<FormulaireRestaurant />} />
          <Route path={ROUTES.FICHE} element={<FicheRestaurant />} />
          <Route path={ROUTES.MODIFIER} element={<FormulaireRestaurant />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
