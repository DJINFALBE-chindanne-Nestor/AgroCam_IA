"""
config.py — Configuration centralisée AgroCam IA v4.3
Corrections v4.3 :
  - FAO en ligne  : extraction via API FAOSTAT si connexion disponible
  - FAO hors-ligne : données locales embarquées + cache JSON persistant
  - get_fao_yield() : bascule automatique online/offline avec fallback transparent
"""
import os
import sys
import json
import threading
from pathlib import Path

#  BASE_DIR — fonctionne en mode .py ET .exe PyInstaller (frozen)
def _resolve_app_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).parent

_APP_DIR = _resolve_app_dir()

try:
    from dotenv import load_dotenv
    load_dotenv(_APP_DIR / ".env")
except ImportError:
    pass


# ── Données FAO locales embarquées (fallback offline complet) ─────────────────
_FAO_YIELDS_LOCAL = {
    "Maïs":          {"baseline": 2.1,  "potential": 6.5,   "regional": 1.8},
    "Riz":           {"baseline": 2.5,  "potential": 7.0,   "regional": 2.2},
    "Sorgho":        {"baseline": 1.2,  "potential": 4.5,   "regional": 1.0},
    "Millet":        {"baseline": 0.8,  "potential": 3.5,   "regional": 0.7},
    "Manioc":        {"baseline": 8.5,  "potential": 25.0,  "regional": 7.0},
    "Igname":        {"baseline": 9.0,  "potential": 20.0,  "regional": 8.5},
    "Patate douce":  {"baseline": 7.0,  "potential": 22.0,  "regional": 6.5},
    "Arachide":      {"baseline": 1.0,  "potential": 3.5,   "regional": 0.9},
    "Soja":          {"baseline": 1.5,  "potential": 4.0,   "regional": 1.2},
    "Haricot":       {"baseline": 1.0,  "potential": 3.0,   "regional": 0.8},
    "Niébé":         {"baseline": 0.7,  "potential": 2.5,   "regional": 0.6},
    "Café":          {"baseline": 0.5,  "potential": 2.5,   "regional": 0.4},
    "Cacao":         {"baseline": 0.4,  "potential": 2.0,   "regional": 0.35},
    "Coton":         {"baseline": 0.8,  "potential": 2.5,   "regional": 0.7},
    "Canne à sucre": {"baseline": 45.0, "potential": 120.0, "regional": 40.0},
    "Sésame":        {"baseline": 0.5,  "potential": 2.0,   "regional": 0.4},
    "Banane":        {"baseline": 10.0, "potential": 40.0,  "regional": 9.0},
    "Plantain":      {"baseline": 8.0,  "potential": 30.0,  "regional": 7.5},
    "Ananas":        {"baseline": 12.0, "potential": 50.0,  "regional": 10.0},
    "Pastèque":      {"baseline": 10.0, "potential": 30.0,  "regional": 9.0},
    "Tomate":        {"baseline": 10.0, "potential": 40.0,  "regional": 8.0},
    "Oignon":        {"baseline": 8.0,  "potential": 25.0,  "regional": 7.0},
    "Piment":        {"baseline": 4.0,  "potential": 12.0,  "regional": 3.5},
    "Gombo":         {"baseline": 4.0,  "potential": 15.0,  "regional": 3.5},
    "Moringa":       {"baseline": 5.0,  "potential": 25.0,  "regional": 4.0},
    "Autre":         {"baseline": 3.0,  "potential": 8.0,   "regional": 2.5},
}

# Codes item FAOSTAT par culture (domaine QCL)
_FAO_ITEM_CODES = {
    "Maïs":          "56",
    "Riz":           "27",
    "Sorgho":        "83",
    "Millet":        "79",
    "Manioc":        "125",
    "Igname":        "137",
    "Patate douce":  "122",
    "Arachide":      "242",
    "Soja":          "236",
    "Haricot":       "176",
    "Niébé":         "195",
    "Café":          "656",
    "Cacao":         "661",
    "Coton":         "328",
    "Canne à sucre": "156",
    "Sésame":        "289",
    "Banane":        "486",
    "Plantain":      "489",
    "Ananas":        "574",
    "Pastèque":      "567",
    "Tomate":        "388",
    "Oignon":        "403",
    "Piment":        "401",
    "Gombo":         "430",
}


