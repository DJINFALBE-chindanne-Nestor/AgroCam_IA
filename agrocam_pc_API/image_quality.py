"""
image_quality.py — Détection de flou + images identiques + inversion plante/sol — AgroCam IA v3.2
"""
import os
import hashlib
import numpy as np
from PIL import Image
from typing import Tuple, Dict


def _blur_score_normalized(img: Image.Image) -> float:
    gray = img.convert("L").resize((128, 128))
    arr  = np.array(gray, dtype=np.float32)
    dx   = arr[:, 1:] - arr[:, :-1]
    dy   = arr[1:, :] - arr[:-1, :]
    raw  = float(dx.var() + dy.var())
    return min(100.0, max(0.0, (raw / 2000.0) * 100.0))


def _is_agricultural_image(img: Image.Image) -> Tuple[bool, float, str]:
    """
    Vérifie qu'une image contient bien de la végétation ou du sol agricole.
    Rejette les images clairement hors-contexte (ciel pur, béton, personnes, etc.).
    Retourne (is_agri, confidence, reason).
    """
    arr = np.array(img.resize((64, 64)), dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    rm, gm, bm = r.mean(), g.mean(), b.mean()
    eps = 1e-6

    # ── Végétation verte ────────────────────────────────────────────────────
    green_vivid  = float(((g > 70) & (g > r * 1.10) & (g > b * 1.05)).mean())
    exg          = float((2 * gm - rm - bm) / (rm + gm + bm + eps))
    vegetation   = min(1.0, green_vivid * 2.5 + max(exg, 0) * 2.0)

    # ── Sol (brun, rouge latérite, sable, terre sombre) ────────────────────
    brown_soil   = float(((r > 80) & (r > g * 1.15) & (g > b * 1.05) & (b < 140)).mean())
    dark_soil    = float(((r < 100) & (g < 100) & (b < 100)).mean())
    sandy_soil   = float(((r > 140) & (g > 120) & (b > 90)  & (r - b < 90)).mean())
    red_laterite = float(((r > 120) & (r > g * 1.30) & (r > b * 1.40)).mean())
    soil_score   = min(1.0, brown_soil * 2.5 + dark_soil * 1.8 +
                       sandy_soil * 1.6 + red_laterite * 2.2)

    # ── Signaux négatifs (ciel bleu, béton gris uniforme, image blanche) ───
    sky_blue   = float(((b > 140) & (b > r * 1.30) & (b > g * 1.10) &
                        (r < 160) & (g < 180)).mean())
    concrete   = float((
        (np.abs(r - g) < 18) & (np.abs(g - b) < 18) & (np.abs(r - b) < 18) &
        (r > 90) & (r < 220)
    ).mean())
    whiteness  = float(((r > 230) & (g > 230) & (b > 230)).mean())
    blackness  = float(((r < 25)  & (g < 25)  & (b < 25)).mean())

    agri_score = vegetation + soil_score
    anti_score = sky_blue * 1.8 + concrete * 1.6 + whiteness * 2.0 + blackness * 1.2

    # ── Décision ────────────────────────────────────────────────────────────
    # Image agricole si score agri > 0.15 ET non dominée par signaux négatifs
    is_agri    = agri_score > 0.15 and anti_score < 0.70 and agri_score > anti_score * 0.6

    confidence = min(1.0, agri_score / (agri_score + anti_score + eps))

    if not is_agri:
        if sky_blue > 0.40:
            reason = f"Image principalement ciel bleu ({sky_blue*100:.0f}% bleu). Photographiez la plante ou le sol."
        elif concrete > 0.50:
            reason = f"Image semble être du béton/mur ({concrete*100:.0f}% gris uniforme). Photographiez la plante ou le sol agricole."
        elif whiteness > 0.60:
            reason = "Image trop blanche / surexposée. Photographiez directement la plante ou le sol."
        elif blackness > 0.70:
            reason = "Image trop sombre / noire. Améliorez l'éclairage."
        else:
            reason = (f"Image peu agricole (végétation : {vegetation*100:.0f}%, "
                      f"sol : {soil_score*100:.0f}%). Vérifiez que la photo montre bien une plante ou du sol.")
        return False, confidence, reason

    return True, confidence, ""


def check_image_quality(image_path: str) -> Tuple[bool, str, float]:
    """
    Returns (is_ok, message, score)
    is_ok=False uniquement si TRES flou (score<8) ou image illisible.
    """
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        return False, f"Impossible d'ouvrir l'image : {e}", 0.0

    w, h = img.size
    if w < 80 or h < 80:
        return False, "Image trop petite (minimum 80x80 pixels). Reprenez la photo.", 0.0

    arr = np.array(img.resize((64, 64)), dtype=np.float32)
    mean_brightness = arr.mean()
    if mean_brightness < 10:
        return False, "Image trop sombre / noire. Reprenez dans de meilleures conditions lumineuses.", 0.0
    if mean_brightness > 248:
        return False, "Image surexposee (blanche). Evitez le flash direct.", 0.0

    score = _blur_score_normalized(img)

    if score < 8.0:
        return False, (
            "Image tres floue (nettete : {:.0f}/100) - analyse impossible.\n\n"
            "Comment corriger :\n"
            "  Tenez l'appareil immobile\n"
            "  Attendez la mise au point automatique\n"
            "  Approchez-vous a 20-30 cm\n"
            "  Assurez une bonne lumiere naturelle\n\n"
            "Veuillez refilmer et recharger l'image."
        ).format(score), score

    if score < 15.0:
        return True, (
            "Image legerement floue (nettete : {:.0f}/100). "
            "L'analyse sera effectuee mais une image plus nette donnera de meilleurs resultats."
        ).format(score), score

    return True, "", score


def check_both_images(plant_path: str, soil_path: str) -> Tuple[bool, str]:
    """
    Returns (can_proceed, message)
    Vérifie dans l'ordre :
      0. Contenu agricole (plante/sol) — rejette ciel, béton, etc.
      1. Images identiques (même photo chargée deux fois) → bloquant
      2. Inversion plante ↔ sol certaine               → bloquant
      3. Qualité de chaque image (flou, luminosité…)   → bloquant si très mauvais
      4. Avertissements non bloquants (flou modéré, inversion suspectée)
    """
    blocking = []
    warnings = []

    # ── 0. Vérification contenu agricole ───────────────────────────────────────
    try:
        img_p = Image.open(plant_path).convert("RGB")
        img_s = Image.open(soil_path).convert("RGB")

        p_agri, p_conf, p_reason = _is_agricultural_image(img_p)
        s_agri, s_conf, s_reason = _is_agricultural_image(img_s)

        if not p_agri:
            return False, (
                "❌ L'image 'Plante' ne semble pas être une photo agricole.\n\n"
                f"  {p_reason}\n\n"
                "Veuillez charger une photo de feuille, tige ou plant malade."
            )
        if not s_agri:
            return False, (
                "❌ L'image 'Sol' ne semble pas être une photo agricole.\n\n"
                f"  {s_reason}\n\n"
                "Veuillez charger une photo de terre / sol autour du plant."
            )
    except Exception:
        pass

    # ── 1. Même image dans les deux slots ──────────────────────────────────────
    same, same_msg = check_same_image(plant_path, soil_path)
    if same:
        return False, same_msg

    # ── 2. Inversion plante ↔ sol ──────────────────────────────────────────────
    inv_blocking, inv_msg, _ = check_image_inversion(plant_path, soil_path)
    if inv_blocking:
        return False, inv_msg
    if inv_msg:
        warnings.append(inv_msg)

    # ── 3 & 4. Qualité individuelle ────────────────────────────────────────────
    p_ok, p_msg, p_score = check_image_quality(plant_path)
    s_ok, s_msg, s_score = check_image_quality(soil_path)

    if not p_ok:
        blocking.append(f"Image plante :\n{p_msg}")
    elif p_msg:
        warnings.append(f"Image plante : {p_msg}")

    if not s_ok:
        blocking.append(f"Image sol :\n{s_msg}")
    elif s_msg:
        warnings.append(f"Image sol : {s_msg}")

    if blocking:
        return False, "\n\n".join(blocking)
    if warnings:
        return True, "\n".join(warnings)
    return True, ""

# ══════════════════════════════════════════════════════════════════════════════
#  Détection d'images identiques (même image dans les deux slots)
# ══════════════════════════════════════════════════════════════════════════════

def _file_hash(filepath: str) -> str:
    """Retourne le hash SHA-256 d'un fichier."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _pixel_similarity(img1: Image.Image, img2: Image.Image) -> float:
    """
    Retourne la similarité pixel [0..1] entre deux images redimensionnées en 64x64.
    1.0 = images identiques au niveau pixel (même contenu même si noms différents).
    """
    a1 = np.array(img1.resize((64, 64)), dtype=np.float32)
    a2 = np.array(img2.resize((64, 64)), dtype=np.float32)
    diff = np.abs(a1 - a2).mean()
    return max(0.0, 1.0 - diff / 255.0)


def check_same_image(plant_path: str, soil_path: str) -> Tuple[bool, str]:
    """
    Détecte si les deux images sont identiques (même fichier ou même contenu).
    Returns:
        (is_same, message)
        is_same=True  → erreur bloquante, analyse refusée.
    """
    # 1. Même chemin absolu
    if os.path.abspath(plant_path) == os.path.abspath(soil_path):
        return True, (
            "❌ ERREUR — Vous avez chargé la même image dans les deux slots.\n\n"
            "Veuillez charger :\n"
            "  • Slot PLANTE : photo de la feuille / tige / plant\n"
            "  • Slot SOL    : photo de la terre / sol autour du plant\n\n"
            "Les deux images doivent être différentes."
        )

    # 2. Même contenu (hash fichier)
    try:
        h1 = _file_hash(plant_path)
        h2 = _file_hash(soil_path)
        if h1 == h2:
            return True, (
                "❌ ERREUR — Les deux images ont un contenu identique (même photo chargée deux fois).\n\n"
                "Veuillez charger :\n"
                "  • Slot PLANTE : photo de la feuille / tige / plant\n"
                "  • Slot SOL    : photo de la terre / sol autour du plant"
            )
    except Exception:
        pass

    # 3. Similarité pixel très élevée (>97%) = quasi-copie
    try:
        img1 = Image.open(plant_path).convert("RGB")
        img2 = Image.open(soil_path).convert("RGB")
        sim = _pixel_similarity(img1, img2)
        if sim > 0.97:
            return True, (
                f"❌ ERREUR — Les deux images sont quasi-identiques (similarité : {sim*100:.0f}%).\n\n"
                "Il semble que vous ayez chargé la même photo dans les deux slots.\n"
                "Veuillez charger des images différentes :\n"
                "  • Slot PLANTE : photo de la feuille / tige / plant\n"
                "  • Slot SOL    : photo de la terre / sol autour du plant"
            )
    except Exception:
        pass

    return False, ""

#  Détection d'inversion plante ↔ sol (améliorée et indépendante de local_models)
# ══════════════════════════════════════════════════════════════════════════════

def _image_type_scores_iq(img: Image.Image) -> Dict[str, float]:
    """
    Calcule les scores 'plante' et 'sol' d'une image.
    Indépendant de local_models pour éviter les imports circulaires.
    """
    arr = np.array(img.resize((64, 64)), dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    rm, gm, bm = r.mean(), g.mean(), b.mean()

    exg        = float((2 * gm - rm - bm) / (rm + gm + bm + 1e-6))
    green_vivid = float(((g > 80) & (g > r * 1.15) & (g > b * 1.10)).mean())
    brown_soil  = float(((r > 90) & (r > g * 1.20) & (g > b * 1.05) & (b < 130)).mean())
    dark_soil   = float(((r < 90) & (g < 90) & (b < 90)).mean())
    sandy_soil  = float(((r > 150) & (g > 130) & (b > 100) & (r - b < 80)).mean())
    red_soil    = float(((r > 130) & (r > g * 1.35) & (r > b * 1.50)).mean())

    plant_score = min(1.0, max(0.0, green_vivid * 2.5 + max(exg, 0) * 1.5))
    soil_score  = min(1.0, max(0.0,
        brown_soil * 2.2 + dark_soil * 1.8 + sandy_soil * 1.6 + red_soil * 2.0))
    total = plant_score + soil_score + 1e-6
    return {
        "plant":       round(plant_score / total, 3),
        "soil":        round(soil_score  / total, 3),
        "green_vivid": round(green_vivid, 3),
        "brown_soil":  round(brown_soil,  3),
    }


def check_image_inversion(plant_path: str, soil_path: str) -> Tuple[bool, str, bool]:
    """
    Détecte si les images plante et sol sont inversées.

    """
    try:
        img_p = Image.open(plant_path).convert("RGB")
        img_s = Image.open(soil_path).convert("RGB")
    except Exception:
        return False, "", False

    sp = _image_type_scores_iq(img_p)
    ss = _image_type_scores_iq(img_s)

    plant_as_plant = sp["plant"];  plant_as_soil = sp["soil"]
    soil_as_plant  = ss["plant"];  soil_as_soil  = ss["soil"]

    # Inversion forte et certaine (bloquante)
    strong_inversion = (plant_as_soil > 0.62 and soil_as_plant > 0.62)
    # Inversion probable (non bloquante — avertissement)
    soft_inversion = (
        (plant_as_soil > 0.55 and sp["green_vivid"] < 0.10 and sp["brown_soil"] > 0.20)
        and (soil_as_plant > 0.50 and ss["green_vivid"] > 0.20)
    )

    if strong_inversion:
        msg = (
            "❌ ERREUR — Les images semblent inversées !\n\n"
            f"  • Image chargée en 'Plante' ressemble à du SOL  (score sol : {plant_as_soil*100:.0f}%)\n"
            f"  • Image chargée en 'Sol'    ressemble à une PLANTE (score plante : {soil_as_plant*100:.0f}%)\n\n"
            "Rechargez les images dans le bon ordre :\n"
            "  Slot PLANTE (gauche) → photo de la feuille / tige\n"
            "  Slot SOL    (droite) → photo de la terre / sol"
        )
        return True, msg, True

    if soft_inversion:
        msg = (
            f"⚠️ ATTENTION — Les images paraissent peut-être inversées.\n"
            f"  • Image 'Plante' : peu de vert ({sp['green_vivid']*100:.0f}%), ressemble à du sol\n"
            f"  • Image 'Sol'    : végétation détectée ({ss['green_vivid']*100:.0f}%)\n\n"
            "Si les images sont bien placées, vous pouvez continuer.\n"
            "Sinon, rechargez-les dans le bon ordre."
        )
        return False, msg, True

    # Avertissements partiels
    if plant_as_soil > 0.55 and sp["green_vivid"] < 0.10:
        msg = (
            f"⚠️ L'image 'Plante' semble être une photo de sol "
            f"(peu de vert : {sp['green_vivid']*100:.0f}%). Vérifiez si les images sont correctement placées."
        )
        return False, msg, False

    if soil_as_plant > 0.55 and ss["green_vivid"] > 0.20:
        msg = (
            f"⚠️ L'image 'Sol' contient beaucoup de végétation "
            f"({ss['green_vivid']*100:.0f}%). Vérifiez si les images sont correctement placées."
        )
        return False, msg, False

    return False, "", False