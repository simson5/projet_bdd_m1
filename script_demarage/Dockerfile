# Image Python légère
FROM python:3.12-slim

# Mise à jour des paquets de sécurité pour corriger les vulnérabilités
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

# Dossier de travail dans le conteneur
WORKDIR /app

# Installation uniquement des pilotes de bases de données pour le check
RUN pip install --no-cache-dir neo4j pymongo numpy pandas osmnx

# Copie de ton script de vérification
COPY main.py mongo_manager.py neo4j_manager.py ./

# Lancement du script au démarrage du conteneur (puis arrêt automatique)
CMD ["python", "-u", "main.py"]
