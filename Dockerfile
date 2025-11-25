# Étape 1: Choisir une image de base Python
# Optez pour une image "slim" pour réduire la taille.
# Si vous avez besoin du support GPU, vous devrez utiliser une image de base compatible CUDA.
# Exemple: FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04
FROM python:3.10-slim

# Étape 2: Définir des variables d'environnement
# PYTHONUNBUFFERED assure que les sorties Python sont envoyées directement aux logs du conteneur.
ENV PYTHONUNBUFFERED=1
# GRADIO_SERVER_NAME permet à Gradio d'être accessible depuis l'extérieur du conteneur.
ENV GRADIO_SERVER_NAME="0.0.0.0"
# Variable pour le chemin du modèle (sera utile si monté via volume)
# L'application devra lire ce chemin pour charger le modèle.
# ENV MODEL_PATH_CONTAINER="/app/model/your_mistral_model.gguf"

# Étape 3: Définir le répertoire de travail dans le conteneur
WORKDIR /home/lovitonp10/perso/school_assistant #/app

# Étape 4: (Optionnel) Installer des dépendances système si nécessaire
# Par exemple, si llama-cpp-python nécessite des outils de compilation :
# RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc && rm -rf /var/lib/apt/lists/*
# Décommentez et adaptez si une de vos bibliothèques Python a des prérequis système.

# Étape 5: Copier le fichier des dépendances et les installer
# Copier requirements.txt d'abord pour profiter du cache Docker si les dépendances ne changent pas. [3]
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Étape 6: Copier le reste du code de l'application
# Assurez-vous d'avoir un fichier.dockerignore pour exclure les fichiers/dossiers inutiles
# (comme.venv,.git, __pycache__, et surtout les gros fichiers de modèle si vous ne les montez pas). [3]
COPY . .

# Étape 7: Gérer le fichier du modèle (RAPPEL: Le montage de volume est PRÉFÉRÉ)
# L'application Python doit être configurée pour charger le modèle depuis MODEL_PATH_CONTAINER.
# Le fichier modèle lui-même sera fourni via un montage de volume lors de `docker run` ou via `docker-compose.yml`.
# Ne PAS utiliser `COPY` ici pour de gros fichiers de modèle.

# Étape 8: Exposer le port sur lequel Gradio écoute
# Le port par défaut de Gradio est 7860.
EXPOSE 7860

# Étape 9: (Optionnel mais recommandé pour la sécurité) Créer un utilisateur non-root [3, 1]
# RUN useradd -ms /bin/bash appuser
# USER appuser
# Si vous utilisez un utilisateur non-root, assurez-vous que /app a les bonnes permissions.

# Étape 10: Définir la commande pour lancer l'application
# Remplacez "your_main_script.py" par le nom de votre script principal Gradio/Langchain.
CMD ["python", "gradio_ui_v2.py"]