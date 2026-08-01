"""
api.py — AgroCam IA REST API v1.0
Android base URL : http://<server_ip>:5000/api/v1
"""

import os
import uuid
import hashlib
import json
import math
import smtplib
import threading
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Optional, Dict, Any

from flask import Flask, request, jsonify, g
from flask_cors import CORS

# Imports optionnels
try:
    from flask_sqlalchemy import SQLAlchemy
    _HAS_SQLALCHEMY = True
except ImportError:
    _HAS_SQLALCHEMY = False

try:
    import jwt as pyjwt
    _HAS_JWT = True
except ImportError:
    _HAS_JWT = False

# Imports AgroCam
try:
    from yield_prediction import YieldPredictor
    _HAS_YIELD = True
except ImportError:
    _HAS_YIELD = False

try:
    from pest_detection import get_pests_for_crop, build_pest_prompt_context
    _HAS_PEST = True
except ImportError:
    _HAS_PEST = False

try:
    from validators import Validators
    _HAS_VALIDATORS = True
except ImportError:
    _HAS_VALIDATORS = False

try:
    from config import Config
    _HAS_CONFIG = True
except ImportError:
    _HAS_CONFIG = False

#  CONFIGURATION

app = Flask(__name__)
CORS(app, origins="*")  # Autoriser toutes origines (Android)

app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "agrocam-dev-secret-change-in-prod"),
    JWT_SECRET=os.getenv("JWT_SECRET", "agrocam-jwt-secret-change-in-prod"),
    JWT_EXPIRY_HOURS=int(os.getenv("JWT_EXPIRY_HOURS", "24")),
    JWT_REFRESH_DAYS=int(os.getenv("JWT_REFRESH_DAYS", "30")),
    SQLALCHEMY_DATABASE_URI=os.getenv(
        "DATABASE_URL", f"sqlite:///agrocam_api.db"
    ),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    API_VERSION="1.0",
    APP_NAME="AgroCam IA API",
)

#  Stockage en mémoire (fallback si SQLAlchemy absent)
_USERS_DB: Dict[str, dict] = {}
_ANALYSES_DB: Dict[str, list] = {}
_TOKENS_BLACKLIST = set()

#  MODÈLES SQLAlchemy (si disponible)

if _HAS_SQLALCHEMY:
    db = SQLAlchemy(app)

    class User(db.Model):
        __tablename__ = "users"
        id            = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
        email         = db.Column(db.String(120), unique=True, nullable=False)
        username      = db.Column(db.String(80), nullable=False)
        password_hash = db.Column(db.String(256), nullable=False)
        lang          = db.Column(db.String(5), default="fr")
        region        = db.Column(db.String(100), default="")
        phone         = db.Column(db.String(30), default="")
        farm_ha       = db.Column(db.Float, default=0.0)  # superficie totale exploitation
        created_at    = db.Column(db.DateTime, default=datetime.utcnow)
        last_login    = db.Column(db.DateTime)
        is_active     = db.Column(db.Boolean, default=True)
        analyses      = db.relationship("Analysis", backref="user", lazy=True, cascade="all, delete-orphan")

        def to_dict(self):
            return {
                "id": self.id, "email": self.email, "username": self.username,
                "lang": self.lang, "region": self.region, "phone": self.phone,
                "farm_ha": self.farm_ha,
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "last_login": self.last_login.isoformat() if self.last_login else None,
            }

    class Analysis(db.Model):
        __tablename__ = "analyses"
        id          = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
        user_id     = db.Column(db.String(36), db.ForeignKey("users.id"), nullable=False)
        type        = db.Column(db.String(30), nullable=False)  # yield | disease | pest
        crop        = db.Column(db.String(60), nullable=False)
        location    = db.Column(db.String(120), default="")
        superficie  = db.Column(db.Float, default=1.0)
        inputs_json = db.Column(db.Text, default="{}")     # paramètres bruts
        result_json = db.Column(db.Text, default="{}")     # résultat complet
        score_agro  = db.Column(db.Float, default=0.0)
        gain_fcfa   = db.Column(db.Float, default=0.0)     # gain potentiel FCFA
        created_at  = db.Column(db.DateTime, default=datetime.utcnow)

        def to_dict(self):
            return {
                "id": self.id, "user_id": self.user_id, "type": self.type,
                "crop": self.crop, "location": self.location, "superficie": self.superficie,
                "inputs": json.loads(self.inputs_json or "{}"),
                "result": json.loads(self.result_json or "{}"),
                "score_agro": self.score_agro, "gain_fcfa": self.gain_fcfa,
                "created_at": self.created_at.isoformat() if self.created_at else None,
            }

    with app.app_context():
        db.create_all()

#  UTILITAIRES AUTH

def _hash_password(password: str) -> str:
    salt = os.getenv("PW_SALT", "agrocam_salt_v1")
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def _create_token(user_id: str, token_type: str = "access") -> str:
    if not _HAS_JWT:
        return f"dev-token-{user_id}"
    hours = app.config["JWT_EXPIRY_HOURS"] if token_type == "access" else app.config["JWT_REFRESH_DAYS"] * 24
    payload = {
        "sub": user_id,
        "type": token_type,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=hours),
        "jti": str(uuid.uuid4()),
    }
    return pyjwt.encode(payload, app.config["JWT_SECRET"], algorithm="HS256")


def _decode_token(token: str) -> Optional[dict]:
    if not _HAS_JWT:
        if token.startswith("dev-token-"):
            return {"sub": token.replace("dev-token-", ""), "type": "access"}
        return None
    try:
        return pyjwt.decode(token, app.config["JWT_SECRET"], algorithms=["HS256"])
    except pyjwt.ExpiredSignatureError:
        return None
    except Exception:
        return None


