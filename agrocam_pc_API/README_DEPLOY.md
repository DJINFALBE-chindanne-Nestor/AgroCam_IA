# AgroCam IA — Guide Corrections & Déploiement Cloud

## ✅ Corrections apportées dans cette version

### 1. Historique ne s'affichait pas (`save_analysis`)
**Fichier :** `api.py` — fonction `save_analysis()` (POST `/api/v1/history`)

**Bug :** Le champ SQLAlchemy s'appelle `result_json`, mais le code utilisait `result=` (champ inexistant), ce qui faisait échouer silencieusement la sauvegarde.

```python
# ❌ AVANT (bug)
a = Analysis(..., result=json.dumps(result_data))

# ✅ APRÈS (corrigé)
a = Analysis(..., result_json=json.dumps(result_data, ensure_ascii=False, default=str))
```

---

### 2. Inscription avec username déjà existant
**Fichier :** `api.py` — fonction `register()` + nouvelle fonction `_find_user_by_username()`

**Bug :** Seul l'email était vérifié. Deux utilisateurs pouvaient s'inscrire avec le même username.

```python
# ✅ Désormais, avant la création :
if _find_user_by_username(username):
    return _err("Nom d'utilisateur déjà pris, choisissez-en un autre", 409, "USERNAME_EXISTS")
```

**Côté Android**, gérez ce cas d'erreur dans votre activité d'inscription :
```kotlin
if (errorCode == "USERNAME_EXISTS") {
    showError("Ce nom d'utilisateur est déjà pris.")
}
```

---

## 📱 Mêmes résultats PC et Android ?

**Oui, les prédictions seront identiques.** Voici pourquoi :

Le moteur de prédiction (`YieldPredictor` dans `yield_prediction.py`) est un **modèle algorithmique déterministe** — il utilise des tables de données (rendements FAO, facteurs sol, irrigation, pH, météo...) et des formules mathématiques fixes. Il n'y a **pas de fichier `.pkl` ou de réseau de neurones** à synchroniser.

→ Si Android envoie les **mêmes paramètres** à l'API (`crop`, `ph`, `soil_type`, `irrigation`, etc.), il obtiendra **exactement le même résultat** que le PC.

**Condition :** L'appli Android doit appeler l'API centrale (`/api/v1/predict/yield`), et non recalculer localement.

---

## 🌐 Héberger l'API pour qu'elle fonctionne sans le PC

### Option A — Railway (recommandé, gratuit au départ)

1. Créez un compte sur [railway.app](https://railway.app)
2. Connectez votre dépôt GitHub contenant `agrocam_pc_final/`
3. Railway détecte automatiquement Python grâce au `Procfile`
4. Ajoutez ces variables d'environnement dans Railway :

| Variable | Valeur |
|---|---|
| `SECRET_KEY` | (une chaîne secrète longue) |
| `JWT_SECRET` | (une autre chaîne secrète) |
| `PORT` | `5000` |
| `SMTP_USER` | votre email Gmail |
| `SMTP_PASS` | mot de passe d'application Gmail |

5. Railway vous donnera une URL publique du type :
   ```
   https://agrocam-production.up.railway.app
   ```
6. Dans votre app Android, remplacez `http://192.168.x.x:5000` par cette URL.

**Note :** Railway offre 500 heures/mois gratuitement. Pour un usage continu, passez au plan payant (~5$/mois).

---

### Option B — Render (aussi gratuit)

1. Créez un compte sur [render.com](https://render.com)
2. New → Web Service → connectez votre repo GitHub
3. Paramètres :
   - **Build Command :** `pip install -r requirements_api.txt`
   - **Start Command :** `python api.py`
4. Ajoutez les mêmes variables d'environnement
5. URL fournie automatiquement

**Note :** Sur le plan gratuit, Render "endort" le service après 15 min d'inactivité. La première requête prend ~30 secondes à se réveiller.

---

### Option C — VPS (hébergement permanent, ~2000 FCFA/mois)

Si vous avez un petit budget, un VPS sur [Contabo](https://contabo.com) ou [DigitalOcean](https://digitalocean.com) :

```bash
# Sur le VPS (Ubuntu)
git clone <votre-repo>
cd agrocam_pc_final
pip install -r requirements_api.txt

# Lancer en arrière-plan avec screen
screen -S agrocam
python api.py

# Ou avec systemd pour redémarrage automatique
sudo nano /etc/systemd/system/agrocam.service
```

```ini
[Unit]
Description=AgroCam IA API
After=network.target

[Service]
WorkingDirectory=/home/ubuntu/agrocam_pc_final
ExecStart=/usr/bin/python3 api.py
Restart=always
Environment=PORT=5000

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable agrocam
sudo systemctl start agrocam
```

---

## 📱 Mise à jour de l'URL de base dans Android

Dans votre app Android, cherchez le fichier de configuration réseau (probablement `ApiService.kt` ou `RetrofitClient.kt`) et changez :

```kotlin
// ❌ URL locale (marche seulement si le PC est allumé sur le même réseau)
const val BASE_URL = "http://192.168.1.x:5000/api/v1/"

// ✅ URL cloud (fonctionne partout, PC éteint ou non)
const val BASE_URL = "https://agrocam-production.up.railway.app/api/v1/"
```

---

## 🗄️ Base de données persistante

Sur Railway/Render, le fichier SQLite (`agrocam_api.db`) est réinitialisé à chaque déploiement.
Pour persister les données, ajoutez PostgreSQL :

1. Dans Railway : Add Plugin → PostgreSQL
2. Railway injecte automatiquement `DATABASE_URL`
3. L'API détecte et utilise PostgreSQL automatiquement (SQLAlchemy est déjà configuré pour ça)

---

## 📋 Résumé des corrections

| Problème | Statut | Fichier modifié |
|---|---|---|
| Historique ne s'affichait pas | ✅ Corrigé | `api.py` ligne ~833 |
| Username en double autorisé | ✅ Corrigé | `api.py` register() |
| Prédictions identiques PC/Android | ✅ Confirmé (algorithme déterministe) | — |
| API dépendante du PC | ✅ Guide fourni | `Procfile`, `railway.json` |
