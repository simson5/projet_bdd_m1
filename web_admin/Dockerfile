FROM node:20-alpine

WORKDIR /app

# Copier les fichiers de dépendances et installer
COPY package*.json ./
RUN npm install

# Copier le reste du code
COPY . .

# Exposer le port par défaut de Vite
EXPOSE 5174

# L'option --host est OBLIGATOIRE pour accéder au site depuis ton navigateur hors de Docker
CMD ["npm", "run", "dev", "--", "--host"]