def require_auth(f):
    """Décorateur JWT — injecte g.user_id."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "Token manquant", "code": 401}), 401
        token = auth[7:]
        if token in _TOKENS_BLACKLIST:
            return jsonify({"error": "Token révoqué", "code": 401}), 401
        payload = _decode_token(token)
        if not payload or payload.get("type") != "access":
            return jsonify({"error": "Token invalide ou expiré", "code": 401}), 401
        g.user_id = payload["sub"]
        return f(*args, **kwargs)
    return wrapper


def _get_user(user_id: str) -> Optional[dict]:
    if _HAS_SQLALCHEMY:
        u = User.query.get(user_id)
        return u.to_dict() if u else None
    return _USERS_DB.get(user_id)


def _find_user_by_email(email: str) -> Optional[dict]:
    if _HAS_SQLALCHEMY:
        u = User.query.filter_by(email=email.lower()).first()
        return {"id": u.id, "email": u.email, "username": u.username,
                "password_hash": u.password_hash, "lang": u.lang,
                "region": u.region, "is_active": u.is_active} if u else None
    for u in _USERS_DB.values():
        if u["email"] == email.lower():
            return u
    return None


def _find_user_by_username(username: str) -> Optional[dict]:
    """Vérifie si un username est déjà pris (insensible à la casse)."""
    if _HAS_SQLALCHEMY:
        u = User.query.filter(
            db.func.lower(User.username) == username.lower()
        ).first()
        return {"id": u.id, "username": u.username} if u else None
    for u in _USERS_DB.values():
        if u.get("username", "").lower() == username.lower():
            return u
    return None

#  CALCUL POTENTIEL DE GAIN AMÉLIORÉ


# Prix moyens marché Afrique centrale (FCFA/tonne) — mis à jour manuellement
_MARKET_PRICES_FCFA = {
    "Maïs":          120_000,   "Riz":           280_000,
    "Sorgho":         90_000,   "Millet":         85_000,
    "Manioc":         60_000,   "Igname":        200_000,
    "Patate douce":  150_000,   "Arachide":      350_000,
    "Soja":          250_000,   "Haricot":       300_000,
    "Niébé":         280_000,   "Café":        1_500_000,
    "Cacao":       1_200_000,   "Coton":         250_000,
    "Canne à sucre": 25_000,    "Sésame":        450_000,
    "Banane":         80_000,   "Plantain":       75_000,
    "Ananas":         90_000,   "Pastèque":       70_000,
    "Tomate":        150_000,   "Oignon":        200_000,
    "Piment":        400_000,   "Gombo":         300_000,
    "Moringa":       800_000,   "Autre":         150_000,
}

# Coûts de production estimés par hectare (FCFA) — scénario amélioré
_PRODUCTION_COSTS_FCFA = {
    "Maïs":          85_000,    "Riz":           120_000,
    "Sorgho":         60_000,   "Millet":         55_000,
    "Manioc":         70_000,   "Igname":        180_000,
    "Patate douce":  100_000,   "Arachide":       95_000,
    "Soja":           90_000,   "Haricot":        80_000,
    "Niébé":          70_000,   "Café":          200_000,
    "Cacao":         180_000,   "Coton":         150_000,
    "Canne à sucre": 200_000,   "Sésame":         75_000,
    "Banane":        120_000,   "Plantain":      110_000,
    "Ananas":        150_000,   "Pastèque":       90_000,
    "Tomate":        200_000,   "Oignon":        180_000,
    "Piment":        160_000,   "Gombo":         130_000,
    "Moringa":       100_000,   "Autre":         100_000,
}


def compute_gain_analysis(
    crop: str,
    current_yield_t_ha: float,
    optimized_yield_t_ha: float,
    potential_yield_t_ha: float,
    superficie_ha: float,
    irrigation: str = "Pluviale",
    fertilisation: str = "Aucune",
    disease_severity: str = "none",
) -> dict:
    """
    Calcul détaillé du potentiel de gain économique.

    Modèle révisé v1.0 :
      - Gain immédiat (court terme) : optimisation pratiques actuelles
      - Gain potentiel (moyen terme) : atteindre le benchmark régional
      - Gain maximal théorique (long terme) : plafond FAO
      - ROI par scénario
      - Coûts d'amélioration estimés
      - Recommandations priorisées
    """
    price = _MARKET_PRICES_FCFA.get(crop, 150_000)
    cost_per_ha = _PRODUCTION_COSTS_FCFA.get(crop, 100_000)

    #  Production actuelle
    prod_current  = current_yield_t_ha * superficie_ha
    prod_optimal  = optimized_yield_t_ha * superficie_ha
    prod_potential = potential_yield_t_ha * superficie_ha

    rev_current   = prod_current  * price
    cost_current  = cost_per_ha * superficie_ha
    profit_current = rev_current - cost_current

    # ── Scénario 1 : Gain immédiat (optimisation sans investissement majeur)
    # Corriger la maladie + adapter irrigation = gain rapide
    disease_recovery = {
        "high": 0.45, "medium": 0.25, "low": 0.10, "none": 0.0
    }.get(disease_severity, 0.0)

    imm_yield = current_yield_t_ha * (1 + disease_recovery)
    imm_yield = min(imm_yield, optimized_yield_t_ha)
    prod_imm   = imm_yield * superficie_ha
    rev_imm    = prod_imm * price
    # Coût traitement maladie (phytosanitaires) + main d'œuvre
    cost_disease_treat = superficie_ha * {
        "high": 45_000, "medium": 25_000, "low": 10_000, "none": 0
    }.get(disease_severity, 0)
    profit_imm = rev_imm - cost_current - cost_disease_treat
    gain_imm   = profit_imm - profit_current
    roi_imm    = (gain_imm / cost_disease_treat * 100) if cost_disease_treat > 0 else float("inf")

    #  Scénario 2 : Gain optimisé (amélioration irrigation + fertilisation)
    irr_cost_ha = {
        "Pluviale": 0, "Gravitaire": 30_000, "Aspersion": 80_000,
        "Goutte à goutte": 150_000, "Submersion": 40_000,
    }.get(irrigation, 0)
    fer_cost_ha = {
        "Aucune": 0, "Organique": 35_000, "Biologique": 45_000,
        "Minérale (NPK)": 55_000, "Mixte": 70_000,
    }.get(fertilisation, 0)

    rev_opt    = prod_optimal * price
    cost_opt   = (cost_per_ha + irr_cost_ha + fer_cost_ha) * superficie_ha
    profit_opt = rev_opt - cost_opt
    gain_opt   = profit_opt - profit_current
    invest_opt = (irr_cost_ha + fer_cost_ha) * superficie_ha
    roi_opt    = (gain_opt / invest_opt * 100) if invest_opt > 0 else float("inf")

    # Scénario 3 : Gain potentiel maximal (long terme)
    # Investissement structurel : irrigation permanente + sol + conseil
    invest_max = superficie_ha * 250_000
    rev_max    = prod_potential * price
    cost_max   = (cost_per_ha * 1.3 + irr_cost_ha + fer_cost_ha) * superficie_ha
    profit_max = rev_max - cost_max
    gain_max   = profit_max - profit_current
    roi_max    = (gain_max / invest_max * 100) if invest_max > 0 else float("inf")

    # Score de rentabilité (0-100)
    # Basé sur la marge brute relative vs potentiel sectoriel
    max_possible_profit = prod_potential * price - cost_per_ha * superficie_ha
    profitability_score = 0
    if max_possible_profit > 0:
        profitability_score = min(100, round((profit_current / max_possible_profit) * 100))

    # Facteurs limitants priorisés
    limiting_factors = []
    if disease_severity in ("high", "medium"):
        limiting_factors.append({
            "factor": "maladie" if disease_severity == "high" else "stress_sanitaire",
            "impact_pct": round(disease_recovery * 100, 1),
            "priority": 1,
            "action": "Traitement phytosanitaire urgent" if disease_severity == "high" else "Surveillance et traitement préventif",
        })
    gap_to_optimal = optimized_yield_t_ha - current_yield_t_ha
    if gap_to_optimal > 0.3:
        limiting_factors.append({
            "factor": "pratiques_culturales",
            "impact_pct": round((gap_to_optimal / optimized_yield_t_ha) * 100, 1),
            "priority": 2,
            "action": f"Optimiser irrigation ({irrigation}) et fertilisation ({fertilisation})",
        })
    gap_to_potential = potential_yield_t_ha - optimized_yield_t_ha
    if gap_to_potential > 0.5:
        limiting_factors.append({
            "factor": "potentiel_agronomique",
            "impact_pct": round((gap_to_potential / potential_yield_t_ha) * 100, 1),
            "priority": 3,
            "action": "Amélioration structurelle du sol et accès intrants de qualité",
        })

    return {
        "currency": "FCFA",
        "superficie_ha": round(superficie_ha, 2),
        "price_per_ton_fcfa": price,
        "current_situation": {
            "yield_t_ha": round(current_yield_t_ha, 3),
            "total_production_t": round(prod_current, 2),
            "revenue_fcfa": round(rev_current),
            "cost_fcfa": round(cost_current),
            "profit_fcfa": round(profit_current),
            "profitability_score": profitability_score,
        },
        "scenario_immediate": {
            "label": "Court terme (0-3 mois)",
            "action": "Traitement maladie + ajustements rapides",
            "yield_t_ha": round(imm_yield, 3),
            "gain_revenue_fcfa": round(rev_imm - rev_current),
            "gain_profit_fcfa": round(gain_imm),
            "investment_fcfa": round(cost_disease_treat),
            "roi_pct": round(min(roi_imm, 9999), 1) if not math.isinf(roi_imm) else None,
            "feasibility": "Élevée",
        },
        "scenario_optimized": {
            "label": "Moyen terme (3-12 mois)",
            "action": f"Optimisation irrigation & fertilisation → {round(optimized_yield_t_ha,2)} T/ha",
            "yield_t_ha": round(optimized_yield_t_ha, 3),
            "gain_revenue_fcfa": round(rev_opt - rev_current),
            "gain_profit_fcfa": round(gain_opt),
            "investment_fcfa": round(invest_opt),
            "roi_pct": round(min(roi_opt, 9999), 1) if not math.isinf(roi_opt) else None,
            "feasibility": "Moyenne",
        },
        "scenario_maximum": {
            "label": "Long terme (1-3 ans)",
            "action": f"Benchmark potentiel FAO → {round(potential_yield_t_ha,2)} T/ha",
            "yield_t_ha": round(potential_yield_t_ha, 3),
            "gain_revenue_fcfa": round(rev_max - rev_current),
            "gain_profit_fcfa": round(gain_max),
            "investment_fcfa": round(invest_max),
            "roi_pct": round(min(roi_max, 9999), 1) if not math.isinf(roi_max) else None,
            "feasibility": "Nécessite accompagnement",
        },
        "limiting_factors": limiting_factors,
        "recommendations": _build_recommendations(
            disease_severity, limiting_factors, profit_current, gain_opt
        ),
    }


def _build_recommendations(disease_sev, limiting_factors, profit_current, gain_opt):
    recs = []
    if disease_sev in ("high", "medium"):
        recs.append({
            "priority": 1,
            "type": "urgent",
            "message": "🚨 Traiter la maladie en priorité — elle est le principal frein au rendement.",
        })
    if profit_current < 0:
        recs.append({
            "priority": 2,
            "type": "critical",
            "message": "⚠️ Exploitation non rentable actuellement — réviser les coûts ou diversifier.",
        })
    if gain_opt > 100_000:
        recs.append({
            "priority": 3,
            "type": "opportunity",
            "message": f"💡 Potentiel d'amélioration significatif (+{round(gain_opt/1000)}k FCFA/saison) avec optimisation des intrants.",
        })
    recs.append({
        "priority": 4,
        "type": "long_term",
        "message": "📊 Enregistrer chaque analyse pour suivre votre progression sur la plateforme.",
    })
    return recs

#  HELPERS RÉPONSES

def _ok(data: dict, status: int = 200):
    return jsonify({"status": "success", "data": data}), status


def _err(message: str, status: int = 400, code: str = "ERROR"):
    return jsonify({"status": "error", "error": {"message": message, "code": code}}), status

#  ROUTES — SANTÉ

@app.route("/api/v1/health", methods=["GET"])
def health():
    return _ok({
        "api": app.config["APP_NAME"],
        "version": app.config["API_VERSION"],
        "modules": {
            "yield_predictor": _HAS_YIELD,
            "pest_detection": _HAS_PEST,
            "validators": _HAS_VALIDATORS,
            "database": _HAS_SQLALCHEMY,
            "auth_jwt": _HAS_JWT,
        },
        "timestamp": datetime.utcnow().isoformat(),
    })

#  ROUTES — AUTHENTIFICATION

@app.route("/api/v1/auth/register", methods=["POST"])
def register():
    body = request.get_json(force=True) or {}
    email    = str(body.get("email", "")).strip().lower()
    username = str(body.get("username", "")).strip()
    password = str(body.get("password", ""))
    lang     = str(body.get("lang", "fr"))
    region   = str(body.get("region", ""))
    phone    = str(body.get("phone", ""))
    farm_ha  = float(body.get("farm_ha", 0.0))

    if not email or "@" not in email:
        return _err("Email invalide", 422)
    if len(password) < 6:
        return _err("Mot de passe trop court (min 6 caractères)", 422)
    if len(username) < 2:
        return _err("Nom d'utilisateur trop court", 422)
    if lang not in ("fr", "en"):
        lang = "fr"

    if _find_user_by_email(email):
        return _err("Email déjà utilisé", 409, "EMAIL_EXISTS")

    #  Vérification unicité du username
    if _find_user_by_username(username):
        return _err("Nom d'utilisateur déjà pris, choisissez-en un autre", 409, "USERNAME_EXISTS")

    pw_hash = _hash_password(password)
    uid = str(uuid.uuid4())

    if _HAS_SQLALCHEMY:
        user = User(id=uid, email=email, username=username,
                    password_hash=pw_hash, lang=lang, region=region,
                    phone=phone, farm_ha=farm_ha)
        db.session.add(user)
        db.session.commit()
    else:
        _USERS_DB[uid] = {
            "id": uid, "email": email, "username": username,
            "password_hash": pw_hash, "lang": lang, "region": region,
            "phone": phone, "farm_ha": farm_ha, "is_active": True,
            "created_at": datetime.utcnow().isoformat(),
        }
        _ANALYSES_DB[uid] = []

    access  = _create_token(uid, "access")
    refresh = _create_token(uid, "refresh")

    #Feedback email si on atteint un multiple de FEEDBACK_EVERY
    try:
        count = (User.query.filter_by(is_active=True).count()
                 if _HAS_SQLALCHEMY else len(_USERS_DB))
        if count > 0 and count % FEEDBACK_EVERY == 0:
            _send_feedback(count, {"email": email, "username": username,
                                   "region": region, "lang": lang})
    except Exception:
        pass

    return _ok({
        "user": {"id": uid, "email": email, "username": username, "lang": lang},
        "access_token": access,
        "refresh_token": refresh,
    }, 201)


@app.route("/api/v1/auth/login", methods=["POST"])
def login():
    body     = request.get_json(force=True) or {}
    email    = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    user = _find_user_by_email(email)
    if not user:
        return _err("Email ou mot de passe incorrect", 401, "INVALID_CREDENTIALS")
    if not user.get("is_active", True):
        return _err("Compte désactivé", 403, "ACCOUNT_DISABLED")
    if user["password_hash"] != _hash_password(password):
        return _err("Email ou mot de passe incorrect", 401, "INVALID_CREDENTIALS")

    if _HAS_SQLALCHEMY:
        u = User.query.get(user["id"])
        if u:
            u.last_login = datetime.utcnow()
            db.session.commit()

    access  = _create_token(user["id"], "access")
    refresh = _create_token(user["id"], "refresh")
    return _ok({
        "user": {"id": user["id"], "email": user["email"],
                 "username": user["username"], "lang": user.get("lang", "fr")},
        "access_token": access,
        "refresh_token": refresh,
    })


@app.route("/api/v1/auth/refresh", methods=["POST"])
def refresh_token():
    body  = request.get_json(force=True) or {}
    token = body.get("refresh_token", "")
    if not token:
        return _err("refresh_token manquant", 400)
    payload = _decode_token(token)
    if not payload or payload.get("type") != "refresh":
        return _err("Refresh token invalide ou expiré", 401)
    new_access = _create_token(payload["sub"], "access")
    return _ok({"access_token": new_access})



@app.route("/api/v1/auth/forgot-password", methods=["POST"])
def forgot_password():
    """
    Envoie un email de réinitialisation de mot de passe.
    Répond toujours avec succès pour ne pas divulguer les emails enregistrés.
    """
    body  = request.get_json(force=True) or {}
    email = str(body.get("email", "")).strip().lower()

    if not email or "@" not in email:
        return _err("Email invalide", 422)

    user = _find_user_by_email(email)

    if user:
        # Générer un token temporaire (valable 1h)
        import secrets as _sec
        reset_token = _sec.token_urlsafe(32)
        reset_expiry = (datetime.utcnow() + timedelta(hours=1)).isoformat()

        # Stocker le token (en mémoire ou BDD)
        if _HAS_SQLALCHEMY:
            u = User.query.get(user["id"])
            if u:
                # Utiliser les champs existants pour stocker le token
                u.phone = f"RESET:{reset_token}:{reset_expiry}"
                db.session.commit()
        else:
            if user["id"] in _USERS_DB:
                _USERS_DB[user["id"]]["reset_token"] = reset_token
                _USERS_DB[user["id"]]["reset_expiry"] = reset_expiry

        # Envoyer l'email en arrière-plan
        def _send_reset():
            try:
                smtp_user = os.getenv("SMTP_USER", "")
                smtp_pass = os.getenv("SMTP_PASS", "")
                smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
                smtp_port = int(os.getenv("SMTP_PORT", "587"))
                if not smtp_user or not smtp_pass:
                    return

                username = user.get("username", "Utilisateur")
                reset_link = f"http://localhost:5000/reset-password?token={reset_token}"

                html = f"""
