"""
agro_chatbot.py — Chatbot de recherche agronomique rapide AgroCam IA v5.3
=========================================================================
Chatbot post-analyse disponible en ligne (Gemini/OpenAI) et hors-ligne
(
"""
from __future__ import annotations

import re
import json
import threading
from datetime import datetime
from typing import Dict, List, Optional, Callable

from config import Config

#  Base de connaissances hors-ligne

_KB_FR: Dict[str, str] = {
    # Maladies communes
    "late_blight": (
        "**Mildiou (Late Blight)** — Phytophthora infestans\n\n"
        "**Traitement chimique :** Mancozèbe 2 kg/ha + Métalaxyl 500 g/ha, application toutes les 7 jours.\n"
        "**Traitement biologique :** Hydroxyde de cuivre (Bordeaux) 3 kg/ha.\n"
        "**Mesures culturales :** Éliminer les débris végétaux, éviter l'irrigation foliaire, "
        "rotation sur 3 ans avec céréales.\n"
        "**Délai d'action :** 48-72 h pour arrêter la progression.\n"
        "**Risque :** Perte 30-80 % sans intervention rapide."
    ),
    "early_blight": (
        "**Alternariose (Early Blight)** — Alternaria solani\n\n"
        "**Traitement chimique :** Chlorothalonil 1.5 kg/ha ou Iprodione 1 kg/ha.\n"
        "**Traitement biologique :** Trichoderma harzianum (biocontrôle).\n"
        "**Mesures culturales :** Élimination des feuilles infectées, paillage du sol.\n"
        "**Conditions favorables :** Températures 24-29 °C + humidité élevée."
    ),
    "bacterial_spot": (
        "**Taches bactériennes** — Xanthomonas spp.\n\n"
        "**Traitement :** Cuivre (Bouillie bordelaise 1 %) — 3 applications espacées de 10 jours.\n"
        "**Antibiotiques (si disponibles) :** Streptomycine 200 ppm.\n"
        "**Mesures culturales :** Semences certifiées, éviter le travail au mouillé, rotation 2 ans.\n"
        "**Important :** Aucun fongicide ne traite les bactéries — utiliser uniquement cuivre/antibiotique."
    ),
    "leaf_rust": (
        "**Rouille des feuilles** — Puccinia spp.\n\n"
        "**Traitement chimique :** Triazole (Tébuconazole 1 L/ha) ou Propiconazole.\n"
        "**Traitement biologique :** Neem 5 L/ha en préventif.\n"
        "**Mesures culturales :** Variétés résistantes, éviter les densités excessives.\n"
        "**Vitesse de progression :** Très rapide par vent — intervenir à la première pustule."
    ),
    "powdery_mildew": (
        "**Oïdium (Powdery Mildew)**\n\n"
        "**Traitement chimique :** Soufre mouillable 3 kg/ha, Myclobutanil 0.5 L/ha.\n"
        "**Traitement biologique :** Bicarbonate de sodium 10 g/L + huile végétale.\n"
        "**Conditions favorables :** Temps sec + nuits fraîches + forte humidité relative.\n"
        "**Note :** Contrairement aux autres maladies fongiques, l'oïdium prospère sans pluie."
    ),
    "fusarium": (
        "**Fusariose** — Fusarium spp.\n\n"
        "**Traitement semences :** Thirame 2 g/kg + Carbendazime.\n"
        "**Traitement sol :** Trichoderma + compost, pH optimal 6.0-7.0.\n"
        "**Mesures culturales :** Rotation longue (4 ans), drainage, éviter l'engorgement.\n"
        "**Important :** Pas de traitement curatif efficace — prévention par rotation obligatoire."
    ),
    "mosaic_virus": (
        "**Virus de la mosaïque**\n\n"
        "**Aucun traitement curatif** des plantes infectées.\n"
        "**Contrôle des vecteurs :** Insecticides contre pucerons (Imidaclopride 200 mL/ha).\n"
        "**Mesures culturales :** Arracher et brûler les plants malades, semences certifiées, "
        "variétés tolérantes.\n"
        "**Prévention :** Contrôle des mauvaises herbes réservoirs de virus."
    ),
    "anthracnose": (
        "**Anthracnose** — Colletotrichum spp.\n\n"
        "**Traitement chimique :** Mancozèbe 2 kg/ha + Azoxystrobine 1 L/ha.\n"
        "**Traitement biologique :** Trichoderma viride, huile de neem 3 %.\n"
        "**Conditions favorables :** Temps chaud et humide, blessures mécaniques.\n"
        "**Mesures culturales :** Éviter les blessures à la récolte, séchage rapide post-récolte."
    ),
    "cercospora": (
        "**Cercosporiose** — Cercospora spp.\n\n"
        "**Traitement chimique :** Carbendazime 0.5 kg/ha + Chlorothalonil 1 kg/ha.\n"
        "**Traitement biologique :** Extraits de neem, Trichoderma.\n"
        "**Conditions favorables :** Saison des pluies, densité excessive.\n"
        "**Mesures :** Semis à faible densité, variétés résistantes recommandées."
    ),
    "root_rot": (
        "**Pourriture des racines**\n\n"
        "**Traitement préventif :** Drencher au Fosetyl-Al 2.5 g/L.\n"
        "**Traitement sol :** Chaux agricole pour remonter pH, améliorer drainage.\n"
        "**Biologie :** Trichoderma harzianum en drench racinaire.\n"
        "**Important :** Drainage indispensable — sols engorgés = prolifération garantie."
    ),
    "nutrient_deficiency": (
        "**Carence nutritionnelle**\n\n"
        "**Carence N (jaunissement général) :** Urée 46 % : 50-100 kg/ha en couverture.\n"
        "**Carence Fe (chlorose inter-nervaires) :** Sulfate ferreux 0.5 % en foliaire.\n"
        "**Carence Mg :** Sulfate de magnésium 20 kg/ha.\n"
        "**Carence K :** Chlorure de potassium 60 kg/ha.\n"
        "**Carence P :** Triple superphosphate 50 kg/ha à l'enracinement.\n"
        "**Règle de base :** Corriger d'abord le pH (6.0-7.0) avant toute fertilisation."
    ),

    # Types de sol
    "sol_argileux": (
        "**Sol Argileux**\n\n"
        "**Caractéristiques :** Rétention eau excellente, drainage lent, compactage fréquent.\n"
        "**Amendements :** Sable grossier 10-15 T/ha + matière organique 20 T/ha.\n"
        "**Travail :** Labour profond (25-30 cm) en saison sèche, sous-solage si nécessaire.\n"
        "**Cultures adaptées :** Riz, coton, canne à sucre, sorgho.\n"
        "**pH optimal :** 6.0-7.0 — chauler si pH < 5.5."
    ),
    "sol_sableux": (
        "**Sol Sableux**\n\n"
        "**Caractéristiques :** Drainage excessif, faible rétention eau/nutriments, réchauffement rapide.\n"
        "**Amendements :** Compost/fumier 15-20 T/ha, argile 5-8 T/ha si possible.\n"
        "**Irrigation :** Goutte à goutte recommandé — éviter l'aspersion qui lessive.\n"
        "**Cultures adaptées :** Arachide, niébé, sésame, manioc, pastèque.\n"
        "**Fertilisation :** Fractionnée en 3-4 apports pour limiter le lessivage."
    ),
    "sol_limoneux": (
        "**Sol Limoneux**\n\n"
        "**Caractéristiques :** Bon équilibre eau/air, risque de battance en surface.\n"
        "**Amendements :** Matière organique 10 T/ha/an, éviter le tassement.\n"
        "**Travail :** Éviter le labour par temps humide — risque de compactage.\n"
        "**Cultures adaptées :** Maïs, soja, tomate, oignon, haricot.\n"
        "**Drainage :** Généralement suffisant — surveiller après fortes pluies."
    ),
    "sol_laterite": (
        "**Sol Latéritique**\n\n"
        "**Caractéristiques :** Pauvre en nutriments, pH acide, haute teneur Al/Fe toxiques.\n"
        "**Amendements prioritaires :** Chaux 2-3 T/ha, compost 20 T/ha, phosphates naturels.\n"
        "**pH cible :** Corriger jusqu'à 5.8-6.2.\n"
        "**Cultures adaptées :** Manioc, patate douce, ananas, arachide (après correction).\n"
        "**Fertilisation P :** Triple superphosphate 100 kg/ha — le P est fortement fixé."
    ),

    # Ravageurs courants
    "fall_armyworm": (
        "**Légionnaire d'automne (Fall Armyworm)** — Spodoptera frugiperda\n\n"
        "**Dégâts :** Feuilles et épis dévorés, trous dans les épis — alerte rouge.\n"
        "**Traitement chimique :** Emamectine benzoate 200 mL/ha ou Chlorpyriphos 1 L/ha.\n"
        "**Traitement biologique :** Bacillus thuringiensis (Bt) 1 kg/ha, extraits de neem 5 L/ha.\n"
        "**Pièges à phéromones :** 1 piège/ha pour surveillance, seuil d'intervention = 2 chenilles/plant.\n"
        "**Application :** Tôt le matin ou le soir — les chenilles se cachent dans le cornet le jour."
    ),
    "aphid": (
        "**Pucerons (Aphides)**\n\n"
        "**Dégâts :** Succion sève + vecteurs de virus.\n"
        "**Traitement chimique :** Imidaclopride 200 mL/ha ou Dimethoate 1 L/ha.\n"
        "**Traitement biologique :** Savon insecticide 2 %, huile de neem 3 %, coccinelles.\n"
        "**Seuil d'intervention :** > 20 pucerons/feuille ou présence de fourmis (indicateur).\n"
        "**Résistance :** Rotation des insecticides obligatoire — max 2 applications par produit."
    ),

    # Fertilisation
    "fertilisation_generique": (
        "**Guide de fertilisation — Cultures tropicales**\n\n"
        "**Analyse sol préalable :** Indispensable — pH, N, P, K, matière organique.\n"
        "**Fumure de fond :** NPK 15-15-15 à 150-200 kg/ha avant semis.\n"
        "**Fumure de couverture :** Urée 46 % à 50-100 kg/ha au tallage/montaison.\n"
        "**Matière organique :** 15-20 T/ha de compost ou fumier décomposé chaque campagne.\n"
        "**pH optimal universel :** 6.0-7.0 (chauler si < 5.5, soufre si > 7.5).\n"
        "**Règle des 4B :** Bon produit, Bonne dose, Bon moment, Bon endroit."
    ),

    # Irrigation
    "irrigation": (
        "**Guide d'irrigation — Cultures tropicales**\n\n"
        "**Goutte à goutte :** Économie 40-60 % eau, efficacité maximale — recommandé maraîchage.\n"
        "**Aspersion :** Adaptée céréales — éviter sur fongicides foliaires.\n"
        "**Gravitaire :** Riziculture, canne à sucre — besoin suivi drainage.\n"
        "**Besoins indicatifs :**\n"
        "  • Maïs : 500-800 mm/cycle\n"
        "  • Tomate : 400-600 mm/cycle\n"
        "  • Riz : 1000-1500 mm/cycle\n"
        "  • Arachide : 400-600 mm/cycle\n"
        "**Tension sol :** Irriguer quand tensiomètre > 30-40 cbar (cultures légumières)."
    ),

    # Météo et cultures
    "stress_hydrique": (
        "**Gestion du stress hydrique**\n\n"
        "**Symptômes :** Flétrissement diurne, enroulement feuilles, couleur grise-bleu.\n"
        "**Action immédiate :** Irrigation légère (15-20 mm) tôt le matin.\n"
        "**Paillage :** 5-8 cm de paille réduit évaporation de 40-60 %.\n"
        "**Variétés tolérantes :** Privilégier ICSV 400 (sorgho), DTMA (maïs), Vigna unguiculata (niébé).\n"
        "**Période critique :** Floraison = stade le plus sensible au déficit hydrique."
    ),
    "inondation": (
        "**Gestion de l'excès d'eau / inondation**\n\n"
        "**Action immédiate :** Ouvrir les fossés de drainage, colmater les points de rétention.\n"
        "**Maladies post-inondation :** Fusariose, pourriture racines — surveiller 5-7 jours.\n"
        "**Fertilisation :** Ne pas épandre avant 5-7 jours après submersion (lessivage).\n"
        "**Riz :** Peut supporter 2-4 semaines d'immersion selon variété.\n"
        "**Maïs :** Très sensible > 48h d'engorgement racinaire."
    ),
}

