"""
pest_detection.py — Détection ravageurs AgroCam IA v4.0 — BILINGUE FR/EN
"""
from __future__ import annotations
import numpy as np
from PIL import Image
from typing import Dict, List, Optional, Tuple

def _lang() -> str:
    try:
        from i18n import I18n
        return I18n.get_language()
    except Exception:
        return "fr"


# ══════════════════════════════════════════════════════════════════════════════
#  Base de données ravageurs — chaque champ traduit FR + EN
# ══════════════════════════════════════════════════════════════════════════════

PEST_DATABASE: Dict[str, Dict] = {
    "Fall_Armyworm": {
        "fr": "Chenille légionnaire d'automne (FAW)",
        "en": "Fall Armyworm (Spodoptera frugiperda)",
        "crops":        ["Maïs", "Sorgho", "Millet", "Riz", "Soja"],
        "crops_en":     ["Maize", "Sorghum", "Millet", "Rice", "Soybean"],
        "visual_cues":  ["trous circulaires dans feuilles", "sciure sur épis",
                         "déjections brunes", "galeries dans tige"],
        "visual_cues_en": ["circular holes in leaves", "frass on ears",
                           "brown droppings", "galleries in stem"],
        "urgency":      "24h — URGENCE",
        "urgency_en":   "24h — URGENT",
        "treatment": {
            "chemical": ["Emamectin benzoate 1.9% EC (0.5L/ha)",
                         "Lambda-cyhalothrin 5% EC (0.5L/ha)",
                         "Chlorantraniliprole 18.5% SC"],
            "organic":  ["Neem 5% + chili 2% (weekly)",
                         "Bacillus thuringiensis var. kurstaki (Bt)",
                         "Tobacco extract 3%"],
            "cultural_fr": ["Semis précoce hors période de vol",
                            "Pousser en terre les plants attaqués",
                            "Piège phéromone FAW (5/ha)"],
            "cultural_en": ["Early sowing outside flight period",
                            "Push attacked plants into soil",
                            "FAW pheromone trap (5/ha)"],
        },
        "economic_threshold":    "1 larve/plant (stade végétatif)",
        "economic_threshold_en": "1 larva/plant (vegetative stage)",
        "monitoring":    "Inspection bi-hebdomadaire, nuit pour détection larves",
        "monitoring_en": "Twice-weekly inspection, night for larva detection",
    },
    "Aphid": {
        "fr": "Pucerons (Aphis spp.)",
        "en": "Aphids",
        "crops":    ["Tomate", "Piment", "Haricot", "Soja", "Arachide", "Coton"],
        "crops_en": ["Tomato", "Pepper", "Bean", "Soybean", "Groundnut", "Cotton"],
        "visual_cues":  ["colonies vertes/noires face inférieure feuilles",
                         "miellat collant", "feuilles enroulées/déformées", "fumagine noire"],
        "visual_cues_en": ["green/black colonies on leaf underside",
                           "sticky honeydew", "rolled/deformed leaves", "black sooty mould"],
        "urgency":    "1 semaine",
        "urgency_en": "1 week",
        "treatment": {
            "chemical": ["Imidacloprid 70% WS (5g/10L)",
                         "Acetamiprid 20% SP (1g/L)",
                         "Pirimicarb 50% WG (0.5kg/ha)"],
            "organic":  ["Insecticidal soap 2% (weekly)",
                         "Neem 2% + garlic 1%",
                         "Ladybird release (Coccinella)"],
            "cultural_fr": ["Éliminer fourmis (protectrices des pucerons)",
                            "Plantes-pièges (capucines, tournesol)"],
            "cultural_en": ["Remove ants (aphid protectors)",
                            "Trap crops (nasturtium, sunflower)"],
        },
        "economic_threshold":    "50 pucerons/feuille ou présence virus",
        "economic_threshold_en": "50 aphids/leaf or virus presence",
        "monitoring":    "Examiner face inférieure des feuilles apicales",
        "monitoring_en": "Check underside of apical leaves",
    },
    "Whitefly": {
        "fr": "Aleurodes (Bemisia tabaci)",
        "en": "Whitefly",
        "crops":    ["Tomate", "Piment", "Gombo", "Manioc", "Coton", "Haricot"],
        "crops_en": ["Tomato", "Pepper", "Okra", "Cassava", "Cotton", "Bean"],
        "visual_cues":  ["nuage blanc en perturbant plant", "larves aplaties blanches",
                         "miellat + fumagine", "jaunissement feuilles"],
        "visual_cues_en": ["white cloud when disturbing plant", "flat white larvae",
                           "honeydew + sooty mould", "leaf yellowing"],
        "urgency":    "1 semaine",
        "urgency_en": "1 week",
        "treatment": {
            "chemical": ["Imidacloprid systemic (seed treatment)",
                         "Spiromesifen 240 SC (0.7L/ha)",
                         "Acetamiprid 20% SP"],
            "organic":  ["Potassium soap 2%",
                         "Neem oil 2% + silicone",
                         "Insect nets 50 mesh"],
            "cultural_fr": ["Rotation cultures", "Réflecteurs aluminium au sol",
                            "Pièges jaunes englués (25/ha)"],
            "cultural_en": ["Crop rotation", "Aluminium reflective mulch on soil",
                            "Yellow sticky traps (25/ha)"],
        },
        "economic_threshold":    "5 adultes/feuille (vecteur virose Begomovirus)",
        "economic_threshold_en": "5 adults/leaf (Begomovirus vector)",
        "monitoring":    "Pièges jaunes + inspection face inférieure",
        "monitoring_en": "Yellow traps + leaf underside inspection",
    },
    "Stem_Borer": {
        "fr": "Foreurs de tiges (Busseola / Chilo / Sesamia)",
        "en": "Stem Borers",
        "crops":    ["Maïs", "Sorgho", "Millet", "Riz", "Canne à sucre"],
        "crops_en": ["Maize", "Sorghum", "Millet", "Rice", "Sugarcane"],
        "visual_cues":  ["coeur mort (dead heart) jeune plant",
                         "panicules blanches (épi vide)",
                         "galeries dans tige avec sciure",
                         "trous d'entrée circulaires"],
        "visual_cues_en": ["dead heart in young plant",
                           "white panicles (empty ear)",
                           "stem galleries with frass",
                           "circular entry holes"],
        "urgency":    "72h",
        "urgency_en": "72h",
        "treatment": {
            "chemical": ["Carbofuran 5G granules (10kg/ha) IN WHORL",
                         "Lambda-cyhalothrin 5% EC",
                         "Fipronil 5% SC (seed treatment)"],
            "organic":  ["Trichoderma harzianum in soil",
                         "Neem granules in whorl",
                         "Cotesia sesamiae (parasitoid)"],
            "cultural_fr": ["Destruction résidus de récolte",
                            "Semis synchronisé", "Variétés tolérantes (CIMMYT)"],
            "cultural_en": ["Destroy crop residues",
                            "Synchronised sowing", "Tolerant varieties (CIMMYT)"],
        },
        "economic_threshold":    "10% plants attaqués (stade végétatif)",
        "economic_threshold_en": "10% plants attacked (vegetative stage)",
        "monitoring":    "Couper tiges suspectes pour larves internes",
        "monitoring_en": "Cut suspect stems to check for internal larvae",
    },
    "Mealybug": {
        "fr": "Cochenille farineuse du manioc (Phenacoccus manihoti)",
        "en": "Cassava Mealybug",
        "crops":    ["Manioc", "Patate douce", "Igname"],
        "crops_en": ["Cassava", "Sweet Potato", "Yam"],
        "visual_cues":  ["masses cotonneuses blanches aux nœuds",
                         "nanisme sévère (bunchy top)",
                         "feuilles déformées/chlorotiques"],
        "visual_cues_en": ["white cottony masses at nodes",
                           "severe stunting (bunchy top)",
                           "deformed/chlorotic leaves"],
        "urgency":    "1-2 semaines",
        "urgency_en": "1-2 weeks",
        "treatment": {
            "chemical": ["Spirotetramat 150 OD (0.8L/ha)",
                         "Dimethoate 40% EC (minimal — resistance risk)"],
            "organic":  ["Anagyrus lopezi (CIRAD parasitoid)",
                         "Neem 3% + soap 1%",
                         "Isopropyl alcohol 70% (paint on)"],
            "cultural_fr": ["Boutures saines certifiées",
                            "Quarantaine boutures importées",
                            "Éliminer adventices hôtes"],
            "cultural_en": ["Certified healthy cuttings",
                            "Quarantine imported cuttings",
                            "Remove host weeds"],
        },
        "economic_threshold":    "Présence systématique = traitement immédiat",
        "economic_threshold_en": "Systematic presence = immediate treatment",
        "monitoring":    "Inspecter extrémités des tiges chaque semaine",
        "monitoring_en": "Inspect stem tips every week",
    },
    "Spider_Mite": {
        "fr": "Acariens (Tétranyque du manioc / autres)",
        "en": "Spider Mites (Mononychellus / Tetranychus)",
        "crops":    ["Manioc", "Tomate", "Piment", "Haricot", "Coton"],
        "crops_en": ["Cassava", "Tomato", "Pepper", "Bean", "Cotton"],
        "visual_cues":  ["décoloration bronzée des feuilles",
                         "toiles fines face inférieure",
                         "ponctuations jaunes sur feuilles",
                         "sécheresse accélérée en période chaude"],
        "visual_cues_en": ["bronze discolouration of leaves",
                           "fine webbing on leaf underside",
                           "yellow stippling on leaves",
                           "accelerated drying in hot weather"],
        "urgency":    "1 semaine",
        "urgency_en": "1 week",
        "treatment": {
            "chemical": ["Abamectin 18g/L EC (0.5L/ha)",
                         "Spiromesifen 240 SC (0.5L/ha)",
                         "Fenpyroximate 5% EC"],
            "organic":  ["Wettable sulphur 80% (3kg/ha, T<30°C)",
                         "Neem 3% + soap (every 5 days)",
                         "Phytoseiidae (predatory mites)"],
            "cultural_fr": ["Irrigation foliaire légère",
                            "Éviter excès de N (favorise multiplication)"],
            "cultural_en": ["Light foliar irrigation",
                            "Avoid excess N (promotes multiplication)"],
        },
        "economic_threshold":    "30% feuilles infestées",
        "economic_threshold_en": "30% leaves infested",
        "monitoring":    "Loupe × 10 face inférieure — inspecter en saison sèche",
        "monitoring_en": "10× lens on leaf underside — inspect in dry season",
    },
    "Locust": {
        "fr": "Criquet pèlerin / migrateur (Schistocerca / Locusta)",
        "en": "Locust",
        "crops":    ["Maïs", "Millet", "Sorgho", "Riz", "Arachide", "tous"],
        "crops_en": ["Maize", "Millet", "Sorghum", "Rice", "Groundnut", "all"],
        "visual_cues":  ["défoliation totale rapide",
                         "présence de larves/imagos groupés",
                         "excréments ronds noirs au sol"],
        "visual_cues_en": ["rapid total defoliation",
                           "grouped larvae/adults present",
                           "round black droppings on soil"],
        "urgency":    "IMMÉDIAT — signalement aux autorités phytosanitaires",
        "urgency_en": "IMMEDIATE — report to phytosanitary authorities",
        "treatment": {
            "chemical": ["Chlorpyrifos 480 EC (0.5L/ha) — aerial spraying",
                         "Fipronil 200 SC (ULV)",
                         "Malathion ULV (government intervention)"],
            "organic":  ["Metarhizium anisopliae (entomopathogenic fungus)",
                         "Beauveria bassiana"],
            "cultural_fr": ["Signalement CLCPRO/FAO immédiat",
                            "Coopération régionale transfrontalière"],
            "cultural_en": ["Immediate CLCPRO/FAO reporting",
                            "Regional cross-border cooperation"],
        },
        "economic_threshold":    "Présence confirmée = urgence nationale",
        "economic_threshold_en": "Confirmed presence = national emergency",
        "monitoring":    "Bulletins FAO Desert Locust Watch",
        "monitoring_en": "FAO Desert Locust Watch bulletins",
    },
    "Termite": {
        "fr": "Termites (Macrotermes / Microtermes spp.)",
        "en": "Termites",
        "crops":    ["Maïs", "Canne à sucre", "Sorgho", "Manioc", "arbres fruitiers"],
        "crops_en": ["Maize", "Sugarcane", "Sorghum", "Cassava", "fruit trees"],
        "visual_cues":  ["galeries de terre sur tiges",
                         "dégâts à la base de la tige",
                         "plantes soudainement flétries et mortes",
                         "termitières proches"],
        "visual_cues_en": ["earth galleries on stems",
                           "damage at stem base",
                           "plants suddenly wilted and dead",
                           "nearby termite mounds"],
        "urgency":    "1-2 semaines",
        "urgency_en": "1-2 weeks",
        "treatment": {
            "chemical": ["Fipronil 0.3% GR (soil, 10kg/ha)",
                         "Imidacloprid 70% WS (seed treatment)"],
            "organic":  ["Neem cake (200kg/ha in soil)",
                         "Diatomite (physical barrier)",
                         "Cardboard + neem oil barrier"],
            "cultural_fr": ["Compost bien décomposé (non frais)",
                            "Supprimer bois mort",
                            "Irrigation régulière"],
            "cultural_en": ["Well-decomposed compost (not fresh)",
                            "Remove dead wood",
                            "Regular irrigation"],
        },
        "economic_threshold":    "Dégâts > 5% des plants",
        "economic_threshold_en": "Damage > 5% of plants",
        "monitoring":    "Sondage sol autour des tiges flétries",
        "monitoring_en": "Soil probing around wilted stems",
    },
    "Nematode": {
        "fr": "Nématodes à galles (Meloidogyne spp.)",
        "en": "Root-knot Nematodes",
        "crops":    ["Tomate", "Piment", "Gombo", "Haricot", "Banane", "Arachide"],
        "crops_en": ["Tomato", "Pepper", "Okra", "Bean", "Banana", "Groundnut"],
        "visual_cues":  ["galles (nodules) sur racines",
                         "jaunissement général malgré arrosage",
                         "nanisme inexpliqué",
                         "sol léger / sableux propice"],
        "visual_cues_en": ["galls (nodules) on roots",
                           "general yellowing despite watering",
                           "unexplained stunting",
                           "light / sandy soil favourable"],
        "urgency":    "Avant prochain cycle",
        "urgency_en": "Before next cycle",
        "treatment": {
            "chemical": ["Fosthiazate 150 EC (soil before planting)",
                         "Oxamyl 24% SL (drench)"],
            "organic":  ["Tagetes erecta (Mexican marigold) in rotation",
                         "Trichoderma viride + Paecilomyces",
                         "Compost 20T/ha + neem meal"],
            "cultural_fr": ["Rotation obligatoire (2 ans non-hôtes)",
                            "Solarisation sol (plastique 6 semaines)",
                            "Variétés résistantes Mi-gene"],
            "cultural_en": ["Mandatory rotation (2 years non-hosts)",
                            "Soil solarisation (plastic 6 weeks)",
                            "Mi-gene resistant varieties"],
        },
        "economic_threshold":    "Tomate : >10 galles/racine = solarisation obligatoire",
        "economic_threshold_en": "Tomato: >10 galls/root = mandatory solarisation",
        "monitoring":    "Arracher et examiner les racines à la récolte",
        "monitoring_en": "Uproot and examine roots at harvest",
    },
}