<div style="font-family:Segoe UI,Arial,sans-serif;max-width:520px;
     background:#F9FBF9;border-radius:16px;border:1px solid #C8E6C9;overflow:hidden;">
  <div style="background:linear-gradient(135deg,#1B5E20,#4CAF50);padding:28px 32px;">
    <h2 style="margin:0;color:#fff;font-size:22px;">🌿 AgroCam IA</h2>
    <p style="margin:4px 0 0;color:#C8E6C9;font-size:13px;">Réinitialisation de mot de passe</p>
  </div>
  <div style="padding:28px 32px;">
    <p style="color:#1A2E1A;font-size:15px;">Bonjour <strong>{username}</strong>,</p>
    <p style="color:#2E5E2E;font-size:14px;line-height:1.6;">
      Vous avez demandé la réinitialisation de votre mot de passe AgroCam IA.<br>
      Ce lien est valable pendant <strong>1 heure</strong>.
    </p>
    <div style="text-align:center;margin:24px 0;">
      <a href="{reset_link}" style="background:#4CAF50;color:white;padding:14px 32px;
         border-radius:10px;text-decoration:none;font-weight:bold;font-size:15px;">
        Réinitialiser mon mot de passe
      </a>
    </div>
    <p style="color:#888;font-size:12px;">
      Si vous n'avez pas fait cette demande, ignorez cet email.
    </p>
  </div>
  <div style="background:#F0F4F0;padding:14px 32px;text-align:center;">
    <p style="color:#4CAF50;font-size:11px;margin:0;">AgroCam IA · Agriculture intelligente · Cameroun</p>
  </div>
