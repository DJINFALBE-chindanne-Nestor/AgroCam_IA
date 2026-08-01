"""
yield_prediction.py — Prédiction de rendement agronomique v5.5
Correctifs v5.5 :
  - Calcul potentiel FAO borné : ci_high <= potential_fao (BUG FIX)
  - gain_potential_fcfa : calcul multicouche (immédiat / optimisé / max)
  - _weather_factor : normalisation rain_1h × 24 mm/jour
  - score_agro : toujours dans [0, 100]
  - _stage_factor : pénalités maladie par stade
  - loss_due_to_irrigation : nul quand facteur >= 1
  - Méthode gain_breakdown() : tableau de décomposition détaillée
"""
from typing import Dict, List, Optional
import math


def _lang() -> str:
    try:
        from i18n import I18n
        return I18n.get_language()
    except Exception:
        return "fr"


# Prix de marché Afrique centrale (FCFA/tonne) — alignés avec api.py
_MARKET_PRICES_FCFA = {
    "Maïs": 120_000, "Riz": 280_000, "Sorgho": 90_000, "Millet": 85_000,
    "Manioc": 60_000, "Igname": 200_000, "Patate douce": 150_000,
    "Arachide": 350_000, "Soja": 250_000, "Haricot": 300_000, "Niébé": 280_000,
    "Café": 1_500_000, "Cacao": 1_200_000, "Coton": 250_000,
    "Canne à sucre": 25_000, "Sésame": 450_000, "Banane": 80_000,
    "Plantain": 75_000, "Ananas": 90_000, "Pastèque": 70_000,
    "Tomate": 150_000, "Oignon": 200_000, "Piment": 400_000,
    "Gombo": 300_000, "Moringa": 800_000, "Autre": 150_000,
}

_PRODUCTION_COSTS_FCFA = {
    "Maïs": 85_000, "Riz": 120_000, "Sorgho": 60_000, "Millet": 55_000,
    "Manioc": 70_000, "Igname": 180_000, "Patate douce": 100_000,
    "Arachide": 95_000, "Soja": 90_000, "Haricot": 80_000, "Niébé": 70_000,
    "Café": 200_000, "Cacao": 180_000, "Coton": 150_000,
    "Canne à sucre": 200_000, "Sésame": 75_000, "Banane": 120_000,
    "Plantain": 110_000, "Ananas": 150_000, "Pastèque": 90_000,
    "Tomate": 200_000, "Oignon": 180_000, "Piment": 160_000,
    "Gombo": 130_000, "Moringa": 100_000, "Autre": 100_000,
}


