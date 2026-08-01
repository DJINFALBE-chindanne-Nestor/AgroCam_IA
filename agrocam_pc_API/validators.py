"""
validators.py — Validateurs AgroCam IA v4.0

"""
import os
import re
from typing import Tuple, Optional, List
from PIL import Image


def _lang() -> str:
    try:
        from i18n import I18n
        return I18n.get_language()
    except Exception:
        return "fr"


class Validators:
    """Collection de validateurs pour les champs de saisie AgroCam IA v4.0."""

    # Liste complète des cultures validées (v4.0)
    CULTURES_VALIDES: List[str] = [
        # Céréales
        "Maïs", "Riz", "Sorgho", "Millet",
        # Légumineuses
        "Arachide", "Soja", "Haricot", "Niébé",
        # Tubercules
        "Manioc", "Igname", "Patate douce",
        # Cultures de rente
        "Café", "Cacao", "Coton", "Canne à sucre", "Sésame",
        # Fruits
        "Banane", "Plantain", "Ananas", "Pastèque",
        # Maraîchage
        "Tomate", "Oignon", "Piment", "Gombo",
        # Agroforesterie
        "Moringa",
        # Autre
        "Autre",
    ]

    @staticmethod
    def validate_image_file(filepath: str) -> Tuple[bool, Optional[str]]:
        """Valide un fichier image (existence, format, dimensions, mode)."""
        _en = _lang() == "en"
        if not os.path.exists(filepath):
            return False, "File does not exist" if _en else "Le fichier n'existe pas"

        valid_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff']
        ext = os.path.splitext(filepath)[1].lower()
        if ext not in valid_extensions:
            return False, (
                f"Unsupported format. Use: {', '.join(valid_extensions)}"
                if _en else
                f"Format non supporté. Utilisez: {', '.join(valid_extensions)}"
            )

        try:
            with Image.open(filepath) as img:
                if img.width < 80 or img.height < 80:
                    return False, (
                        "Image too small (minimum 80×80 pixels)"
                        if _en else
                        "Image trop petite (minimum 80×80 pixels)"
                    )
                if img.width > 8000 or img.height > 8000:
                    return False, (
                        "Image too large (maximum 8000×8000 pixels)"
                        if _en else
                        "Image trop grande (maximum 8000×8000 pixels)"
                    )
                if img.mode not in ('RGB', 'RGBA', 'L', 'P'):
                    return False, (
                        f"Unsupported image mode: {img.mode} (use RGB/RGBA)"
                        if _en else
                        f"Mode image non supporté : {img.mode} (utilisez RGB/RGBA)"
                    )
            return True, None
        except Exception as e:
            return False, (
                f"Invalid image file: {str(e)}"
                if _en else
                f"Fichier image invalide : {str(e)}"
            )

    @staticmethod
    def validate_superficie(value: str) -> Tuple[bool, Optional[str]]:
        """Valide une superficie en hectares."""
        _en = _lang() == "en"
        try:
            val = float(str(value).replace(",", "."))
            if val <= 0:
                return False, "Area must be positive" if _en else "La superficie doit être positive"
            if val > 100_000:
                return False, "Area too large (max 100,000 ha)" if _en else "Superficie trop grande (max 100 000 ha)"
            if val < 0.001:
                return False, "Area too small (min 0.001 ha = 10 m²)" if _en else "Superficie trop petite (min 0.001 ha = 10 m²)"
            return True, None
        except ValueError:
            return False, (
                "Please enter a valid number (e.g. 2.5)"
                if _en else
                "Veuillez entrer un nombre valide (ex: 2.5)"
            )

    @staticmethod
    def validate_ph(value: float) -> Tuple[bool, Optional[str]]:
        """Valide une valeur de pH (0-14)."""
        _en = _lang() == "en"
        if value < 0 or value > 14:
            return False, (
                f"pH {value:.1f} impossible (must be between 0 and 14)"
                if _en else
                f"pH {value:.1f} impossible (doit être entre 0 et 14)"
            )
        if value < 4:
            return True, (
                f"⚠️ Very acidic pH ({value:.1f}) — verify the value. If correct, intensive liming is needed."
                if _en else
                f"⚠️ pH très acide ({value:.1f}) — vérifiez la valeur. Si correct, un chaulage intensif est nécessaire."
            )
        if value > 10:
            return True, (
                f"⚠️ Very alkaline pH ({value:.1f}) — verify the value. If correct, agricultural sulphur is needed."
                if _en else
                f"⚠️ pH très alcalin ({value:.1f}) — vérifiez la valeur. Si correct, un soufre agricole est nécessaire."
            )
        return True, None

    @staticmethod
    def validate_temperature(value: float, min_val: float = -10,
                              max_val: float = 60) -> Tuple[bool, Optional[str]]:
        """Valide une température en °C."""
        _en = _lang() == "en"
        if value < min_val or value > max_val:
            return False, (
                f"Temperature must be between {min_val}°C and {max_val}°C"
                if _en else
                f"La température doit être entre {min_val}°C et {max_val}°C"
            )
        return True, None

    @staticmethod
    def validate_humidity(value: float) -> Tuple[bool, Optional[str]]:
        """Valide un pourcentage d'humidité (0-100%)."""
        _en = _lang() == "en"
        if value < 0 or value > 100:
            return False, (
                "Humidity must be between 0% and 100%"
                if _en else
                "L'humidité doit être entre 0% et 100%"
            )
        return True, None

    @staticmethod
    def validate_pluviometry(value: float) -> Tuple[bool, Optional[str]]:
        """Valide une valeur de pluviométrie en mm."""
        _en = _lang() == "en"
        if value < 0:
            return False, (
                "Rainfall cannot be negative"
                if _en else
                "La pluviométrie ne peut pas être négative"
            )
        if value > 5000:
            return False, (
                "Extreme rainfall (>5000mm), please verify"
                if _en else
                "Pluviométrie extrême (>5000mm), vérifiez"
            )
        return True, None

    @staticmethod
    def validate_localisation(value: str) -> Tuple[bool, Optional[str]]:
        """Valide une localisation (optionnelle)."""
        _en = _lang() == "en"
        if not value or value.strip() == "":
            return True, None  # Optionnel

        value = value.strip()
        if len(value) < 2:
            return False, (
                "Location too short (minimum 2 characters)"
                if _en else
                "Localisation trop courte (minimum 2 caractères)"
            )
        if len(value) > 150:
            return False, (
                "Location too long (maximum 150 characters)"
                if _en else
                "Localisation trop longue (maximum 150 caractères)"
            )

        if not re.match(r"^[a-zA-ZÀ-ÿ0-9\s\-\',.()[\]/+]+$", value):
            return False, (
                "Invalid characters in location"
                if _en else
                "Caractères non autorisés dans la localisation"
            )
        return True, None

    @staticmethod
    def validate_culture(culture: str) -> Tuple[bool, Optional[str]]:
        """Valide le type de culture (v4.0 — 5 nouvelles cultures)."""
        _en = _lang() == "en"
        if culture in Validators.CULTURES_VALIDES:
            return True, None
        # Recherche approximative (insensible à la casse)
        culture_lower = culture.lower().strip()
        for valid in Validators.CULTURES_VALIDES:
            if valid.lower() == culture_lower:
                return True, None
        return False, (
            f"Crop '{culture}' not recognised. "
            f"Valid crops: {', '.join(Validators.CULTURES_VALIDES[:10])}..."
            if _en else
            f"Culture '{culture}' non reconnue. "
            f"Cultures valides : {', '.join(Validators.CULTURES_VALIDES[:10])}..."
        )

    @staticmethod
    def validate_forecast_days(days: int) -> Tuple[bool, Optional[str]]:
        """Valide le nombre de jours de prévisions météo (14-30 jours)."""
        _en = _lang() == "en"
        if days < 1:
            return False, (
                "Number of forecast days must be at least 1"
                if _en else
                "Le nombre de jours de prévision doit être au moins 1"
            )
        if days > 30:
            return False, (
                "Maximum 30 forecast days supported"
                if _en else
                "Maximum 30 jours de prévision supportés"
            )
        return True, None

    @staticmethod
    def validate_ph_for_crop(ph: float, crop: str) -> Tuple[bool, Optional[str]]:
        """Valide un pH en tenant compte des exigences de la culture."""
        _en = _lang() == "en"
        try:
            from config import Config
            req = Config.get_crop_requirements(crop)
        except Exception:
            req = {}
        if req:
            ph_range = req.get("ph_optimal", (0, 14))
            if ph < ph_range[0] - 1.5 or ph > ph_range[1] + 1.5:
                return False, (
                    f"pH {ph:.1f} highly unsuitable for {crop} "
                    f"(optimum {ph_range[0]:.1f}-{ph_range[1]:.1f})"
                    if _en else
                    f"pH {ph:.1f} très inadapté pour {crop} "
                    f"(optimal {ph_range[0]:.1f}-{ph_range[1]:.1f})"
                )
            if ph < ph_range[0] or ph > ph_range[1]:
                return True, (
                    f"⚠️ pH {ph:.1f} outside optimum range for {crop} "
                    f"({ph_range[0]:.1f}-{ph_range[1]:.1f}) — correction recommended"
                    if _en else
                    f"⚠️ pH {ph:.1f} hors plage optimale pour {crop} "
                    f"({ph_range[0]:.1f}-{ph_range[1]:.1f}) — correction recommandée"
                )
        # Validation générale
        return Validators.validate_ph(ph)

    @staticmethod
    def validate_all(params: dict) -> Tuple[bool, dict]:
        """Valide tous les paramètres en une fois."""
        errors = {}

        if 'superficie' in params:
            valid, error = Validators.validate_superficie(str(params['superficie']))
            if not valid:
                errors['superficie'] = error

        if 'ph' in params:
            crop  = params.get('culture', '')
            valid, error = Validators.validate_ph_for_crop(params['ph'], crop)
            if not valid:
                errors['ph'] = error
            elif error:  # Avertissement
                errors['ph_warning'] = error

        if 'humidite' in params:
            valid, error = Validators.validate_humidity(params['humidite'])
            if not valid:
                errors['humidite'] = error

        if 'localisation' in params:
            valid, error = Validators.validate_localisation(params['localisation'])
            if not valid:
                errors['localisation'] = error

        if 'culture' in params:
            valid, error = Validators.validate_culture(params['culture'])
            if not valid:
                errors['culture'] = error

        if 'temperature' in params:
            valid, error = Validators.validate_temperature(params['temperature'])
            if not valid:
                errors['temperature'] = error

        if 'pluviometrie' in params:
            valid, error = Validators.validate_pluviometry(params['pluviometrie'])
            if not valid:
                errors['pluviometrie'] = error

        warnings = {k: v for k, v in errors.items() if k.endswith('_warning')}
        real_errors = {k: v for k, v in errors.items() if not k.endswith('_warning')}

        # BUG FIX : retourner TOUS les messages (erreurs + warnings) dans le dict final
        return len(real_errors) == 0, errors

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Nettoie un nom de fichier en supprimant les caractères dangereux."""
        filename = re.sub(r'[^\w\-_\. ]', '', filename)
        filename = filename.strip().replace(' ', '_')
        if len(filename) > 120:
            name, ext = os.path.splitext(filename)
            filename  = name[:115] + ext
        return filename or "agro_file"

    @staticmethod
    def validate_csv_file(filepath: str) -> Tuple[bool, Optional[str]]:
        """Valide un fichier CSV pour l'entraînement des modèles."""
        _en = _lang() == "en"
        if not os.path.exists(filepath):
            return False, "CSV file does not exist" if _en else "Le fichier CSV n'existe pas"
        ext = os.path.splitext(filepath)[1].lower()
        if ext not in ('.csv', '.tsv', '.txt', '.xlsx', '.xls'):
            return False, (
                f"Unsupported format: {ext} (use .csv, .tsv or .xlsx)"
                if _en else
                f"Format non supporté : {ext} (utilisez .csv, .tsv ou .xlsx)"
            )
        size_mb = os.path.getsize(filepath) / (1024 * 1024)
        if size_mb > 500:
            return False, (
                f"File too large ({size_mb:.0f} MB, max 500 MB)"
                if _en else
                f"Fichier trop volumineux ({size_mb:.0f} MB, max 500 MB)"
            )
        if size_mb < 0.001:
            return False, "CSV file is empty or too small" if _en else "Fichier CSV vide ou trop petit"