</div>"""

                from email.mime.multipart import MIMEMultipart as _MP
                from email.mime.text import MIMEText as _MT
                import smtplib as _smtp
                msg = _MP("alternative")
                msg["Subject"] = "[AgroCam IA] Réinitialisation de votre mot de passe"
                msg["From"]    = smtp_user
                msg["To"]      = email
                msg.attach(_MT(html, "html", "utf-8"))
                with _smtp.SMTP(smtp_host, smtp_port, timeout=10) as s:
                    s.ehlo(); s.starttls(); s.ehlo()
                    s.login(smtp_user, smtp_pass)
                    s.sendmail(smtp_user, email, msg.as_string())
            except Exception:
                pass

        threading.Thread(target=_send_reset, daemon=True).start()

    # Toujours retourner succès (sécurité)
    return _ok({"message": "Si cet email est enregistré, un lien de réinitialisation a été envoyé."})


@app.route("/api/v1/auth/reset-password", methods=["POST"])
def reset_password():
    """Valide le token et change le mot de passe."""
    body      = request.get_json(force=True) or {}
    token     = str(body.get("token", "")).strip()
    new_pass  = str(body.get("password", ""))

    if not token or len(new_pass) < 6:
        return _err("Token ou mot de passe invalide", 422)

    # Chercher l'utilisateur par token
    found_user = None
    if _HAS_SQLALCHEMY:
        users = User.query.all()
        for u in users:
            if u.phone and u.phone.startswith(f"RESET:{token}:"):
                parts = u.phone.split(":")
                if len(parts) == 3:
                    try:
                        expiry = datetime.fromisoformat(parts[2])
                        if datetime.utcnow() <= expiry:
                            found_user = u
                    except Exception:
                        pass
                break
        if found_user:
            found_user.password_hash = _hash_password(new_pass)
            found_user.phone = ""
            db.session.commit()
            return _ok({"message": "Mot de passe réinitialisé avec succès."})
    else:
        for uid, u in _USERS_DB.items():
            if u.get("reset_token") == token:
                try:
                    expiry = datetime.fromisoformat(u.get("reset_expiry", ""))
                    if datetime.utcnow() <= expiry:
                        _USERS_DB[uid]["password_hash"] = _hash_password(new_pass)
                        _USERS_DB[uid].pop("reset_token", None)
                        _USERS_DB[uid].pop("reset_expiry", None)
                        return _ok({"message": "Mot de passe réinitialisé avec succès."})
                except Exception:
                    pass

    return _err("Token invalide ou expiré", 400)

@app.route("/api/v1/auth/logout", methods=["POST"])
@require_auth
def logout():
    auth  = request.headers.get("Authorization", "")
    token = auth[7:] if auth.startswith("Bearer ") else ""
    if token:
        _TOKENS_BLACKLIST.add(token)
    return _ok({"message": "Déconnecté avec succès"})

#  ROUTES — PROFIL UTILISATEUR

@app.route("/api/v1/user/profile", methods=["GET"])
@require_auth
def get_profile():
    user = _get_user(g.user_id)
    if not user:
        return _err("Utilisateur introuvable", 404)
    return _ok({"user": user})


@app.route("/api/v1/user/profile", methods=["PUT"])
@require_auth
def update_profile():
    body = request.get_json(force=True) or {}
    allowed = ("username", "lang", "region", "phone", "farm_ha")

    if _HAS_SQLALCHEMY:
        u = User.query.get(g.user_id)
        if not u:
            return _err("Utilisateur introuvable", 404)
        for field in allowed:
            if field in body:
                setattr(u, field, body[field])
        db.session.commit()
        return _ok({"user": u.to_dict()})
    else:
        if g.user_id not in _USERS_DB:
            return _err("Utilisateur introuvable", 404)
        for field in allowed:
            if field in body:
                _USERS_DB[g.user_id][field] = body[field]
        return _ok({"user": _USERS_DB[g.user_id]})


@app.route("/api/v1/user/stats", methods=["GET"])
@require_auth
def get_user_stats():
    """Statistiques agrégées de l'utilisateur (historique)."""
    if _HAS_SQLALCHEMY:
        analyses = Analysis.query.filter_by(user_id=g.user_id).all()
        data = [a.to_dict() for a in analyses]
    else:
        data = _ANALYSES_DB.get(g.user_id, [])

    if not data:
        return _ok({"total_analyses": 0, "message": "Aucune analyse enregistrée"})

    # Agrégations
    crops       = {}
    total_gain  = 0.0
    total_score = 0.0
    types       = {}
    monthly     = {}

    for a in data:
        crops[a["crop"]]         = crops.get(a["crop"], 0) + 1
        types[a["type"]]         = types.get(a["type"], 0) + 1
        total_gain  += float(a.get("gain_fcfa", 0))
        total_score += float(a.get("score_agro", 0))
        month_key = (a.get("created_at", "")[:7] or "unknown")
        monthly[month_key] = monthly.get(month_key, 0) + 1

    avg_score = round(total_score / len(data), 1) if data else 0

    # Meilleure culture (par fréquence)
    best_crop = max(crops, key=crops.get) if crops else None

    return _ok({
        "total_analyses": len(data),
        "average_score_agro": avg_score,
        "total_gain_potential_fcfa": round(total_gain),
        "crops_analysed": crops,
        "analyses_by_type": types,
        "monthly_activity": dict(sorted(monthly.items())),
        "top_crop": best_crop,
    })