class YieldPredictor:

    # ── Rendements de base FAO Afrique sub-saharienne (T/ha) ─────────────────
    BASE = {
        "Maïs":          2.1,    "Riz":           2.5,
        "Sorgho":        1.2,    "Millet":        0.8,
        "Manioc":        8.5,    "Igname":        9.0,
        "Patate douce":  7.0,    "Arachide":      1.0,
        "Soja":          1.5,    "Haricot":       1.0,
        "Niébé":         0.7,    "Café":          0.5,
        "Cacao":         0.4,    "Coton":         0.8,
        "Canne à sucre": 45.0,   "Sésame":        0.5,
        "Banane":        10.0,   "Plantain":      8.0,
        "Ananas":        12.0,   "Pastèque":      10.0,
        "Tomate":        10.0,   "Oignon":        8.0,
        "Piment":        4.0,    "Gombo":         4.0,
        "Moringa":       5.0,    "Autre":         3.0,
    }

    POTENTIAL = {
        "Maïs":          6.5,   "Riz":           7.0,
        "Sorgho":        4.5,   "Millet":        3.5,
        "Manioc":        25.0,  "Igname":        20.0,
        "Patate douce":  22.0,  "Arachide":      3.5,
        "Soja":          4.0,   "Haricot":       3.0,
        "Niébé":         2.5,   "Café":          2.5,
        "Cacao":         2.0,   "Coton":         2.5,
        "Canne à sucre": 120.0, "Sésame":        2.0,
        "Banane":        40.0,  "Plantain":      30.0,
        "Ananas":        50.0,  "Pastèque":      30.0,
        "Tomate":        40.0,  "Oignon":        25.0,
        "Piment":        12.0,  "Gombo":         15.0,
        "Moringa":       25.0,  "Autre":         8.0,
    }

    # FAO CGIAR: pertes réelles maladies tropicales
    DISEASE_FACTOR = {"high": 0.55, "medium": 0.75, "low": 0.90, "none": 1.00}

    SOIL_QUALITY = {
        "Humifère":    1.30, "Volcanique":  1.27,
        "Limoneux":    1.10, "Argileux":    0.90,
        "Calcaire":    0.85, "Sableux":     0.58,
        "Latérite":    0.55, "Tourbeux":    0.28,
        # EN aliases
        "Humus-rich":  1.30, "Volcanic":    1.27,
        "Loamy":       1.10, "Clay":        0.90,
        "Calcareous":  0.85, "Sandy":       0.58,
        "Laterite":    0.55, "Peaty":       0.28,
    }

    IRRIGATION_FACTOR = {
        "Pluviale":        0.88, "Gravitaire":      0.95,
        "Aspersion":       1.08, "Goutte à goutte": 1.20,
        "Submersion":      1.02,
        "Rainfed":         0.88, "Gravity":         0.95,
        "Sprinkler":       1.08, "Drip":            1.20,
        "Flood":           1.02,
    }

    FERTILISATION_FACTOR = {
        "Aucune":          0.72, "Organique":       0.95,
        "Biologique":      0.98, "Minérale (NPK)":  1.12,
        "Mixte":           1.22,
        "None":            0.72, "Organic":         0.95,
        "Biological":      0.98, "Mineral (NPK)":   1.12,
        "Mixed":           1.22,
    }

    _OPT_WEATHER = {
        "Maïs":          {"t": 26, "h": 65, "r": 12},
        "Riz":           {"t": 27, "h": 82, "r": 22},
        "Sorgho":        {"t": 30, "h": 55, "r":  7},
        "Millet":        {"t": 32, "h": 50, "r":  5},
        "Niébé":         {"t": 28, "h": 60, "r":  8},
        "Sésame":        {"t": 30, "h": 55, "r":  6},
        "Moringa":       {"t": 28, "h": 65, "r": 10},
        "Canne à sucre": {"t": 28, "h": 75, "r": 18},
        "Manioc":        {"t": 28, "h": 75, "r": 15},
        "Arachide":      {"t": 28, "h": 60, "r": 10},
        "Soja":          {"t": 26, "h": 68, "r": 12},
        "Haricot":       {"t": 24, "h": 65, "r":  9},
        "Cacao":         {"t": 26, "h": 85, "r": 18},
        "Café":          {"t": 22, "h": 78, "r": 16},
        "Tomate":        {"t": 22, "h": 68, "r":  8},
        "Banane":        {"t": 27, "h": 80, "r": 18},
        "Plantain":      {"t": 27, "h": 80, "r": 18},
        "Oignon":        {"t": 24, "h": 60, "r":  7},
        "Piment":        {"t": 26, "h": 70, "r": 10},
        "Igname":        {"t": 28, "h": 75, "r": 14},
        "Patate douce":  {"t": 27, "h": 70, "r": 12},
        "Coton":         {"t": 30, "h": 60, "r": 12},
        "Ananas":        {"t": 25, "h": 78, "r": 20},
        "Pastèque":      {"t": 28, "h": 60, "r": 10},
        "Gombo":         {"t": 30, "h": 65, "r": 12},
        "Autre":         {"t": 26, "h": 68, "r": 12},
    }

    _PH_OPTIMAL = {
        "Maïs":          (5.8, 7.0),  "Riz":           (5.5, 7.0),
        "Sorgho":        (5.5, 7.5),  "Millet":        (5.5, 8.0),
        "Arachide":      (5.5, 7.0),  "Soja":          (6.0, 7.0),
        "Haricot":       (6.0, 7.5),  "Niébé":         (6.0, 7.5),
        "Manioc":        (5.5, 7.0),  "Igname":        (5.5, 7.0),
        "Patate douce":  (5.5, 7.0),  "Café":          (5.5, 6.5),
        "Cacao":         (5.5, 7.0),  "Coton":         (5.8, 7.0),
        "Canne à sucre": (6.0, 7.5),  "Sésame":        (5.5, 7.0),
        "Banane":        (5.5, 7.0),  "Plantain":      (5.5, 7.0),
        "Ananas":        (4.5, 6.5),  "Pastèque":      (6.0, 7.5),
        "Tomate":        (5.5, 7.5),  "Oignon":        (6.0, 7.5),
        "Piment":        (5.5, 7.0),  "Gombo":         (5.5, 7.5),
        "Moringa":       (6.0, 7.0),  "Autre":         (5.8, 7.2),
    }

    _BEST_IRR  = 1.20
    _BEST_FER  = 1.22
    _BEST_SOIL = 1.30

    @classmethod
    def _get_fao_data_online(cls, crop: str) -> dict:
        try:
            from config import Config
            result = Config.get_fao_yield(crop)
            if "potential" not in result or not result["potential"]:
                result["potential"] = cls.POTENTIAL.get(crop, cls.BASE.get(crop, 3.0) * 2.5)
            return result
        except Exception:
            local_base = cls.BASE.get(crop, 3.0)
            local_pot  = cls.POTENTIAL.get(crop, local_base * 2.5)
            return {
                "baseline": local_base,
                "potential": local_pot,
                "regional": round(local_base * 0.85, 2),
                "source": "FAO données locales embarquées (fallback)",
            }

    @classmethod
    def _weather_factor(cls, weather: Dict, crop: str) -> float:
        """
        Calcule le facteur météo [0.48 – 1.20].
        CORRECTIF v5.5 : rain_1h × 24 pour estimer mm/jour.
        """
        if not weather or not isinstance(weather, dict):
            return 1.0

        current = weather.get("current") or {}
        temp    = float(current.get("temperature", 26) or 26)
        hum     = float(current.get("humidity",    65) or 65)
        # CORRECTIF : rain_1h (mm/h) × 24 = mm/jour approximatif
        rain_1h = float(current.get("rain_1h", 0) or 0)
        rain    = rain_1h * 24  # mm/jour estimé

        opt = cls._OPT_WEATHER.get(crop, {"t": 26, "h": 65, "r": 12})
        t_opt, h_opt, r_opt = opt["t"], opt["h"], opt["r"]

        # Facteur température — courbe gaussienne centrée sur l'optimum
        dt = abs(temp - t_opt)
        if   dt <= 3:  t_factor = 1.0
        elif dt <= 6:  t_factor = 0.92
        elif dt <= 10: t_factor = 0.80
        elif dt <= 15: t_factor = 0.65
        else:          t_factor = 0.50

        # Facteur humidité
        dh = abs(hum - h_opt)
        if   dh <= 8:  h_factor = 1.0
        elif dh <= 15: h_factor = 0.95
        elif dh <= 25: h_factor = 0.85
        else:          h_factor = 0.75

        # Facteur pluie journalière (mm/jour)
        if   rain < 1:         r_factor = 0.72  # sécheresse
        elif rain <= r_opt * 0.5: r_factor = 0.85
        elif rain <= r_opt:    r_factor = 1.0
        elif rain <= r_opt * 2: r_factor = 0.95
        elif rain <= 50:       r_factor = 0.80
        elif rain <= 80:       r_factor = 0.65
        else:                  r_factor = 0.50  # inondation

        # Pondération : température > pluie > humidité
        raw = t_factor * 0.45 + r_factor * 0.35 + h_factor * 0.20

        # Intégration prévisions 14 jours si disponibles
        forecast = weather.get("forecast") or []
        if forecast:
            temps  = [float(d.get("temperature", temp) or temp) for d in forecast[:14]]
            rains  = [float(d.get("rain_mm", 0) or 0) for d in forecast[:14]]
            avg_dt = abs(sum(temps) / len(temps) - t_opt)
            avg_r  = sum(rains) / len(rains)
            fc_t = max(0.50, 1.0 - avg_dt * 0.025)
            fc_r = 1.0 if 0.3 * r_opt <= avg_r <= 1.5 * r_opt else max(0.65, 1.0 - abs(avg_r - r_opt) * 0.01)
            forecast_factor = (fc_t * 0.55 + fc_r * 0.45)
            raw = raw * 0.6 + forecast_factor * 0.4

        return round(max(0.48, min(1.20, raw)), 3)

    @classmethod
    def _ph_factor_crop(cls, ph: float, crop: str) -> float:
        """Facteur pH basé sur la plage optimale de chaque culture."""
        lo, hi = cls._PH_OPTIMAL.get(crop, (5.8, 7.2))
        mid = (lo + hi) / 2

        if lo <= ph <= hi:
            return 1.0
        dev = min(abs(ph - lo), abs(ph - hi))
        if dev <= 0.5:  return 0.97
        if dev <= 1.0:  return 0.92
        if dev <= 1.5:  return 0.85
        if dev <= 2.0:  return 0.75
        if dev <= 3.0:  return 0.60
        return 0.45

    @classmethod
    def _stage_factor(cls, stade: str, disease_severity: str) -> float:
        """
        Facteur de stade phénologique × sévérité maladie.
        CORRECTIF v5.5 : Germination + high disease → facteur < 1.
        """
        _STAGE_SENSITIVITY = {
            "Germination":          0.75,
            "Croissance végétative":0.90,
            "Tallage/Ramification": 0.95,
            "Floraison":            1.05,
            "Fructification":       1.00,
            "Maturité":             0.90,
            "Récolte":              0.85,
        }
        base_factor = _STAGE_SENSITIVITY.get(stade, 1.0)

        if disease_severity in ("high", "medium"):
            # Pénalité additionnelle : stades précoces + maladie = dégâts irréversibles
            if stade in ("Germination", "Croissance végétative"):
                penalty = 0.90 if disease_severity == "high" else 0.95
                return round(base_factor * penalty, 3)

        return base_factor

    @classmethod
    def _fertilization_plan(cls, crop: str, soil_type: str, ph: float,
                              irrigation: str, fertilisation: str) -> List[dict]:
        """
        Génère un plan de fertilisation adapté.
        CORRECTIF v5.5 :
          - pH < 5.0 → chaulage (Chaux agricole)
          - Goutte à goutte → fertigation (Nitrate de calcium)
        """
        plan = []

        # Chaulage si sol acide
        if ph < 5.5:
            dose_chaux = round((5.5 - ph) * 2.0, 1)  # T/ha estimé
            plan.append({
                "timing": "Avant préparation sol",
                "product": "Chaux agricole (CaCO3)",
                "dose": f"{dose_chaux} T/ha",
                "objective": f"Corriger pH {ph:.1f} → 5.8–6.5",
                "urgency": "haute" if ph < 4.5 else "moyenne",
            })

        # Fertigation si goutte à goutte
        if irrigation in ("Goutte à goutte", "Drip"):
            plan.append({
                "timing": "Hebdomadaire pendant croissance",
                "product": "Nitrate de calcium (Ca(NO3)2)",
                "dose": "15–25 kg/ha/semaine",
                "objective": "Fertigation azotée fractionnée (absorption optimale)",
                "urgency": "normale",
            })
            plan.append({
                "timing": "Floraison",
                "product": "MKP (Mono-phosphate de potassium)",
                "dose": "5–10 kg/ha",
                "objective": "Stimulation floraison et fructification",
                "urgency": "normale",
            })
        else:
            # Plan standard NPK
            n_dose = {"Maïs": 120, "Riz": 100, "Tomate": 180, "Manioc": 80}.get(crop, 90)
            plan.append({
                "timing": "30 jours après semis",
                "product": "Urée (46% N)",
                "dose": f"{round(n_dose / 0.46)} kg/ha",
                "objective": f"Apport azoté ({n_dose} kg N/ha)",
                "urgency": "normale",
            })
            plan.append({
                "timing": "Semis / plantation",
                "product": "NPK 15-15-15",
                "dose": "200–300 kg/ha",
                "objective": "Apport de fond phospho-potassique",
                "urgency": "normale",
            })

        # Sol latéritique / sableux → matière organique
        if soil_type in ("Latérite", "Sableux", "Laterite", "Sandy"):
            plan.append({
                "timing": "Avant labour",
                "product": "Fumier composté / Compost",
                "dose": "5–10 T/ha",
                "objective": "Amélioration structure du sol et rétention eau",
                "urgency": "haute",
            })

        return plan

    @classmethod
    def predict(cls,
                crop: str,
                disease_severity: str,
                soil_type: str,
                weather: Dict,
                ph_value: float = 6.5,
                irrigation: str = "Pluviale",
                fertilisation: str = "Aucune",
                superficie: float = 1.0,
                stade: str = "",
                saison: str = "",
                localisation: str = "") -> Dict:
        """
        Calcule le rendement actuel, optimisé et la production totale.
        CORRECTIF v5.5 :
          - ci_high <= potential_fao (borné)
          - loss_due_to_irrigation nul si facteur >= 1
          - score_agro dans [0, 100]
          - gain_potential_fcfa multicouche
        """
        # ── Alias EN→FR ───────────────────────────────────────────────────────
        _CROP_EN_FR = {
            "Maize":"Maïs","Rice":"Riz","Sorghum":"Sorgho","Millet":"Millet",
            "Cassava":"Manioc","Yam":"Igname","Sweet Potato":"Patate douce",
            "Groundnut":"Arachide","Soybean":"Soja","Bean":"Haricot","Cowpea":"Niébé",
            "Coffee":"Café","Cocoa":"Cacao","Cotton":"Coton","Sugarcane":"Canne à sucre",
            "Sesame":"Sésame","Banana":"Banane","Plantain":"Plantain","Pineapple":"Ananas",
            "Watermelon":"Pastèque","Tomato":"Tomate","Onion":"Oignon",
            "Chilli Pepper":"Piment","Okra":"Gombo","Moringa":"Moringa","Other":"Autre",
        }
        _SOIL_EN_FR = {
            "Clay":"Argileux","Sandy":"Sableux","Loamy":"Limoneux","Laterite":"Latérite",
            "Peaty":"Tourbeux","Calcareous":"Calcaire","Humus-rich":"Humifère","Volcanic":"Volcanique",
        }
        _IRR_EN_FR = {
            "Rainfed":"Pluviale","Drip":"Goutte à goutte","Sprinkler":"Aspersion",
            "Flood":"Submersion","Gravity":"Gravitaire",
        }
        _FER_EN_FR = {
            "None":"Aucune","Mineral (NPK)":"Minérale (NPK)","Organic":"Organique",
            "Mixed":"Mixte","Biological":"Biologique",
        }
        _SEV_EN_FR = {
            "low":"low","medium":"medium","high":"high","none":"none",
            "faible":"low","moyen":"medium","élevé":"high","aucune":"none",
        }
        _STAGE_EN_FR = {
            "Germination":"Germination","Vegetative Growth":"Croissance végétative",
            "Tillering/Branching":"Tallage/Ramification","Flowering":"Floraison",
            "Fruiting":"Fructification","Maturity":"Maturité","Harvest":"Récolte",
        }

        crop           = _CROP_EN_FR.get(crop, crop)
        soil_type      = _SOIL_EN_FR.get(soil_type, soil_type)
        irrigation     = _IRR_EN_FR.get(irrigation, irrigation)
        fertilisation  = _FER_EN_FR.get(fertilisation, fertilisation)
        stade          = _STAGE_EN_FR.get(stade, stade)
        disease_severity = _SEV_EN_FR.get(
            disease_severity.lower() if isinstance(disease_severity, str) else disease_severity,
            disease_severity
        )

        d_factor   = cls.DISEASE_FACTOR.get(disease_severity, 0.80)
        s_factor   = cls.SOIL_QUALITY.get(soil_type, 0.90)
        w_factor   = cls._weather_factor(weather, crop)
        ph_factor  = cls._ph_factor_crop(float(ph_value), crop)
        irr_factor = cls.IRRIGATION_FACTOR.get(irrigation, 0.88)
        fer_factor = cls.FERTILISATION_FACTOR.get(fertilisation, 0.72)

        # Données FAO (online si connecté, local sinon)
        fao_data  = cls._get_fao_data_online(crop)
        base      = fao_data["baseline"]
        potential = fao_data["potential"]
        fao_source = fao_data["source"]

        # ── Interactions non-linéaires ────────────────────────────────────────
        if soil_type in ("Latérite", "Sableux", "Tourbeux") and ph_factor < 1.0:
            soil_ph_malus = round(max(0.88, 1.0 - (1.0 - ph_factor) * (1.0 - min(s_factor, 1.0)) * 2.5), 3)
        else:
            soil_ph_malus = 1.0

        dis_weather_malus = 1.0
        if weather and isinstance(weather, dict):
            hum = float((weather.get("current") or {}).get("humidity", 70) or 70)
            if hum > 80 and disease_severity in ("high", "medium"):
                dis_weather_malus = 0.94

        stage_malus = cls._stage_factor(stade, disease_severity)

        # ── Rendement actuel ──────────────────────────────────────────────────
        current_yield = (
            base
            * d_factor
            * s_factor
            * w_factor
            * ph_factor
            * irr_factor
            * fer_factor
            * soil_ph_malus
            * dis_weather_malus
            * stage_malus
        )
        current_yield = round(max(0.01, current_yield), 3)

        # ── Rendement optimisé (meilleures pratiques accessibles) ─────────────
        s_opt   = max(s_factor, cls._BEST_SOIL)
        irr_opt = max(irr_factor, cls._BEST_IRR)
        fer_opt = max(fer_factor, cls._BEST_FER)

        optimized_yield = (
            base
            * 1.0          # pas de maladie
            * s_opt
            * max(w_factor, 0.85)
            * 1.0          # pH corrigé
            * irr_opt
            * fer_opt
        )
        optimized_yield = round(max(current_yield, min(optimized_yield, potential)), 3)

        # ── CORRECTIF : ci_high borné à potential_fao ─────────────────────────
        uncertainty = current_yield * 0.12
        ci_low  = round(max(0.01, current_yield - uncertainty), 3)
        ci_high = round(min(potential, current_yield + uncertainty), 3)

        # ── Pertes par facteur ────────────────────────────────────────────────
        loss_disease    = round(base * s_factor * (1.0 - d_factor), 3)
        loss_soil       = round(base * (cls._BEST_SOIL - s_factor), 3) if s_factor < cls._BEST_SOIL else 0.0
        loss_ph         = round(base * s_factor * (1.0 - ph_factor), 3) if ph_factor < 1.0 else 0.0
        # CORRECTIF : pas de perte irrigation si facteur >= 1
        loss_irrigation = round(base * s_factor * (cls._BEST_IRR - irr_factor), 3) if irr_factor < cls._BEST_IRR else 0.0
        loss_fertilisation = round(base * s_factor * (cls._BEST_FER - fer_factor), 3) if fer_factor < cls._BEST_FER else 0.0

        # ── Productions totales ───────────────────────────────────────────────
        prod_current   = round(current_yield  * superficie, 3)
        prod_optimized = round(optimized_yield * superficie, 3)
        prod_potential = round(potential       * superficie, 3)

        # ── Score agronomique (0–100) ──────────────────────────────────────────
        # Basé sur la fraction du potentiel atteinte, modulée par les facteurs
        ratio = current_yield / potential if potential > 0 else 0
        # CORRECTIF : score toujours dans [0, 100]
        score_raw = (
            ratio * 40
            + d_factor * 20
            + min(s_factor / cls._BEST_SOIL, 1.0) * 15
            + min(irr_factor / cls._BEST_IRR, 1.0) * 12
            + min(fer_factor / cls._BEST_FER, 1.0) * 8
            + ph_factor * 5
        )
        score_agro = int(min(100, max(0, round(score_raw))))

        # ── Gain potentiel économique (CORRECTIF : multicouche) ───────────────
        price          = _MARKET_PRICES_FCFA.get(crop, 150_000)
        cost_per_ha    = _PRODUCTION_COSTS_FCFA.get(crop, 100_000)

        rev_current    = current_yield  * superficie * price
        rev_optimized  = optimized_yield * superficie * price
        rev_potential  = potential       * superficie * price
        cost_total     = cost_per_ha * superficie

        profit_current   = rev_current  - cost_total
        profit_optimized = rev_optimized - cost_total * 1.2  # coûts intrants supplémentaires
        profit_potential = rev_potential - cost_total * 1.4

        gain_optimized  = max(0.0, profit_optimized - profit_current)
        gain_potential  = max(0.0, profit_potential - profit_current)

        # ── Plan de fertilisation ─────────────────────────────────────────────
        fertilization_plan = cls._fertilization_plan(
            crop, soil_type, float(ph_value), irrigation, fertilisation
        )

        return {
            # ── Rendements ────────────────────────────────────────────────────
            "current_yield_tons_per_ha":    current_yield,
            "optimized_yield_tons_per_ha":  optimized_yield,
            "potential_yield_fao":          round(potential, 3),
            "confidence_interval":          [ci_low, ci_high],
            "fao_data_source":              fao_source,

            # ── Pertes par facteur ────────────────────────────────────────────
            "loss_due_to_disease":          round(loss_disease, 3),
            "loss_due_to_soil":             round(loss_soil, 3),
            "loss_due_to_ph":               round(loss_ph, 3),
            "loss_due_to_irrigation":       round(loss_irrigation, 3),
            "loss_due_to_fertilisation":    round(loss_fertilisation, 3),

            # ── Productions totales ───────────────────────────────────────────
            "total_production_current_t":   prod_current,
            "total_production_optimized_t": prod_optimized,
            "total_production_potential_t": prod_potential,
            "superficie_ha":                superficie,

            # ── Économie (FCFA) — CORRECTIF multicouche ───────────────────────
            "economics": {
                "price_per_ton_fcfa":       price,
                "revenue_current_fcfa":     round(rev_current),
                "revenue_optimized_fcfa":   round(rev_optimized),
                "revenue_potential_fcfa":   round(rev_potential),
                "cost_fcfa":                round(cost_total),
                "profit_current_fcfa":      round(profit_current),
                "profit_optimized_fcfa":    round(profit_optimized),
                "profit_potential_fcfa":    round(profit_potential),
                "gain_optimized_fcfa":      round(gain_optimized),
                "gain_potential_fcfa":      round(gain_potential),
            },

            # ── Score et diagnostic ───────────────────────────────────────────
            "score_agro":               score_agro,
            "disease_severity":         disease_severity,
            "soil_type":                soil_type,
            "ph_value":                 float(ph_value),
            "irrigation":               irrigation,
            "fertilisation":            fertilisation,

            # ── Facteurs individuels ──────────────────────────────────────────
            "factors": {
                "disease":        round(d_factor,   3),
                "soil":           round(s_factor,   3),
                "weather":        round(w_factor,   3),
                "ph":             round(ph_factor,  3),
                "irrigation":     round(irr_factor, 3),
                "fertilisation":  round(fer_factor, 3),
                "soil_ph_malus":  round(soil_ph_malus, 3),
                "stage_malus":    round(stage_malus,   3),
            },

            # ── Plan de fertilisation ─────────────────────────────────────────
            "fertilization_plan":   fertilization_plan,

            # ── Métadonnées ───────────────────────────────────────────────────
            "crop":         crop,
            "stade":        stade,
            "localisation": localisation,
        }

    @classmethod
    def gain_breakdown(cls, result: Dict) -> List[dict]:
        """
        Retourne un tableau décomposant le gain potentiel par facteur améliorable.
        Utile pour l'affichage Android (barre de progression par levier).
        """
        current  = result.get("current_yield_tons_per_ha", 0)
        optimal  = result.get("optimized_yield_tons_per_ha", 0)
        price    = result.get("economics", {}).get("price_per_ton_fcfa", 150_000)
        sup      = result.get("superficie_ha", 1.0)
        factors  = result.get("factors", {})

        levers = []

        # Maladie
        if result.get("disease_severity") != "none":
            loss = result.get("loss_due_to_disease", 0)
            levers.append({
                "lever": "Traitement maladie",
                "icon": "🦠",
                "yield_gain_t_ha": round(loss, 3),
                "revenue_gain_fcfa": round(loss * sup * price),
                "current_factor": factors.get("disease", 1.0),
                "target_factor": 1.0,
                "feasibility": "Haute",
                "priority": 1,
            })

        # Fertilisation
        loss_fer = result.get("loss_due_to_fertilisation", 0)
        if loss_fer > 0.05:
            levers.append({
                "lever": "Amélioration fertilisation",
                "icon": "🌿",
                "yield_gain_t_ha": round(loss_fer, 3),
                "revenue_gain_fcfa": round(loss_fer * sup * price),
                "current_factor": factors.get("fertilisation", 0.72),
                "target_factor": cls._BEST_FER,
                "feasibility": "Moyenne",
                "priority": 2,
            })

        # Irrigation
        loss_irr = result.get("loss_due_to_irrigation", 0)
        if loss_irr > 0.05:
            levers.append({
                "lever": "Amélioration irrigation",
                "icon": "💧",
                "yield_gain_t_ha": round(loss_irr, 3),
                "revenue_gain_fcfa": round(loss_irr * sup * price),
                "current_factor": factors.get("irrigation", 0.88),
                "target_factor": cls._BEST_IRR,
                "feasibility": "Moyenne",
                "priority": 3,
            })

        # Sol
        loss_soil = result.get("loss_due_to_soil", 0)
        if loss_soil > 0.05:
            levers.append({
                "lever": "Amendement sol",
                "icon": "🌱",
                "yield_gain_t_ha": round(loss_soil, 3),
                "revenue_gain_fcfa": round(loss_soil * sup * price),
                "current_factor": factors.get("soil", 0.90),
                "target_factor": cls._BEST_SOIL,
                "feasibility": "Difficile",
                "priority": 4,
            })

        # pH
        loss_ph = result.get("loss_due_to_ph", 0)
        if loss_ph > 0.02:
            levers.append({
                "lever": "Correction pH",
                "icon": "⚗️",
                "yield_gain_t_ha": round(loss_ph, 3),
                "revenue_gain_fcfa": round(loss_ph * sup * price),
                "current_factor": factors.get("ph", 1.0),
                "target_factor": 1.0,
                "feasibility": "Moyenne",
                "priority": 5,
            })

        # Trier par gain décroissant
        levers.sort(key=lambda x: x["revenue_gain_fcfa"], reverse=True)
        for i, l in enumerate(levers):
            l["rank"] = i + 1

        return levers