# ── Helper : retourne les champs traduits d'un ravageur ──────────────────────

def _pest_name(pest: Dict) -> str:
    """Retourne le nom dans la langue active."""
    return pest["en"] if _lang() == "en" else pest["fr"]

def _pest_cues(pest: Dict) -> List[str]:
    """Retourne les signes visuels dans la langue active."""
    return pest.get("visual_cues_en", pest.get("visual_cues", [])) if _lang() == "en" \
           else pest.get("visual_cues", [])

def _pest_urgency(pest: Dict) -> str:
    return pest.get("urgency_en", pest.get("urgency", "")) if _lang() == "en" \
           else pest.get("urgency", "")

def _pest_threshold(pest: Dict) -> str:
    return pest.get("economic_threshold_en", pest.get("economic_threshold", "")) \
           if _lang() == "en" else pest.get("economic_threshold", "")

def _pest_monitoring(pest: Dict) -> str:
    return pest.get("monitoring_en", pest.get("monitoring", "")) \
           if _lang() == "en" else pest.get("monitoring", "")

def _pest_cultural(pest: Dict) -> List[str]:
    t = pest.get("treatment", {})
    return t.get("cultural_en", t.get("cultural_fr", t.get("cultural", []))) \
           if _lang() == "en" else t.get("cultural_fr", t.get("cultural", []))