#  ROUTES — ANALYSES HISTORIQUES


@app.route("/api/v1/history", methods=["POST"])
@require_auth
def save_analysis():
    """Enregistre une analyse depuis le client PC ou mobile."""
    body = request.get_json(force=True) or {}
    ana_type    = str(body.get("type", "disease"))
    crop        = str(body.get("crop", ""))
    location    = str(body.get("location", ""))
    score_agro  = float(body.get("score_agro", 0) or 0)
    gain_fcfa   = float(body.get("gain_fcfa", 0) or 0)
    result_data = body.get("result", {})

    uid = str(uuid.uuid4())
    now = datetime.utcnow()

    if _HAS_SQLALCHEMY:
        a = Analysis(
            id=uid, user_id=g.user_id,
            type=ana_type, crop=crop, location=location,
            score_agro=score_agro, gain_fcfa=gain_fcfa,
            result_json=json.dumps(result_data, ensure_ascii=False, default=str),
            created_at=now,
        )
        db.session.add(a)
        db.session.commit()
    else:
        if g.user_id not in _ANALYSES_DB:
            _ANALYSES_DB[g.user_id] = []
        _ANALYSES_DB[g.user_id].append({
            "id": uid, "user_id": g.user_id,
            "type": ana_type, "crop": crop, "location": location,
            "score_agro": score_agro, "gain_fcfa": gain_fcfa,
            "result": result_data,
            "created_at": now.isoformat(),
        })

    return _ok({"id": uid, "message": "Analyse enregistrée"}, 201)


