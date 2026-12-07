export const ROUTES = {
  RESTAURANTS: '/',
  NOUVEAU: '/restaurants/nouveau',
  FICHE: '/restaurants/:id',
  MODIFIER: '/restaurants/:id/modifier',
};

export const fiche = (id) => `/restaurants/${id}`;
export const modifier = (id) => `/restaurants/${id}/modifier`;
