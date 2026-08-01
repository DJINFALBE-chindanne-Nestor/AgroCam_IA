# AgroCam IA — Backend + Application Desktop

## Architecture

```
agrocamAPI/
├── api.py            ← Backend Flask REST (JWT auth, prédictions, historique)
├── main_window.py    ← Application Desktop PyQt5 (interface graphique)
├── auth_dialog.py    ← Dialogue d'authentification partagée ← NOUVEAU
├── launch.py         ← Point d'entrée de l'application desktop
├── .env              ← Configuration (clés API, JWT secrets)
└── requirements_api.txt
```

## Démarrage rapide

### 1. Installer les dépendances
```bash
pip install -r requirements_api.txt
```

### 2. Démarrer le backend API (dans un terminal)
```bash
python api.py
# → Serveur disponible sur http://localhost:5000/api/v1
```

### 3. Démarrer l'application Desktop (dans un autre terminal)
```bash
python launch.py
# → L'écran de connexion s'affiche au démarrage
```

## Authentification

Au lancement de l'application desktop :
- Si aucune session n'existe → Dialogue de connexion/inscription
- Si une session est stockée (QSettings) → Vérification automatique et accès direct
- L'utilisateur connecté est affiché dans la barre de statut en bas
- Bouton "Déconnexion" disponible dans la barre de statut

## API REST — Endpoints principaux

| Méthode | URL | Description |
|---------|-----|-------------|
| POST | `/api/v1/auth/register` | Inscription |
| POST | `/api/v1/auth/login` | Connexion |
| POST | `/api/v1/auth/refresh` | Rafraîchir le token |
| POST | `/api/v1/auth/logout` | Déconnexion |
| GET  | `/api/v1/user/profile` | Profil utilisateur |
| GET  | `/api/v1/history` | Historique analyses |
| POST | `/api/v1/predict/yield` | Prédiction rendement |
| GET  | `/api/v1/health` | État du serveur |

## Configuration réseau

Dans `.env`, modifier `API_BASE_URL` selon votre déploiement :
- **Développement local** : `http://localhost:5000/api/v1`
- **Réseau local** : `http://192.168.1.X:5000/api/v1`
- **Production** : `https://votre-domaine.com/api/v1`