@app.route("/api/v1/history", methods=["GET"])
@require_auth
def get_history():
    page     = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 20))
    crop     = request.args.get("crop")
    ana_type = request.args.get("type")   # yield | disease | pest

    if _HAS_SQLALCHEMY:
        q = Analysis.query.filter_by(user_id=g.user_id)
        if crop:     q = q.filter_by(crop=crop)
        if ana_type: q = q.filter_by(type=ana_type)
        q = q.order_by(Analysis.created_at.desc())
        total  = q.count()
        items  = q.offset((page - 1) * per_page).limit(per_page).all()
        data   = [a.to_dict() for a in items]
    else:
        raw = _ANALYSES_DB.get(g.user_id, [])
        if crop:     raw = [a for a in raw if a.get("crop") == crop]
        if ana_type: raw = [a for a in raw if a.get("type") == ana_type]
        raw.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        total = len(raw)
        data  = raw[(page - 1) * per_page : page * per_page]

    return _ok({
        "analyses": data,
        "pagination": {
            "page": page, "per_page": per_page,
            "total": total, "pages": math.ceil(total / per_page) if per_page else 1,
        },
    })


@app.route("/api/v1/history/<analysis_id>", methods=["GET"])
@require_auth
def get_analysis(analysis_id):
    if _HAS_SQLALCHEMY:
        a = Analysis.query.filter_by(id=analysis_id, user_id=g.user_id).first()
        if not a:
            return _err("Analyse introuvable", 404)
        return _ok({"analysis": a.to_dict()})
    else:
        for a in _ANALYSES_DB.get(g.user_id, []):
            if a.get("id") == analysis_id:
                return _ok({"analysis": a})
        return _err("Analyse introuvable", 404)


@app.route("/api/v1/history/<analysis_id>", methods=["DELETE"])
@require_auth
def delete_analysis(analysis_id):
    if _HAS_SQLALCHEMY:
        a = Analysis.query.filter_by(id=analysis_id, user_id=g.user_id).first()
        if not a:
            return _err("Analyse introuvable", 404)
        db.session.delete(a)
        db.session.commit()
    else:
        lst = _ANALYSES_DB.get(g.user_id, [])
        before = len(lst)
        _ANALYSES_DB[g.user_id] = [a for a in lst if a.get("id") != analysis_id]
        if len(_ANALYSES_DB[g.user_id]) == before:
            return _err("Analyse introuvable", 404)
    return _ok({"message": "Analyse supprimée"})

#  ROUTES — PRÉDICTION RENDEMENT


@app.route("/api/v1/predict/yield", methods=["POST"])
@require_auth
def predict_yield():
    """
   Facteurs des predictions
    """
    body = request.get_json(force=True) or {}

    crop       = str(body.get("crop", "Maïs"))
    severity   = str(body.get("disease_severity", "none"))
    soil       = str(body.get("soil_type", "Limoneux"))
    ph         = float(body.get("ph", 6.5))
    irrigation = str(body.get("irrigation", "Pluviale"))
    fertilisation = str(body.get("fertilisation", "Aucune"))
    superficie = float(body.get("superficie", 1.0))
    location   = str(body.get("location", ""))
    weather    = body.get("weather", {}) or {}
    stade      = str(body.get("stade", ""))
    save_flag  = bool(body.get("save", True))

    # Validation
    if _HAS_VALIDATORS:
        ok, err = Validators.validate_superficie(str(superficie))
        if not ok:
            return _err(err, 422)
        ok, err = Validators.validate_ph(ph)
        if not ok:
            return _err(err, 422)

    if not _HAS_YIELD:
        return _err("Module yield_prediction non disponible", 503)

    try:
        result = YieldPredictor.predict(
            crop=crop, disease_severity=severity, soil_type=soil,
            weather=weather, ph_value=ph, irrigation=irrigation,
            fertilisation=fertilisation, superficie=superficie,
            stade=stade, localisation=location,
        )
    except Exception as e:
        return _err(f"Erreur de prédiction : {str(e)}", 500)

    #Calcul gain potentiel amélioré
    gain_analysis = compute_gain_analysis(
        crop=crop,
        current_yield_t_ha=result.get("current_yield_tons_per_ha", 0),
        optimized_yield_t_ha=result.get("optimized_yield_tons_per_ha", 0),
        potential_yield_t_ha=result.get("potential_yield_fao", 0),
        superficie_ha=superficie,
        irrigation=irrigation,
        fertilisation=fertilisation,
        disease_severity=severity,
    )

    result["gain_analysis"] = gain_analysis

    # Sauvegarde historique
    if save_flag:
        analysis_id = str(uuid.uuid4())
        gain_fcfa   = gain_analysis["scenario_optimized"]["gain_profit_fcfa"]

        if _HAS_SQLALCHEMY:
            a = Analysis(
                id=analysis_id, user_id=g.user_id, type="yield",
                crop=crop, location=location, superficie=superficie,
                inputs_json=json.dumps(body, ensure_ascii=False),
                result_json=json.dumps(result, ensure_ascii=False, default=str),
                score_agro=result.get("score_agro", 0),
                gain_fcfa=gain_fcfa,
            )
            db.session.add(a)
            db.session.commit()
            result["analysis_id"] = analysis_id
        else:
            record = {
                "id": analysis_id, "user_id": g.user_id,
                "type": "yield", "crop": crop, "location": location,
                "superficie": superficie,
                "inputs": body, "result": result,
                "score_agro": result.get("score_agro", 0),
                "gain_fcfa": gain_fcfa,
                "created_at": datetime.utcnow().isoformat(),
            }
            if g.user_id not in _ANALYSES_DB:
                _ANALYSES_DB[g.user_id] = []
            _ANALYSES_DB[g.user_id].insert(0, record)
            result["analysis_id"] = analysis_id

    return _ok({"prediction": result})

