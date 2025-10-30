# Todo Demo Server - FastAPI

API backend moderne pour une application Todo List avec FastAPI.

## Fonctionnalités

- ✅ CRUD complet pour les todos
- 🔍 Recherche et filtrage avancés
- 🏷️ Catégories et tags
- ⭐ Priorités (low, medium, high, urgent)
- 💖 Favoris
- 📊 Statistiques en temps réel
- 📅 Dates d'échéance
- 🎯 Tri personnalisable

## Installation

```bash
# Installer les dépendances
pip install -r requirements.txt

# Lancer le serveur
python main.py
```

Le serveur démarre sur `http://localhost:8000`

Documentation API: `http://localhost:8000/docs`

## Endpoints

- `GET /todos` - Liste tous les todos (avec filtres)
- `GET /todos/{id}` - Récupère un todo
- `POST /todos` - Crée un todo
- `PATCH /todos/{id}` - Met à jour un todo
- `DELETE /todos/{id}` - Supprime un todo
- `POST /todos/{id}/toggle` - Toggle completed
- `POST /todos/{id}/favorite` - Toggle favorite
- `GET /todos/stats` - Statistiques
- `DELETE /todos` - Supprime tous les todos complétés