_KB_EN: Dict[str, str] = {
    "late_blight": (
        "**Late Blight** — Phytophthora infestans\n\n"
        "**Chemical treatment:** Mancozeb 2 kg/ha + Metalaxyl 500 g/ha, every 7 days.\n"
        "**Biological treatment:** Copper hydroxide (Bordeaux) 3 kg/ha.\n"
        "**Cultural measures:** Remove plant debris, avoid overhead irrigation, "
        "3-year rotation with cereals.\n"
        "**Action time:** 48-72 h to stop progression.\n"
        "**Risk:** 30-80% loss without rapid intervention."
    ),
    "early_blight": (
        "**Early Blight** — Alternaria solani\n\n"
        "**Chemical:** Chlorothalonil 1.5 kg/ha or Iprodione 1 kg/ha.\n"
        "**Biological:** Trichoderma harzianum.\n"
        "**Cultural:** Remove infected leaves, soil mulching.\n"
        "**Favorable conditions:** 24-29°C + high humidity."
    ),
    "bacterial_spot": (
        "**Bacterial Spot** — Xanthomonas spp.\n\n"
        "**Treatment:** Copper (Bordeaux 1%) — 3 applications, 10-day intervals.\n"
        "**Antibiotics (if available):** Streptomycin 200 ppm.\n"
        "**Cultural:** Certified seed, avoid working when wet, 2-year rotation.\n"
        "**Important:** No fungicide works against bacteria — use copper only."
    ),
    "nutrient_deficiency": (
        "**Nutrient Deficiency**\n\n"
        "**N deficiency (general yellowing):** Urea 46%: 50-100 kg/ha top-dressing.\n"
        "**Fe deficiency (interveinal chlorosis):** Ferrous sulfate 0.5% foliar spray.\n"
        "**Mg deficiency:** Magnesium sulfate 20 kg/ha.\n"
        "**K deficiency:** Potassium chloride 60 kg/ha.\n"
        "**P deficiency:** Triple superphosphate 50 kg/ha at rooting.\n"
        "**Key rule:** Correct pH (6.0-7.0) before any fertilization."
    ),
    "fall_armyworm": (
        "**Fall Armyworm** — Spodoptera frugiperda\n\n"
        "**Damage:** Leaf and ear destruction — red alert.\n"
        "**Chemical:** Emamectin benzoate 200 mL/ha or Chlorpyrifos 1 L/ha.\n"
        "**Biological:** Bacillus thuringiensis (Bt) 1 kg/ha, neem extract 5 L/ha.\n"
        "**Pheromone traps:** 1/ha — intervention threshold: 2 larvae/plant.\n"
        "**Application:** Early morning or evening — larvae hide in whorl during day."
    ),
    "fertilisation_generique": (
        "**Fertilization Guide — Tropical Crops**\n\n"
        "**Soil analysis:** Essential — pH, N, P, K, organic matter.\n"
        "**Basal application:** NPK 15-15-15 at 150-200 kg/ha before planting.\n"
        "**Top-dressing:** Urea 46% at 50-100 kg/ha at tillering/stem elongation.\n"
        "**Organic matter:** 15-20 T/ha compost or decomposed manure every season.\n"
        "**Universal optimal pH:** 6.0-7.0 (lime if < 5.5, sulfur if > 7.5).\n"
        "**4R rule:** Right source, Right rate, Right time, Right place."
    ),
    "irrigation": (
        "**Irrigation Guide — Tropical Crops**\n\n"
        "**Drip irrigation:** 40-60% water savings, maximum efficiency — recommended for vegetables.\n"
        "**Sprinkler:** Suitable for cereals — avoid over foliar fungicides.\n"
        "**Water requirements:**\n"
        "  • Maize: 500-800 mm/cycle\n"
        "  • Tomato: 400-600 mm/cycle\n"
        "  • Rice: 1000-1500 mm/cycle\n"
        "  • Groundnut: 400-600 mm/cycle\n"
        "**Soil tension:** Irrigate when tensiometer > 30-40 cbar (vegetable crops)."
    ),
}