#  ROUTES — RAVAGEURS & MALADIES

@app.route("/api/v1/predict/pests", methods=["GET"])
@require_auth
def get_pests():
    """Récupère la liste des ravageurs pour une culture."""
    crop = request.args.get("crop", "Maïs")
    if not _HAS_PEST:
        return _err("Module pest_detection non disponible", 503)
    try:
        pests   = get_pests_for_crop(crop)
        context = build_pest_prompt_context(crop)
        return _ok({"crop": crop, "pests": pests, "context_summary": context[:500]})
    except Exception as e:
        return _err(str(e), 500)


@app.route("/api/v1/predict/disease", methods=["POST"])
@require_auth
def log_disease():
    """
    Enregistre un résultat de détection maladie (renvoyé par l'app Android)

    """
    body       = request.get_json(force=True) or {}
    crop       = str(body.get("crop", ""))
    disease    = str(body.get("disease", ""))
    confidence = float(body.get("confidence", 0))
    severity   = str(body.get("severity", "unknown"))
    location   = str(body.get("location", ""))
    superficie = float(body.get("superficie", 1.0))
    save_flag  = bool(body.get("save", True))

    if not crop or not disease:
        return _err("crop et disease sont requis", 422)

    # Construire résultat enrichi
    result = {
        "crop": crop, "disease": disease, "confidence": confidence,
        "severity": severity, "location": location,
        "timestamp": datetime.utcnow().isoformat(),
    }

    # Impact économique estimé de la maladie
    if _HAS_YIELD:
        base_yield = YieldPredictor.BASE.get(crop, 3.0)
        disease_factor = YieldPredictor.DISEASE_FACTOR.get(severity, 0.85)
        price = _MARKET_PRICES_FCFA.get(crop, 150_000)
        loss_t_ha = base_yield * (1 - disease_factor)
        result["estimated_loss"] = {
            "yield_loss_t_ha": round(loss_t_ha, 3),
            "total_loss_t": round(loss_t_ha * superficie, 3),
            "economic_loss_fcfa": round(loss_t_ha * superficie * price),
        }

    if save_flag:
        analysis_id = str(uuid.uuid4())
        gain_fcfa   = -result.get("estimated_loss", {}).get("economic_loss_fcfa", 0)

        if _HAS_SQLALCHEMY:
            a = Analysis(
                id=analysis_id, user_id=g.user_id, type="disease",
                crop=crop, location=location, superficie=superficie,
                inputs_json=json.dumps(body, ensure_ascii=False),
                result_json=json.dumps(result, ensure_ascii=False, default=str),
                score_agro=round(confidence * 100, 1),
                gain_fcfa=gain_fcfa,
            )
            db.session.add(a)
            db.session.commit()
        else:
            record = {
                "id": analysis_id, "user_id": g.user_id,
                "type": "disease", "crop": crop, "location": location,
                "superficie": superficie, "inputs": body, "result": result,
                "score_agro": round(confidence * 100, 1),
                "gain_fcfa": gain_fcfa,
                "created_at": datetime.utcnow().isoformat(),
            }
            if g.user_id not in _ANALYSES_DB:
                _ANALYSES_DB[g.user_id] = []
            _ANALYSES_DB[g.user_id].insert(0, record)

        result["analysis_id"] = analysis_id

    return _ok({"result": result})

#  ROUTES — PRIX MARCHÉ
@app.route("/api/v1/market/prices", methods=["GET"])
@require_auth
def get_market_prices():
    crop = request.args.get("crop")
    if crop:
        price = _MARKET_PRICES_FCFA.get(crop)
        if not price:
            return _err(f"Culture '{crop}' introuvable", 404)
        return _ok({
            "crop": crop,
            "price_fcfa_per_ton": price,
            "cost_fcfa_per_ha": _PRODUCTION_COSTS_FCFA.get(crop, 100_000),
        })
    return _ok({
        "prices": {
            k: {"price_fcfa_per_ton": v, "cost_fcfa_per_ha": _PRODUCTION_COSTS_FCFA.get(k, 100_000)}
            for k, v in _MARKET_PRICES_FCFA.items()
        },
        "currency": "FCFA",
        "note": "Prix indicatifs marché Afrique centrale — à jour manuellement",
    })

#  ROUTE — SYNCHRONISATION ANDROID (batch sync)