class Config:
    APP_NAME    = os.getenv("APP_NAME",    "AgroCam IA")
    APP_VERSION = os.getenv("APP_VERSION", "4.3.0")

    #  Clés API
    GEMINI_API_KEY      = os.getenv("GEMINI_API_KEY",      "")
    OPENAI_API_KEY      = os.getenv("OPENAI_API_KEY",      "")
    OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")

    PREFERRED_BACKEND = os.getenv("PREFERRED_BACKEND", "auto")

    # Répertoires
    BASE_DIR    = _APP_DIR
    MODELS_DIR  = BASE_DIR / "models_data"
    REPORTS_DIR = BASE_DIR / "reports"

    @classmethod
    def ensure_dirs(cls) -> None:
        """Crée les répertoires uniquement si nécessaire (jamais au démarrage).
        NE PAS appeler au lancement — uniquement avant une sauvegarde effective.
        """
        pass

    @classmethod
    def _ensure_models_dir(cls) -> bool:
        """
        Utiliser _create_models_dir() avant toute écriture effective.
        """
        return cls.MODELS_DIR.exists()

    @classmethod
    def _create_models_dir(cls) -> bool:
        """
        Crée MODELS_DIR sur disque — appelé UNIQUEMENT avant une écriture réelle
        (sauvegarde modèle, cache FAO, téléchargement ONNX).
        """
        try:
            cls.MODELS_DIR.mkdir(parents=True, exist_ok=True)
            return True
        except Exception:
            return False

    @classmethod
    def _ensure_reports_dir(cls) -> bool:
        """
        Utiliser _create_reports_dir() avant tout export effectif.
        """
        return cls.REPORTS_DIR.exists()

    @classmethod
    def _create_reports_dir(cls) -> bool:
        """
        Crée REPORTS_DIR sur disque — appelé UNIQUEMENT avant un export rapport.
        """
        try:
            cls.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            return True
        except Exception:
            return False

    MODEL_BASE_URL = os.getenv("MODEL_BASE_URL",
                               "https://storage.googleapis.com/agrocam-ia-models")

    # Cache réseau (TTL 5 min)
    _internet_cache       = None
    _internet_cache_time: float = 0.0
    _internet_cache_ttl:  float = 300.0
    _internet_lock        = threading.Lock()

    #  Cache FAO (mémoire + disque JSON)
    _fao_cache:        dict = {}
    _fao_cache_loaded: bool = False
    _fao_lock              = threading.Lock()

    # Modèles IA Cloud
    GEMINI_MODELS = [
        "gemini-2.5-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro",
        "gemini-pro",
    ]
    OPENAI_MODEL = "gpt-4o-mini"

    # Classes maladies
    DISEASE_CLASSES = [
        "Healthy", "Bacterial_spot", "Early_blight", "Late_blight",
        "Leaf_rust", "Powdery_mildew", "Downy_mildew", "Black_rot",
        "Cercospora", "Anthracnose", "Mosaic_virus", "Yellow_vein",
        "Septoria", "Fusarium", "Root_rot", "Nutrient_deficiency",
    ]

    # Types de sol
    SOIL_CLASSES = [
        "Argileux", "Sableux", "Limoneux", "Latérite",
        "Tourbeux", "Calcaire", "Humifère", "Volcanique",
    ]

    # Cultures
    CROP_LIST = [
        "Maïs", "Riz", "Sorgho", "Millet",
        "Arachide", "Soja", "Haricot", "Niébé",
        "Manioc", "Igname", "Patate douce",
        "Café", "Cacao", "Coton", "Canne à sucre", "Sésame",
        "Banane", "Plantain", "Ananas", "Pastèque",
        "Tomate", "Oignon", "Piment", "Gombo",
        "Moringa", "Autre",
    ]

    # Stades phénologiques
    PHENOLOGICAL_STAGES = [
        "Germination", "Croissance végétative", "Tallage/Ramification",
        "Floraison", "Fructification", "Maturité", "Récolte",
    ]

    # FAO_YIELDS statique (compatibilité) — utiliser get_fao_yield()
    FAO_YIELDS = _FAO_YIELDS_LOCAL

    # Exigences agronomiques
    CROP_REQUIREMENTS = {
        "Niébé": {
            "ph_optimal": (6.0, 7.5), "temp_optimal": (25, 35),
            "rain_mm": (600, 1200), "cycle_days": 60,
            "soil_preferred": ["Sableux", "Limoneux"],
            "notes": "Tolère la sécheresse. Fixe l'azote atmosphérique (légumineuse)."
        },
        "Sésame": {
            "ph_optimal": (5.5, 7.0), "temp_optimal": (25, 35),
            "rain_mm": (500, 1000), "cycle_days": 90,
            "soil_preferred": ["Limoneux", "Sableux"],
            "notes": "Très tolérant à la sécheresse. Sensible à l'engorgement."
        },
        "Moringa": {
            "ph_optimal": (6.0, 7.0), "temp_optimal": (25, 35),
            "rain_mm": (500, 1500), "cycle_days": 360,
            "soil_preferred": ["Sableux", "Limoneux", "Latérite"],
            "notes": "Arbre multipurpose. Coupe feuilles tous les 45j. Zéro intrant."
        },
        "Millet": {
            "ph_optimal": (5.5, 8.0), "temp_optimal": (28, 38),
            "rain_mm": (300, 800), "cycle_days": 75,
            "soil_preferred": ["Sableux", "Limoneux"],
            "notes": "Culture des zones arides. Très tolérant à la chaleur et sécheresse."
        },
        "Canne à sucre": {
            "ph_optimal": (6.0, 7.5), "temp_optimal": (24, 35),
            "rain_mm": (1200, 2000), "cycle_days": 365,
            "soil_preferred": ["Limoneux", "Argileux", "Humifère"],
            "notes": "Cycle long de 12-18 mois. Grande consommatrice d'eau et d'engrais."
        },
    }

    FORECAST_DAYS_MIN  = 14
    FORECAST_DAYS_MAX  = 30
    FORECAST_DAYS_FREE = 7

    OPENVINO_MODEL_NAME  = "mobilenetv2-12.onnx"
    OPENVINO_INPUT_SIZE  = 224
    OPENVINO_FEATURE_DIM = 1128
    OPENVINO_BACKEND     = "openvino"

    #  Helpers réseau / modèles

    @classmethod
    def gemini_ok(cls) -> bool:
        return bool(cls.GEMINI_API_KEY)

    @classmethod
    def openai_ok(cls) -> bool:
        return bool(cls.OPENAI_API_KEY)

    @classmethod
    def any_ai_ok(cls) -> bool:
        return cls.gemini_ok() or cls.openai_ok()

    @classmethod
    def weather_ok(cls) -> bool:
        return bool(cls.OPENWEATHER_API_KEY)

    @classmethod
    def offline_ok(cls) -> bool:
        pth = (cls.MODELS_DIR / "plant_disease" / "model.pth").exists()
        pkl = (cls.MODELS_DIR / "plant_disease" / "model_rf.pkl").exists()
        return pth or pkl

    @classmethod
    def openvino_ok(cls) -> bool:
        try:
            from openvino import Core
            Core()
            return True
        except ImportError:
            pass
        except Exception:
            pass
        try:
            import onnxruntime  # noqa
            return True
        except ImportError:
            return False

    @classmethod
    def vit_ok(cls) -> bool:
        return cls.openvino_ok()

    @classmethod
    def check_internet(cls) -> bool:
        """
        Détecte la connectivité internet.
        TTL cache : 10s — équilibre entre réactivité et appels réseau répétés.

        """
        import time as _time
        with cls._internet_lock:
            now = _time.monotonic()
            if cls._internet_cache is not None and (now - cls._internet_cache_time) < 10.0:
                return cls._internet_cache

            _result = [False]
            _found  = threading.Event()

            def _probe(host, port):
                try:
                    import socket
                    s = socket.create_connection((host, port), timeout=1.5)
                    s.close()
                    _result[0] = True
                    _found.set()
                except Exception:
                    pass

            # 3 sondes DNS parallèles — la première qui répond suffit
            probes = [
                threading.Thread(target=_probe, args=("8.8.8.8",      53), daemon=True),
                threading.Thread(target=_probe, args=("1.1.1.1",      53), daemon=True),
                threading.Thread(target=_probe, args=("208.67.222.222", 53), daemon=True),
            ]
            for p in probes:
                p.start()

            _found.wait(timeout=2.0)

            cls._internet_cache      = _result[0]
            cls._internet_cache_time = _time.monotonic()
            return cls._internet_cache

    @classmethod
    def active_backend(cls) -> str:
        has_net = cls.check_internet()
        mode    = cls.PREFERRED_BACKEND.lower()
        if mode == "online":
            return "online" if (has_net and cls.any_ai_ok()) else "unavailable"
        if mode == "offline":
            return "offline" if cls.offline_ok() else "local_heuristic"
        if has_net and cls.any_ai_ok():
            return "online"
        if cls.offline_ok():
            return "offline"
        return "local_heuristic"

    @classmethod
    def model_path(cls, name: str):
        paths = {
            "plant_disease": cls.MODELS_DIR / "plant_disease" / "model.pth",
            "plant_rf":      cls.MODELS_DIR / "plant_disease" / "model_rf.pkl",
            "soil":          cls.MODELS_DIR / "soil"          / "model.pkl",
            "soil_rf":       cls.MODELS_DIR / "soil"          / "model_soil.pkl",
            "yolo":          cls.MODELS_DIR / "yolo"          / "best.pt",
            "vit":           cls.MODELS_DIR / "vit"           / "pytorch_model.bin",
        }
        p = paths.get(name)
        return str(p) if p and p.exists() else None

    #  FAO — Données online (FAOSTAT API v1) + offline local + cache JSON

    @classmethod
    def _fao_cache_path(cls) -> Path:
        # La création est faite dans _save_fao_cache_to_disk() avant écriture
        return cls.MODELS_DIR / "fao_cache.json"

    @classmethod
    def _load_fao_cache_from_disk(cls):
        """Charge le cache FAO depuis le disque une seule fois par session."""
        if cls._fao_cache_loaded:
            return
        cache_file = cls._fao_cache_path()
        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    cls._fao_cache = json.load(f)
                print(f"  📊 Cache FAO chargé ({len(cls._fao_cache)} cultures)")
            except Exception as e:
                print(f"  ⚠️ Cache FAO illisible : {e}")
                cls._fao_cache = {}
        cls._fao_cache_loaded = True

    @classmethod
    def _save_fao_cache_to_disk(cls):
        """Persiste le cache FAO sur disque (JSON) — crée le dossier si nécessaire."""
        try:
            if not cls._create_models_dir():
                return
            cache_file = cls._fao_cache_path()
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(cls._fao_cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"  ⚠️ Sauvegarde cache FAO échouée : {e}")

    @classmethod
    def _fetch_fao_yield_online(cls, crop: str) -> dict:
        """
        Récupère les rendements depuis l'API FAOSTAT QCL.
          Element 5419 = Yield (hg/ha)
          Area    26   = Sub-Saharan Africa
        Retourne un dict {baseline, potential, regional, source} ou None.
        """
        item_code = _FAO_ITEM_CODES.get(crop)
        if not item_code:
            return None

        url = "https://fenixservices.fao.org/faostat/api/v1/en/data/QCL"
        params = {
            "item_code":    item_code,
            "element_code": "5419",
            "area_code":    "26",
            "year":         "2019,2020,2021,2022,2023",
            "output_type":  "objects",
            "download":     "false",
        }

        try:
            import requests
            # Évite le UserWarning de timeout sur réseau lent sans bloquer l'UI
            resp = requests.get(url, params=params, timeout=(3, 6))
            resp.raise_for_status()
            data = resp.json()

            values = []
            for item in data.get("data", []):
                try:
                    val = float(str(item.get("Value", "0")).replace(",", ""))
                    if val > 0:
                        values.append(val)
                except (ValueError, TypeError):
                    continue

            if not values:
                return None

            # hg/ha → T/ha  (1 T/ha = 10 000 hg/ha)
            avg_hgha = sum(values) / len(values)
            max_hgha = max(values)
            baseline_t  = round(avg_hgha / 10_000, 2)
            potential_t = round(max_hgha / 10_000 * 1.5, 2)   # potentiel = max historique × 1.5
            regional_t  = round(baseline_t * 0.85, 2)

            # Plancher = 50 % des données locales (sanity check)
            local = _FAO_YIELDS_LOCAL.get(crop, {})
            baseline_t  = max(baseline_t,  local.get("baseline",  baseline_t)  * 0.5)
            potential_t = max(potential_t, local.get("potential", potential_t) * 0.5)

            return {
                "baseline":  baseline_t,
                "potential": potential_t,
                "regional":  regional_t,
                "source":    f"FAOSTAT API ({len(values)} année(s))",
                "years":     len(values),
            }

        except Exception as e:
            # Ne pas polluer la console avec un warning inutile
            import sys
            err_str = str(e)
            # Afficher seulement si ce n'est pas un simple timeout réseau
            if "timed out" not in err_str.lower() and "timeout" not in err_str.lower():
                print(f"  ⚠️ FAOSTAT API ({crop}) : {e}", file=sys.stderr)
            return None

    @classmethod
    def get_fao_yield(cls, crop: str) -> dict:
        """
        Retourne les données de rendement FAO pour une culture.

        Priorité :
          1. Cache mémoire  (instantané)
          2. En ligne -> API FAOSTAT -> cache disque
          3. Hors ligne / échec -> données locales embarquées
        """
        # re-vérification dans lock pour thread-safety au 1er appel concurrent.
        if not cls._fao_cache_loaded:
            with cls._fao_lock:
                cls._load_fao_cache_from_disk()

        cache_key = f"fao_{crop}"

        # 1. Cache mémoire (accès sans lock — dict read est thread-safe en CPython)
        if cache_key in cls._fao_cache:
            return cls._fao_cache[cache_key]

        with cls._fao_lock:
            # Re-check après acquisition du lock (un autre thread a pu peupler le cache)
            if cache_key in cls._fao_cache:
                return cls._fao_cache[cache_key]

            # 2. Online
            if cls.check_internet():
                result = cls._fetch_fao_yield_online(crop)
                if result:
                    cls._fao_cache[cache_key] = result
                    cls._save_fao_cache_to_disk()
                    print(f"  ✅ FAO online ({crop}) : {result['baseline']} T/ha — {result['source']}")
                    return result

            # 3. Local fallback
            local = _FAO_YIELDS_LOCAL.get(crop, _FAO_YIELDS_LOCAL["Autre"])
            result_local = {**local, "source": "Données locales FAO embarquées"}
            cls._fao_cache[cache_key] = result_local
            return result_local

    @classmethod
    def get_crop_requirements(cls, crop: str) -> dict:
        return cls.CROP_REQUIREMENTS.get(crop, {})

    @classmethod
    def validate_and_report(cls) -> dict:
        report = {
            "gemini_key":   bool(cls.GEMINI_API_KEY  and len(cls.GEMINI_API_KEY)  > 10),
            "openai_key":   bool(cls.OPENAI_API_KEY  and len(cls.OPENAI_API_KEY)  > 10),
            "weather_key":  bool(cls.OPENWEATHER_API_KEY and len(cls.OPENWEATHER_API_KEY) > 10),
            "plant_model":  (cls.MODELS_DIR / "plant_disease" / "model_rf.pkl").exists(),
            "soil_model":   (cls.MODELS_DIR / "soil" / "model_soil.pkl").exists(),
            "plant_csv":    False,
            "soil_csv":     False,
            "openvino":     False,
            "version":      cls.APP_VERSION,
            "app_name":     cls.APP_NAME,
        }
        #  OpenVINO vérifié dans un thread avec timeout
        # certains pilotes GPU. On limite à 3s pour ne pas bloquer le splash.
        _ov_result = [False]
        def _check_openvino():
            try:
                _ov_result[0] = cls.openvino_ok()
            except Exception:
                pass
        _ov_thread = threading.Thread(target=_check_openvino, daemon=True)
        _ov_thread.start()
        _ov_thread.join(timeout=3.0)
        report["openvino"] = _ov_result[0]

        report["online_ready"]  = report["gemini_key"] or report["openai_key"]
        report["offline_ready"] = report["plant_model"] or report["plant_csv"]
        report["cross_mode"]    = report["gemini_key"] and report["openai_key"]
        return report