def _get_kb(lang: str) -> Dict[str, str]:
    return _KB_EN if lang == "en" else _KB_FR


def _kb_search(query: str, lang: str) -> Optional[str]:
    """
    Recherche floue dans la base de connaissances.
    Retourne la meilleure réponse ou None.
    """
    q = query.lower().strip()
    kb = _get_kb(lang)

    # Mappings mots-clés → clés KB (FR + EN pour les deux langues)
    _KW_MAP = {
        "late_blight":      [
            "mildiou","late blight","phytophthora","brunissement","tache brune","potato blight",
            "blight","oomycete","water mold","brown rot leaves"],
        "early_blight":     [
            "alternariose","early blight","alternaria","cercle concentrique",
            "concentric","target spot","brown spot"],
        "bacterial_spot":   [
            "bactérien","bacterial","xanthomonas","tache huileuse",
            "bacterial spot","water soaked","angular lesion"],
        "leaf_rust":        [
            "rouille","rust","puccinia","pustule orange",
            "leaf rust","orange pustule","stem rust","stripe rust"],
        "powdery_mildew":   [
            "oïdium","powdery","farine","blanche poudreuse","soufre blanc",
            "powdery mildew","white powder","mildew","erysiphe"],
        "fusarium":         [
            "fusariose","fusarium","flétrissement vasculaire","vascular wilt",
            "wilt","stem rot","crown rot","damping off"],
        "mosaic_virus":     [
            "mosaïque","mosaic","virus","virose","déformation",
            "mosaic virus","mottling","yellowing pattern","whitefly virus"],
        "anthracnose":      [
            "anthracnose","colletotrichum","tache foncée","lésion noire",
            "dark lesion","sunken spot","fruit rot","stem canker"],
        "cercospora":       [
            "cercospora","tache cercospora","leaf spot",
            "cercospora leaf","gray spot","angular leaf spot"],
        "root_rot":         [
            "pourriture","root rot","racine pourrie","jaunissement base",
            "rotting root","pythium","rhizoctonia","stem base rot"],
        "nutrient_deficiency": [
            "carence","deficiency","chlorose","yellowing","jaune","vert pâle",
            "nutrient","nitrogen","phosphorus","potassium","iron deficiency",
            "magnesium","zinc","urea","fertilize","stunted growth"],
        "sol_argileux":     [
            "argileux","clay","argile","lourd","collant",
            "clay soil","heavy soil","waterlogged","compacted"],
        "sol_sableux":      [
            "sableux","sandy","sable","léger","filtrant",
            "sandy soil","light soil","drains fast","low water retention"],
        "sol_limoneux":     [
            "limoneux","loamy","limon","équilibré",
            "loam","loamy soil","silt","balanced soil"],
        "sol_laterite":     [
            "latérite","laterite","latéritique","rouge","ferrugineux",
            "lateritic","red soil","iron rich","tropical soil"],
        "fall_armyworm":    [
            "légionnaire","fall armyworm","spodoptera","chenille maïs",
            "armyworm","worm","caterpillar","corn pest","maize pest",
            "leaf damage","whorl damage"],
        "aphid":            [
            "puceron","aphid","aphide","insecte suceur",
            "aphids","plant lice","sucking insect","honeydew","sooty mold"],
        "fertilisation_generique": [
            "fertilisation","fertilization","engrais","npk","urée","urea",
            "fertilizer","npk","top dressing","topdress","soil nutrition",
            "soil fertility","nutrient management","compost","manure",
            "improve fertility","improve soil"],
        "irrigation":       [
            "irrigation","arrosage","eau","drip","goutte à goutte","aspersion",
            "water","watering","drip irrigation","sprinkler","water stress",
            "water management","moisture","how much water"],
        "stress_hydrique":  [
            "sécheresse","stress hydrique","drought","flétrissement","eau manque",
            "drought stress","dry","wilting","water shortage","drying out"],
        "inondation":       [
            "inondation","engorgement","excès eau","submersion","drainage",
            "flooding","waterlogging","excess water","standing water",
            "poor drainage","saturated soil"],
    }

    best_key = None
    best_score = 0
    for kb_key, keywords in _KW_MAP.items():
        score = sum(1 for kw in keywords if kw in q)
        if score > best_score:
            best_score = score
            best_key = kb_key

    if best_key and best_score > 0 and best_key in kb:
        return kb[best_key]
    return None