@app.route("/api/v1/sync", methods=["POST"])
@require_auth
def sync_android():
    """
    Synchronisation bidirectionnelle Android ↔ API.
    Reçoit les analyses en attente de l'appareil Android (offline),
    les enregistre, et renvoie les analyses manquantes côté serveur.
    """
    body          = request.get_json(force=True) or {}
    last_sync     = body.get("last_sync_at")
    pending       = body.get("pending_analyses", [])
    saved_ids     = []
    failed_ids    = []

    # Enregistrer les analyses en attente
    for item in pending:
        try:
            ana_id = item.get("id") or str(uuid.uuid4())
            if _HAS_SQLALCHEMY:
                existing = Analysis.query.filter_by(id=ana_id).first()
                if not existing:
                    a = Analysis(
                        id=ana_id, user_id=g.user_id,
                        type=item.get("type", "yield"),
                        crop=item.get("crop", "Autre"),
                        location=item.get("location", ""),
                        superficie=float(item.get("superficie", 1.0)),
                        inputs_json=json.dumps(item.get("inputs", {})),
                        result_json=json.dumps(item.get("result", {})),
                        score_agro=float(item.get("score_agro", 0)),
                        gain_fcfa=float(item.get("gain_fcfa", 0)),
                    )
                    db.session.add(a)
                saved_ids.append(ana_id)
            else:
                lst = _ANALYSES_DB.setdefault(g.user_id, [])
                if not any(a.get("id") == ana_id for a in lst):
                    lst.insert(0, {"id": ana_id, "user_id": g.user_id, **item,
                                   "created_at": item.get("created_at", datetime.utcnow().isoformat())})
                saved_ids.append(ana_id)
        except Exception as e:
            failed_ids.append({"id": item.get("id"), "error": str(e)})

    if _HAS_SQLALCHEMY:
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return _err(f"Erreur sync DB : {str(e)}", 500)

    # Renvoyer les analyses depuis last_sync
    new_analyses = []
    if last_sync:
        if _HAS_SQLALCHEMY:
            try:
                dt = datetime.fromisoformat(last_sync)
                new_q = Analysis.query.filter(
                    Analysis.user_id == g.user_id,
                    Analysis.created_at > dt
                ).order_by(Analysis.created_at.desc()).limit(100).all()
                new_analyses = [a.to_dict() for a in new_q]
            except Exception:
                pass
        else:
            try:
                dt_str = last_sync
                new_analyses = [
                    a for a in _ANALYSES_DB.get(g.user_id, [])
                    if a.get("created_at", "") > dt_str
                ][:100]
            except Exception:
                pass

    return _ok({
        "synced_at": datetime.utcnow().isoformat(),
        "saved_count": len(saved_ids),
        "failed_count": len(failed_ids),
        "saved_ids": saved_ids,
        "failed": failed_ids,
        "server_updates": new_analyses,
    })

#  GESTIONNAIRE D'ERREURS GLOBAL


#  ADMIN : user count (pour feedback)
@app.route("/api/v1/admin/user-count", methods=["GET"])
def user_count():
    try:
        if _HAS_SQLALCHEMY:
            count = User.query.filter_by(is_active=True).count()
        else:
            count = len(_USERS_DB)
        return _ok({"count": count})
    except Exception:
        return _ok({"count": 0})


# FEEDBACK EMAIL
FEEDBACK_TO    = os.getenv("FEEDBACK_TO",    "babgaiv95@gmail.com")
FEEDBACK_EVERY = int(os.getenv("FEEDBACK_EVERY", "10"))

def _send_feedback(user_count_val: int, new_user: dict):
    """Envoie email de feedback tous les FEEDBACK_EVERY inscrits."""
    def _do():
        now      = datetime.utcnow().strftime("%d/%m/%Y %H:%M UTC")
        username = new_user.get("username", "—")
        email    = new_user.get("email",    "—")
        region   = new_user.get("region",   "—")
        lang     = new_user.get("lang",     "fr").upper()
        subject  = f"[AgroCam IA] 🎉 {user_count_val} utilisateurs inscrits !"
        html = f"""
<div style="font-family:Arial,sans-serif;max-width:500px;background:#0B1A0B;
     color:#E8F5E9;border-radius:14px;overflow:hidden;border:1px solid #2E5E2E;">
  <div style="background:linear-gradient(135deg,#1B5E20,#4CAF50);padding:24px 28px;">
    <h2 style="color:#fff;margin:0;">🌿 AgroCam IA</h2>
    <p style="color:#C8E6C9;margin:4px 0 0;font-size:13px;">Rapport · {now}</p>
  </div>
  <div style="padding:24px 28px;">
    <h3 style="color:#66BB6A;">🎉 {user_count_val} inscrits !</h3>
    <table style="font-size:13px;color:#C8E6C9;width:100%;">
      <tr><td style="padding:3px 0;width:120px;"><strong>👤 Nom</strong></td><td>{username}</td></tr>
      <tr><td style="padding:3px 0;"><strong>📧 Email</strong></td><td>{email}</td></tr>
      <tr><td style="padding:3px 0;"><strong>📍 Région</strong></td><td>{region}</td></tr>
      <tr><td style="padding:3px 0;"><strong>🌐 Langue</strong></td><td>{lang}</td></tr>
    </table>
    <p style="color:#66BB6A;margin-top:16px;font-size:13px;">
      Prochain rapport : {user_count_val + FEEDBACK_EVERY} inscrits
    </p>
  </div>
</div>"""
        # Log local
        try:
            with open("feedback_log.txt", "a", encoding="utf-8") as f:
                f.write(f"[{now}] #{user_count_val} {username} <{email}> {region} {lang}\n")
        except Exception:
            pass
        # SMTP
        smtp_user = os.getenv("SMTP_USER", "")
        smtp_pass = os.getenv("SMTP_PASS", "")
        if smtp_user and smtp_pass:
            try:
                msg = MIMEMultipart("alternative")
                msg["Subject"] = subject
                msg["From"]    = smtp_user
                msg["To"]      = FEEDBACK_TO
                msg.attach(MIMEText(html, "html", "utf-8"))
                with smtplib.SMTP(os.getenv("SMTP_HOST","smtp.gmail.com"),
                                  int(os.getenv("SMTP_PORT","587")),
                                  timeout=10) as s:
                    s.ehlo(); s.starttls(); s.ehlo()
                    s.login(smtp_user, smtp_pass)
                    s.sendmail(smtp_user, FEEDBACK_TO, msg.as_string())
            except Exception:
                pass
    threading.Thread(target=_do, daemon=True).start()


@app.errorhandler(404)
def not_found(e):
    return _err("Route introuvable", 404, "NOT_FOUND")

@app.errorhandler(405)
def method_not_allowed(e):
    return _err("Méthode non autorisée", 405, "METHOD_NOT_ALLOWED")

@app.errorhandler(500)
def internal_error(e):
    return _err("Erreur interne du serveur", 500, "INTERNAL_ERROR")

#  POINT D'ENTRÉE

if __name__ == "__main__":
    port  = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"\n🌱 AgroCam IA API v{app.config['API_VERSION']} — http://0.0.0.0:{port}")
    print(f"   SQLAlchemy : {'✅' if _HAS_SQLALCHEMY else '❌ mode mémoire'}")
    print(f"   JWT        : {'✅' if _HAS_JWT else '❌ mode dev'}")
    print(f"   YieldPredictor : {'✅' if _HAS_YIELD else '❌'}")
    print(f"   Debug      : {debug}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