def _pest_crops(pest: Dict) -> List[str]:
    return pest.get("crops_en", pest.get("crops", [])) if _lang() == "en" \
           else pest.get("crops", [])

def _pest_risk_label(level: str) -> str:
    """Traduit le niveau de risque ÉLEVÉ/MODÉRÉ/FAIBLE."""
    if _lang() == "en":
        return {"ÉLEVÉ": "HIGH", "MODÉRÉ": "MODERATE", "FAIBLE": "LOW"}.get(level, level)
    return level


# Mapping cultures → ravageurs principaux
CROP_PEST_PRIORITY: Dict[str, List[str]] = {
    "Maïs":     ["Fall_Armyworm", "Stem_Borer", "Aphid", "Termite", "Locust"],
    "Riz":      ["Stem_Borer", "Aphid", "Locust"],
    "Sorgho":   ["Stem_Borer", "Fall_Armyworm", "Aphid", "Locust"],
    "Millet":   ["Stem_Borer", "Locust", "Fall_Armyworm"],
    "Manioc":   ["Mealybug", "Spider_Mite", "Whitefly", "Termite"],
    "Tomate":   ["Whitefly", "Aphid", "Spider_Mite", "Nematode"],
    "Piment":   ["Aphid", "Whitefly", "Spider_Mite"],
    "Gombo":    ["Whitefly", "Aphid", "Nematode"],
    "Haricot":  ["Aphid", "Spider_Mite", "Nematode", "Whitefly"],
    "Arachide": ["Aphid", "Termite", "Nematode"],
    "Soja":     ["Aphid", "Fall_Armyworm", "Whitefly"],
    "Coton":    ["Whitefly", "Aphid", "Spider_Mite"],
    "Canne à sucre": ["Stem_Borer", "Mealybug", "Termite"],
    "Banane":   ["Nematode", "Mealybug"],
    "Igname":   ["Mealybug", "Termite"],
    "Patate douce": ["Mealybug", "Aphid", "Nematode"],
    "Niébé":    ["Aphid", "Whitefly", "Fall_Armyworm"],
    "Café":     ["Mealybug", "Aphid", "Spider_Mite"],
    "Cacao":    ["Mealybug", "Aphid"],
    "Sésame":   ["Aphid", "Whitefly", "Spider_Mite"],
    "Plantain": ["Nematode", "Mealybug", "Aphid"],
    "Ananas":   ["Mealybug", "Nematode"],
    "Pastèque": ["Aphid", "Whitefly", "Spider_Mite"],
    "Oignon":   ["Aphid", "Stem_Borer"],
    "Moringa":  ["Aphid", "Whitefly"],
    "Autre":    ["Aphid", "Whitefly", "Fall_Armyworm"],
    # EN aliases (for when crop names come from EN interface)
    "Maize":    ["Fall_Armyworm", "Stem_Borer", "Aphid", "Termite", "Locust"],
    "Rice":     ["Stem_Borer", "Aphid", "Locust"],
    "Sorghum":  ["Stem_Borer", "Fall_Armyworm", "Aphid", "Locust"],
    "Cassava":  ["Mealybug", "Spider_Mite", "Whitefly", "Termite"],
    "Tomato":   ["Whitefly", "Aphid", "Spider_Mite", "Nematode"],
    "Pepper":   ["Aphid", "Whitefly", "Spider_Mite"],
    "Okra":     ["Whitefly", "Aphid", "Nematode"],
    "Bean":     ["Aphid", "Spider_Mite", "Nematode", "Whitefly"],
    "Groundnut":["Aphid", "Termite", "Nematode"],
    "Soybean":  ["Aphid", "Fall_Armyworm", "Whitefly"],
    "Cotton":   ["Whitefly", "Aphid", "Spider_Mite"],
    "Sugarcane":["Stem_Borer", "Mealybug", "Termite"],
    "Banana":   ["Nematode", "Mealybug"],
    "Yam":      ["Mealybug", "Termite"],
    "Sweet Potato": ["Mealybug", "Aphid", "Nematode"],
    "Cowpea":   ["Aphid", "Whitefly", "Fall_Armyworm"],
    "Coffee":   ["Mealybug", "Aphid", "Spider_Mite"],
    "Cocoa":    ["Mealybug", "Aphid"],
    "Sesame":   ["Aphid", "Whitefly", "Spider_Mite"],
    "Plantain": ["Nematode", "Mealybug", "Aphid"],
    "Pineapple":["Mealybug", "Nematode"],
    "Watermelon":["Aphid", "Whitefly", "Spider_Mite"],
    "Onion":    ["Aphid", "Stem_Borer"],
    "Moringa":  ["Aphid", "Whitefly"],
    "Other":    ["Aphid", "Whitefly", "Fall_Armyworm"],
}