#  Chatbot principal

class AgroChatbot:
    """
    Chatbot agronomique post-analyse.

    """

    MAX_HISTORY = 20

    def __init__(self, ai_client=None, lang: str = ""):
        self._ai       = ai_client
        # Lire la langue depuis I18n si non précisée — garantit cohérence globale
        if not lang:
            try:
                from i18n import I18n
                lang = I18n.get_language()
            except Exception:
                lang = "fr"
        self._lang     = lang
        self._context  = {}
        self._history: List[Dict] = []
        self._lock     = threading.Lock()

    # Configuration

    def set_language(self, lang: str):
        self._lang = lang

    def set_analysis_context(self, analysis: dict):
        """Injecte le contexte de la dernière analyse pour les réponses personnalisées."""
        if not isinstance(analysis, dict):
            return
        plant  = analysis.get("plant_analysis", {}) or {}
        soil   = analysis.get("soil_analysis",  {}) or {}
        cp     = analysis.get("crop_params",    {}) or {}
        yp     = analysis.get("yield_prediction",{}) or {}
        weather_d = analysis.get("weather_data",   {}) or {}
        cur_w  = (weather_d.get("current") or {}) if isinstance(weather_d, dict) else {}

        self._context = {
            "culture":       cp.get("culture", ""),
            "disease":       plant.get("primary_disease", ""),
            "severity":      plant.get("severity", ""),
            "soil_type":     soil.get("soil_type", ""),
            "ph_value":      soil.get("ph_value", cp.get("ph", "")),
            "ph_estimate":   soil.get("ph_estimate", ""),
            "organic_matter":soil.get("organic_matter", ""),
            "yield_current": yp.get("current_yield_tons_per_ha", ""),
            "yield_opt":     yp.get("optimized_yield_tons_per_ha", ""),
            "score_agro":    yp.get("score_agro", ""),
            "temp":          cur_w.get("temperature", ""),
            "humidity":      cur_w.get("humidity", ""),
            "location":      cp.get("localisation", ""),
            "superficie":    cp.get("superficie", ""),
            "backend":       analysis.get("backend", ""),
        }

    def clear_context(self):
        self._context = {}

    def clear_history(self):
        with self._lock:
            self._history = []

    #  Questions suggérées

    def get_quick_suggestions(self) -> List[str]:
        """Retourne des suggestions de questions adaptées au contexte."""
        # Lire la langue depuis I18n en temps réel
        try:
            from i18n import I18n
            lang = I18n.get_language()
        except Exception:
            lang = self._lang
        ctx  = self._context

        disease  = ctx.get("disease", "")
        culture  = ctx.get("culture", "")
        soil     = ctx.get("soil_type", "")
        severity = ctx.get("severity", "")

        if lang == "en":
            base = [
                "How do I improve soil fertility?",
                "What is the best fertilization schedule?",
                "How to manage water stress?",
            ]
            if disease and disease.lower() not in ("healthy", ""):
                base.insert(0, f"How to treat {disease}?")
                if severity == "high":
                    base.insert(1, f"Is {disease} contagious to neighboring plots?")
            if culture:
                base.append(f"What are the main pests of {culture}?")
            if soil:
                base.append(f"How to amend {soil} soil?")
        else:
            base = [
                "Comment améliorer la fertilité du sol ?",
                "Quel calendrier de fertilisation recommandez-vous ?",
                "Comment gérer le stress hydrique ?",
            ]
            if disease and disease.lower() not in ("healthy", "sain", ""):
                base.insert(0, f"Comment traiter {disease} ?")
                if severity == "high":
                    base.insert(1, f"{disease} est-elle contagieuse aux parcelles voisines ?")
            if culture:
                base.append(f"Quels sont les principaux ravageurs du {culture} ?")
            if soil:
                base.append(f"Comment amender le sol {soil} ?")

        return base[:6]

    #  Conversation

    def ask(self, question: str,
            stream_callback: Optional[Callable[[str], None]] = None) -> str:
        """
        Pose une question au chatbot.
        """
        question = question.strip()
        if not question:
            return ""

        # Synchroniser la langue depuis I18n avant chaque réponse
        try:
            from i18n import I18n
            current_lang = I18n.get_language()
            if current_lang != self._lang:
                self._lang = current_lang
        except Exception:
            pass

        # Enregistrer la question
        ts = datetime.now().strftime("%H:%M")
        with self._lock:
            self._history.append({"role": "user", "content": question, "ts": ts})

        # Essai mode en ligne
        if self._ai and self._ai.is_available():
            try:
                response = self._ask_online(question)
            except Exception as e:
                response = self._ask_offline(question)
        else:
            response = self._ask_offline(question)

        # Enregistrer la réponse
        with self._lock:
            self._history.append({"role": "assistant", "content": response, "ts": ts})
            # Élaguer l'historique
            if len(self._history) > self.MAX_HISTORY * 2:
                self._history = self._history[-(self.MAX_HISTORY * 2):]

        # Streaming simulé
        if stream_callback:
            for chunk in self._simulate_stream(response):
                stream_callback(chunk)

        return response

    def ask_async(self, question: str,
                  on_done: Callable[[str], None],
                  on_error: Optional[Callable[[str], None]] = None,
                  stream_callback: Optional[Callable[[str], None]] = None):
        """Version asynchrone — exécute dans un thread séparé."""
        def _run():
            try:
                resp = self.ask(question, stream_callback=stream_callback)
                on_done(resp)
            except Exception as e:
                if on_error:
                    on_error(str(e))
                else:
                    on_done(f"Erreur chatbot : {e}")

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        return t

    # Réponse en ligne

    def _ask_online(self, question: str) -> str:
        """Appel API Gemini/OpenAI avec contexte d'analyse."""
        ctx = self._context
        lang = self._lang

        # Construire le contexte
        ctx_lines = []
        if ctx.get("culture"):
            ctx_lines.append(f"Crop: {ctx['culture']}" if lang=="en" else f"Culture : {ctx['culture']}")
        if ctx.get("disease") and ctx["disease"].lower() not in ("healthy","sain",""):
            ctx_lines.append(f"Disease detected: {ctx['disease']}" if lang=="en"
                             else f"Maladie détectée : {ctx['disease']}")
            if ctx.get("severity"):
                ctx_lines.append(f"Severity: {ctx['severity']}" if lang=="en"
                                 else f"Sévérité : {ctx['severity']}")
        if ctx.get("soil_type"):
            ctx_lines.append(f"Soil: {ctx['soil_type']}" if lang=="en"
                             else f"Sol : {ctx['soil_type']}")
        if ctx.get("ph_value"):
            ctx_lines.append(f"pH: {ctx['ph_value']}")
        if ctx.get("yield_current"):
            ctx_lines.append(f"Current yield: {ctx['yield_current']} T/ha" if lang=="en"
                             else f"Rendement actuel : {ctx['yield_current']} T/ha")

        # Historique court
        hist_lines = []
        recent = self._history[:-1][-6:]  # 3 derniers échanges
        for h in recent:
            role_lbl = ("User" if lang=="en" else "Utilisateur") if h["role"]=="user" else "AgroBot"
            hist_lines.append(f"{role_lbl}: {h['content']}")

        if lang == "en":
            system_msg = (
                "You are AgroBot, an expert agronomist specialized in sub-Saharan Africa crops. "
                "IMPORTANT: You MUST respond ENTIRELY in English. Never switch to French. "
                "Answer concisely and practically. Use bullet points. Give doses and timings. "
                "Never invent products not available in Africa. Always mention IPM (Integrated Pest Management)."
            )
            ctx_block = "ANALYSIS CONTEXT:\n" + "\n".join(ctx_lines) if ctx_lines else ""
            hist_block = "CONVERSATION HISTORY:\n" + "\n".join(hist_lines) if hist_lines else ""
            lang_force = "\n\nCRITICAL: Your entire response must be in English only. Do not use French."
            full_prompt = f"{system_msg}\n\n{ctx_block}\n\n{hist_block}\n\nQuestion: {question}{lang_force}"
        else:
            system_msg = (
                "Tu es AgroBot, un agronome expert spécialisé dans les cultures d'Afrique subsaharienne. "
                "IMPORTANT: Tu DOIS répondre ENTIÈREMENT en français. Ne bascule jamais en anglais. "
                "Réponds de façon concise et pratique. Utilise des puces. Donne des doses et des délais. "
                "N'invente jamais des produits non disponibles en Afrique. "
                "Mentionne toujours la Lutte Intégrée (IPM)."
            )
            ctx_block = "CONTEXTE DE L'ANALYSE :\n" + "\n".join(ctx_lines) if ctx_lines else ""
            hist_block = "HISTORIQUE :\n" + "\n".join(hist_lines) if hist_lines else ""
            lang_force = "\n\nIMPORTANT: Ta réponse doit être entièrement en français."
            full_prompt = f"{system_msg}\n\n{ctx_block}\n\n{hist_block}\n\nQuestion : {question}{lang_force}"

        # Appel API — on utilise le backend disponible (Gemini ou OpenAI) via texte pur
        try:
            backend = None
            if self._ai._gemini and self._ai._gemini.ready:
                backend = self._ai._gemini
            elif self._ai._openai and self._ai._openai.ready:
                backend = self._ai._openai

            if backend is None:
                return self._ask_offline(question)

            # Appel texte pur (sans images)
            result = backend.call_text(full_prompt)
            if isinstance(result, dict):
                return result.get("text") or result.get("answer") or self._ask_offline(question)
            return str(result) if result else self._ask_offline(question)

        except Exception as e:
            # Fallback offline silencieux
            return self._ask_offline(question)

    #  Réponse hors-ligne

    def _ask_offline(self, question: str) -> str:
        """Réponse depuis la base de connaissances embarquée."""
        # Toujours lire I18n en temps réel pour garantir la bonne langue
        try:
            from i18n import I18n
            lang = I18n.get_language()
            if lang != self._lang:
                self._lang = lang
        except Exception:
            lang = self._lang
        ctx  = self._context

        # 1. Chercher dans la KB
        kb_result = _kb_search(question, lang)
        if kb_result:
            if lang == "en":
                return f"{kb_result}\n\n---\n*Offline response — based on expert agronomic knowledge base*"
            return f"{kb_result}\n\n---\n*Réponse hors-ligne — basée sur la base de connaissances agronomique*"

        # 2. Réponse contextuelle générique
        if ctx:
            disease = ctx.get("disease","")
            culture = ctx.get("culture","")
            soil    = ctx.get("soil_type","")
            ph      = ctx.get("ph_value","")

            if lang == "en":
                msg = f"**AgroBot Offline — Context: {culture or 'Unknown crop'}**\n\n"
                if disease and disease.lower() not in ("healthy",""):
                    msg += (f"For **{disease}** on **{culture}**, I recommend:\n"
                            "• Apply appropriate fungicide/bactericide according to disease type\n"
                            "• Remove and destroy infected plant material\n"
                            "• Improve plot drainage to reduce humidity\n"
                            "• Contact your local agricultural extension service for specific products\n\n")
                if soil:
                    msg += f"Soil type **{soil}**: Add organic matter (15-20 T/ha compost/season).\n"
                if ph:
                    try:
                        ph_f = float(ph)
                        if ph_f < 5.5:
                            msg += f"⚠️ Acid pH ({ph_f:.1f}): Apply agricultural lime 1.5-2 T/ha urgently.\n"
                        elif ph_f > 7.5:
                            msg += f"⚠️ Alkaline pH ({ph_f:.1f}): Apply agricultural sulfur 200-300 kg/ha.\n"
                    except (ValueError, TypeError):
                        pass
                msg += ("\n*For more precise advice, connect to the internet "
                        "to use Gemini/OpenAI online analysis.*")
            else:
                msg = f"**AgroBot Hors-ligne — Contexte : {culture or 'Culture inconnue'}**\n\n"
                if disease and disease.lower() not in ("healthy","sain",""):
                    msg += (f"Pour **{disease}** sur **{culture}**, je recommande :\n"
                            "• Appliquer le fongicide/bactéricide adapté au type de maladie\n"
                            "• Retirer et détruire les matériaux végétaux infectés\n"
                            "• Améliorer le drainage de la parcelle pour réduire l'humidité\n"
                            "• Contacter votre conseiller agricole local pour les produits spécifiques\n\n")
                if soil:
                    msg += f"Sol **{soil}** : Apporter matière organique (15-20 T/ha compost/campagne).\n"
                if ph:
                    try:
                        ph_f = float(ph)
                        if ph_f < 5.5:
                            msg += f"⚠️ pH acide ({ph_f:.1f}) : Apport chaux agricole 1.5-2 T/ha urgent.\n"
                        elif ph_f > 7.5:
                            msg += f"⚠️ pH alcalin ({ph_f:.1f}) : Apport soufre agricole 200-300 kg/ha.\n"
                    except (ValueError, TypeError):
                        pass
                msg += ("\n*Pour des conseils plus précis, connectez-vous à internet "
                        "pour utiliser l'analyse en ligne Gemini/OpenAI.*")
            return msg

        # 3. Réponse générique sans contexte
        if lang == "en":
            return (
                "**AgroBot Offline**\n\n"
                "I don't have specific information for your question in offline mode. "
                "Here are general resources:\n"
                "• Run a new analysis with your plant and soil images\n"
                "• Connect to the internet for AI-powered advice\n"
                "• Try questions like: 'How to treat late blight?', 'How to fertilize maize?', "
                "'What is the best soil for tomato?'"
            )
        return (
            "**AgroBot Hors-ligne**\n\n"
            "Je ne trouve pas d'information spécifique pour votre question en mode hors-ligne. "
            "Ressources disponibles :\n"
            "• Lancez une nouvelle analyse avec vos images plante et sol\n"
            "• Connectez-vous à internet pour des conseils IA en temps réel\n"
            "• Essayez des questions comme : 'Comment traiter le mildiou ?', "
            "'Comment fertiliser le maïs ?', 'Quel sol pour la tomate ?'"
        )

    #Streaming simulé

    @staticmethod
    def _simulate_stream(text: str, chunk_size: int = 30):
        """Découpe le texte en chunks pour simuler le streaming."""
        words = text.split(" ")
        chunk = ""
        for word in words:
            chunk += word + " "
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = ""
        if chunk:
            yield chunk

    # Export conversation

    def export_history(self, path: str) -> bool:
        """Exporte l'historique de conversation en JSON."""
        try:
            with self._lock:
                hist = list(self._history)
            export_data = {
                "app": "AgroCam IA",
                "date": datetime.now().isoformat(),
                "context": self._context,
                "conversation": hist,
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    def get_history(self) -> List[Dict]:
        with self._lock:
            return list(self._history)

    @property
    def context(self) -> dict:
        return dict(self._context)

#  Patch des backends pour la méthode call_text

def _patch_gemini_backend():
    """
    Ajoute call_text() au _GeminiBackend pour les appels texte pur (chatbot).
    Appliqué une seule fois au démarrage de l'application.
    """
    try:
        from gemini_client import _GeminiBackend, _OpenAIBackend

        if not hasattr(_GeminiBackend, "call_text"):
            def _gemini_call_text(self, prompt: str) -> dict:
                if not self.ready:
                    return {"text": ""}
                try:
                    if self._sdk == "genai":
                        from google.genai import types
                        resp = self._client.models.generate_content(
                            model=self._model,
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                max_output_tokens=2048, temperature=0.3
                            ),
                        )
                        return {"text": resp.text or ""}
                    elif self._sdk == "generativeai":
                        resp = self._client.generate_content(prompt)
                        return {"text": resp.text or ""}
                except Exception as e:
                    return {"text": "", "error": str(e)}
                return {"text": ""}
            _GeminiBackend.call_text = _gemini_call_text

        if not hasattr(_OpenAIBackend, "call_text"):
            def _openai_call_text(self, prompt: str) -> dict:
                if not self.ready or not self._client:
                    return {"text": ""}
                try:
                    resp = self._client.chat.completions.create(
                        model=Config.OPENAI_MODEL,
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=2048,
                        temperature=0.3,
                    )
                    text = resp.choices[0].message.content if resp.choices else ""
                    return {"text": text or ""}
                except Exception as e:
                    return {"text": "", "error": str(e)}
            _OpenAIBackend.call_text = _openai_call_text

    except Exception:
        pass  # Patch optionnel — ne pas crasher l'app


# Appliquer le patch au chargement du module
_patch_gemini_backend()