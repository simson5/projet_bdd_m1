import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { ROUTES } from './routes';
import StartPage from './StartPage';
import HomePage from './HomePage';
import Layout from './layout/Layout';
import SearchResults from './SearchResults';
import RestaurantPage from './RestaurantPage';
import OrderTrackingPage from './OrderTrackingPage';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path={ROUTES.START} element={<StartPage />} />
        <Route element={<Layout />}>
          <Route path={ROUTES.ACCUEIL} element={<HomePage />} />
          <Route path={ROUTES.RECHERCHE} element={<SearchResults />} />
          <Route path={ROUTES.RESTAURANT} element={<RestaurantPage />} />
          <Route path={ROUTES.COMMANDE} element={<OrderTrackingPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;