# ══════════════════════════════════════════════════════════════════════════════
#  Analyse colorimétrique heuristique
# ══════════════════════════════════════════════════════════════════════════════

def _analyze_pest_visuals(img: Image.Image) -> Dict[str, float]:
    arr = np.array(img.resize((128, 128)), dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    rm, gm, bm = r.mean(), g.mean(), b.mean()

    white_spots   = float(((r > 220) & (g > 215) & (b > 200)).mean())
    bronze        = float(((r > 140) & (g > 100) & (g < 155) & (b < 90) & (r > g * 1.10)).mean())
    silvering     = float(((r > 160) & (g > 155) & (b > 150) & (np.abs(r - g) < 20)
                           & (np.abs(g - b) < 20) & (g < 200)).mean())
    yellowing     = float(((r > 160) & (g > 145) & (b < 90)).mean())
    dark_holes    = float(((r < 50) & (g < 55) & (b < 45)).mean())
    brown_streaks = float(((r > 120) & (g < 90) & (b < 70)).mean())
    grey_patches  = float(((r > 150) & (g > 145) & (b > 140) & (np.abs(r - g) < 15)
                           & (np.abs(g - b) < 15)).mean())
    chlorosis     = float(((r > 180) & (g > 165) & (b < 110)).mean())
    defoliation   = float(((r > 200) & (g > 190) & (b > 170)).mean())
    healthy_green = float(((g > 90) & (g > rm * 1.2) & (g > bm * 1.15)).mean())

    return {
        "white_cottony": white_spots,
        "bronzing":      min(1.0, bronze + silvering * 0.7),
        "yellowing":     yellowing,
        "dark_holes":    dark_holes,
        "brown_streaks": brown_streaks,
        "grey_webbing":  grey_patches,
        "chlorosis":     chlorosis,
        "defoliation":   defoliation,
        "healthy_green": healthy_green,
    }


def detect_pests_heuristic(
    plant_image_path: str,
    crop: str = "",
    weather: Optional[Dict] = None,
) -> Dict:
    try:
        img = Image.open(plant_image_path).convert("RGB")
    except Exception as e:
        return {"detected": False,
                "pest_risk": "LOW" if _lang() == "en" else "FAIBLE",
                "error": str(e), "suspects": [], "recommendations": []}

    vis = _analyze_pest_visuals(img)
    pest_scores: List[Tuple[str, float]] = []

    faw_score = (vis["dark_holes"] * 3.5 + vis["brown_streaks"] * 2.0
                 + vis["defoliation"] * 1.5) * (1 - vis["healthy_green"])
    pest_scores.append(("Fall_Armyworm", min(1.0, faw_score * 4)))
    aphid_score = (vis["yellowing"] * 2.5 + vis["chlorosis"] * 2.0
                   + vis["white_cottony"] * 0.5) * (1 - vis["healthy_green"] * 0.8)
    pest_scores.append(("Aphid", min(1.0, aphid_score * 3)))
    wf_score = (vis["white_cottony"] * 3.0 + vis["yellowing"] * 1.5
                + vis["chlorosis"] * 1.0) * (1 - vis["healthy_green"] * 0.6)
    pest_scores.append(("Whitefly", min(1.0, wf_score * 3.5)))
    sb_score = vis["brown_streaks"] * 2.5 + vis["dark_holes"] * 1.5
    pest_scores.append(("Stem_Borer", min(1.0, sb_score * 3)))
    mb_score = vis["white_cottony"] * 3.5 + vis["yellowing"] * 1.0
    pest_scores.append(("Mealybug", min(1.0, mb_score * 4)))
    sm_score = (vis["bronzing"] * 3.0 + vis["grey_webbing"] * 2.5
                + vis["yellowing"] * 1.0) * (1 - vis["healthy_green"] * 0.5)
    pest_scores.append(("Spider_Mite", min(1.0, sm_score * 3)))

    if weather and isinstance(weather, dict):
        cur = weather.get("current", {}) or {}
        hum = float(cur.get("humidity", 70) or 70)
        tmp = float(cur.get("temperature", 26) or 26)
        if tmp > 32 and hum < 50:
            pest_scores = [(pid, min(1.0, sc * 1.3)) if pid in ("Spider_Mite", "Whitefly", "Aphid")
                           else (pid, sc) for pid, sc in pest_scores]
        if hum > 75:
            pest_scores = [(pid, min(1.0, sc * 1.2)) if pid == "Fall_Armyworm"
                           else (pid, sc) for pid, sc in pest_scores]

    threshold = 0.18
    suspects = []
    for pid, sc in sorted(pest_scores, key=lambda x: -x[1]):
        if sc >= threshold and pid in PEST_DATABASE:
            db = PEST_DATABASE[pid]
            suspects.append({
                "pest_id":  pid,
                "score":    round(sc, 3),
                "name_fr":  db["fr"],
                "name_en":  db["en"],
                "name":     _pest_name(db),          # langue active
                "urgency":  _pest_urgency(db),        # langue active
                "visual_cues": _pest_cues(db),        # langue active
            })

    priority_pests = CROP_PEST_PRIORITY.get(crop, [])

    max_score = max((s for _, s in pest_scores), default=0.0)
    if max_score >= 0.55 or (suspects and len(suspects) >= 2):
        pest_risk = "HIGH" if _lang() == "en" else "ÉLEVÉ"
        detected  = True
    elif max_score >= 0.25:
        pest_risk = "MODERATE" if _lang() == "en" else "MODÉRÉ"
        detected  = len(suspects) > 0
    else:
        pest_risk = "LOW" if _lang() == "en" else "FAIBLE"
        detected  = False

    recs = []
    for s in suspects[:3]:
        db = PEST_DATABASE.get(s["pest_id"], {})
        t  = db.get("treatment", {})
        recs.append({
            "pest":      s["name"],
            "urgency":   s["urgency"],
            "chemical":  (t.get("chemical", []) or ["N/A"])[:2],
            "organic":   (t.get("organic",  []) or ["N/A"])[:2],
            "cultural":  _pest_cultural(db)[:2],
            "threshold": _pest_threshold(db),
            "monitoring": _pest_monitoring(db),
        })

    note_en = ("Heuristic detection — confirm visually in the field. "
               "For more precision, use online AI analysis (Gemini/OpenAI).")
    note_fr = ("Détection heuristique — confirmer visuellement sur le terrain. "
               "Pour plus de précision, utilisez l'analyse IA en ligne (Gemini/OpenAI).")

    return {
        "detected":          detected,
        "pest_risk":         pest_risk,
        "max_score":         round(max_score, 3),
        "suspects":          suspects,
        "priority_pests":    priority_pests,
        "visual_indicators": vis,
        "recommendations":   recs,
        "method":            "heuristic_colorimetric",
        "note":              (note_en if _lang() == "en" else note_fr) if detected else "",
    }


def get_pest_info(pest_id: str) -> Optional[Dict]:
    return PEST_DATABASE.get(pest_id)


def get_pests_for_crop(crop: str) -> List[Dict]:
    ids = CROP_PEST_PRIORITY.get(crop, [])
    return [{"pest_id": pid, **PEST_DATABASE[pid]} for pid in ids if pid in PEST_DATABASE]


def build_pest_prompt_context(crop: str, weather: Optional[Dict] = None) -> str:
    pests = get_pests_for_crop(crop)
    if not pests:
        return ""

    hdr = f"PRIORITY PESTS for {crop}:" if _lang() == "en" else f"RAVAGEURS PRIORITAIRES pour {crop} :"
    lines = [hdr]
    for p in pests[:5]:
        cues = ", ".join(_pest_cues(p)[:3])
        lines.append(f"  • {_pest_name(p)} : {cues}")

    if weather and isinstance(weather, dict):
        cur = weather.get("current", {}) or {}
        hum = float(cur.get("humidity", 70) or 70)
        tmp = float(cur.get("temperature", 26) or 26)
        if tmp > 32 and hum < 50:
            lines.append("  ⚠️ Hot+dry conditions: high mite/whitefly risk" if _lang() == "en"
                         else "  ⚠️ Conditions actuelles (chaud+sec) : risque acariens/aleurodes élevé")
        if hum > 80:
            lines.append("  ⚠️ High humidity: increased aphid/FAW risk" if _lang() == "en"
                         else "  ⚠️ Humidité élevée : risque pucerons/FAW accru")

    sig = ("Report any detected pest in pest_detected (IDs from: " if _lang() == "en"
           else "Signaler tout ravageur détecté dans pest_detected (liste d'IDs parmi : ")
    lines.append(sig + ", ".join(PEST_DATABASE.keys()) + ").")
    return "\n".join(lines)