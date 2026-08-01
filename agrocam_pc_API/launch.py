#!/usr/bin/env python3
"""
launch.py — AgroCam IA v5.4
"""
import sys
import importlib.util
from pathlib import Path

# Protection multiprocessing (DOIT être avant tout import lourd)
import multiprocessing
multiprocessing.freeze_support()

# Suppression warning PyInstaller "Failed to remove temporary directory" ────
import warnings as _w
import os as _os

def _suppress_mei_warning():
    # Niveau 1 : filtre warnings standard
    _w.filterwarnings('ignore', message=r'.*Failed to remove temporary directory.*')
    _w.filterwarnings('ignore', message=r'.*_MEI.*')

    # Niveau 2 : patch showwarning pour bloquer l'affichage Qt/dialog
    _orig_sw = _w.showwarning
    def _filtered_sw(msg, cat, fn, ln, file=None, line=None):
        s = str(msg)
        if 'Failed to remove' in s or '_MEI' in s or 'temporary directory' in s:
            return
        _orig_sw(msg, cat, fn, ln, file, line)
    _w.showwarning = _filtered_sw

    # Niveau 3 : nettoyage préventif des anciens dossiers _MEI
    if getattr(_sys_ref, 'frozen', False) and _sys_ref.platform == 'win32':
        import tempfile, shutil, threading
        current = getattr(_sys_ref, '_MEIPASS', None)
        def _do_cleanup():
            try:
                from pathlib import Path as _P
                for d in _P(tempfile.gettempdir()).iterdir():
                    try:
                        if d.is_dir() and d.name.startswith('_MEI') and str(d) != current:
                            shutil.rmtree(str(d), ignore_errors=True)
                    except Exception:
                        pass
            except Exception:
                pass
        threading.Thread(target=_do_cleanup, daemon=True, name='mei_cleanup').start()

import sys as _sys_ref
_suppress_mei_warning()
del _sys_ref


#Dépendances MINIMALES
CORE_REQUIRED = [
    ("PyQt5",    "PyQt5",         "Interface graphique — pip install PyQt5"),
    ("PIL",      "Pillow",        "Images — pip install Pillow"),
    ("numpy",    "numpy",         "Calculs — pip install numpy"),
    ("dotenv",   "python-dotenv", "Configuration variables — pip install python-dotenv"),
    ("requests", "requests",      "Requêtes HTTP — pip install requests"),
]

OPTIONAL_PACKAGES = [
    ("google.genai", "google-genai",   "Analyse IA Gemini (en ligne)"),
    ("openai",       "openai",         "Analyse IA OpenAI (en ligne)"),
    ("sklearn",      "scikit-learn",   "Modèles ML locaux"),
    ("joblib",       "joblib",         "Sauvegarde modèles ML"),
    ("cv2",          "opencv-python",  "Traitement image avancé"),
    ("reportlab",    "reportlab",      "Export PDF"),
    ("matplotlib",   "matplotlib",     "Graphiques"),
    ("pandas",       "pandas",         "Lecture CSV"),
]

HEAVY_OPTIONAL = [
    ("openvino",    "openvino",    "OpenVINO — inférence MobileNetV2 ONNX (recommandé)"),
    ("onnxruntime", "onnxruntime", "ONNX Runtime — alternative légère"),
]


def _can_import(module_name: str) -> bool:
    """Vérifie si un module est importable SANS le charger (aucun effet de bord)."""
    try:
        spec = importlib.util.find_spec(module_name.split(".")[0])
        return spec is not None
    except (ModuleNotFoundError, ValueError):
        return False


def _show_error_dialog(message: str):
    """Affiche une boîte d'erreur Qt visible même en mode console=False."""
    try:
        from PyQt5.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        box = QMessageBox()
        box.setIcon(QMessageBox.Critical)
        box.setWindowTitle("AgroCam IA — Erreur de démarrage")
        box.setText(message)
        box.exec_()
    except Exception:
        try:
            import datetime
            if getattr(sys, "frozen", False):
                log_path = Path(sys.executable).parent / "agrocam_error.log"
            else:
                log_path = Path(__file__).parent / "agrocam_error.log"
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{datetime.datetime.now()}] {message}\n")
        except Exception:
            pass

#  OPTIMISATION
def check_deps_fast() -> bool:
    """
    Vérification des dépendances CORE
    """
    missing_core = []
    for import_name, pip_spec, description in CORE_REQUIRED:
        if not _can_import(import_name):
            missing_core.append((pip_spec, description))

    if missing_core:
        _show_error_dialog(
            "Dépendances manquantes :\n" +
            "\n".join(f"  pip install {p}" for p, _ in missing_core)
        )
        return False
    return True


def create_env():
    """Crée le fichier .env minimal si absent."""
    if getattr(sys, "frozen", False):
        env = Path(sys.executable).parent / ".env"
    else:
        env = Path(__file__).parent / ".env"
    if not env.exists():
        env.write_text(
            "GEMINI_API_KEY=\n"
            "OPENAI_API_KEY=\n"
            "OPENWEATHER_API_KEY=\n"
            "PREFERRED_BACKEND=auto\n",
            encoding="utf-8",
        )


def _hide_console():
    """
    Masque la fenêtre console PowerShell/cmd sur Windows.
    Sans effet sur Linux/macOS.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass

#  OPTIMISATION 2 : SplashScreen affichée IMMÉDIATEMENT

class SplashScreen:
    """
    Splash screen de démarrage AgroCam IA avec barre de progression.
    S'utilise comme context manager : with SplashScreen() as splash
    """

    def __init__(self):
        self._app    = None
        self._splash = None
        self._label  = None
        self._bar    = None
        self._step   = 0
        self._total  = 8

    def __enter__(self):
        try:
            from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout,
                                          QLabel, QProgressBar)
            from PyQt5.QtCore    import Qt
            from PyQt5.QtGui     import QFont

            # Créer ou récupérer l'application Qt
            self._app = QApplication.instance() or QApplication(sys.argv)

            BG        = "#0F1923"
            ACCENT    = "#2ECC71"
            TEXT      = "#ECF0F1"
            TEXT2     = "#7F8C8D"
            BAR_BG    = "#1E2D3D"

            w = QWidget()
            w.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
            w.setFixedSize(520, 340)
            w.setAttribute(Qt.WA_TranslucentBackground, False)
            w.setStyleSheet(f"""
                QWidget {{
                    background-color: {BG};
                    border: 2px solid {ACCENT};
                    border-radius: 16px;
                }}
            """)

            lay = QVBoxLayout(w)
            lay.setContentsMargins(40, 36, 40, 36)
            lay.setSpacing(0)

            lbl_icon = QLabel("🌿")
            lbl_icon.setFont(QFont("Segoe UI Emoji", 52))
            lbl_icon.setAlignment(Qt.AlignCenter)
            lbl_icon.setStyleSheet(f"color:{ACCENT}; background:transparent; border:none;")
            lay.addWidget(lbl_icon)

            lay.addSpacing(8)

            lbl_title = QLabel("AgroCam IA")
            lbl_title.setFont(QFont("Segoe UI", 28, QFont.Bold))
            lbl_title.setAlignment(Qt.AlignCenter)
            lbl_title.setStyleSheet(f"color:{TEXT}; background:transparent; border:none;")
            lay.addWidget(lbl_title)

            lbl_sub = QLabel("Analyse Agricole par Intelligence Artificielle")
            lbl_sub.setFont(QFont("Segoe UI", 11))
            lbl_sub.setAlignment(Qt.AlignCenter)
            lbl_sub.setStyleSheet(f"color:{TEXT2}; background:transparent; border:none;")
            lay.addWidget(lbl_sub)

            # Version lue sans importer Config (évite import lourd au premier cycle)
            try:
                from config import Config as _Cfg
                ver_str = f"v{_Cfg.APP_VERSION}  •  FAO FAOSTAT"
            except Exception:
                ver_str = "v5.4  •  FAO FAOSTAT"
            lbl_ver = QLabel(ver_str)
            lbl_ver.setFont(QFont("Segoe UI", 9))
            lbl_ver.setAlignment(Qt.AlignCenter)
            lbl_ver.setStyleSheet(f"color:{ACCENT}; background:transparent; border:none;")
            lay.addWidget(lbl_ver)

            lay.addSpacing(28)

            self._bar = QProgressBar()
            self._bar.setRange(0, 100)
            self._bar.setValue(0)
            self._bar.setTextVisible(False)
            self._bar.setFixedHeight(10)
            self._bar.setStyleSheet(f"""
                QProgressBar {{
                    background-color: {BAR_BG};
                    border-radius: 5px;
                    border: none;
                }}
                QProgressBar::chunk {{
                    background-color: {ACCENT};
                    border-radius: 5px;
                }}
            """)
            lay.addWidget(self._bar)

            lay.addSpacing(10)

            self._label = QLabel("Démarrage…")
            self._label.setFont(QFont("Segoe UI", 10))
            self._label.setAlignment(Qt.AlignCenter)
            self._label.setStyleSheet(f"color:{TEXT2}; background:transparent; border:none;")
            lay.addWidget(self._label)

            lay.addSpacing(12)

            lbl_footer = QLabel("Cameroun · Afrique sub-saharienne · FAO FAOSTAT 2022-2023")
            lbl_footer.setFont(QFont("Segoe UI", 8))
            lbl_footer.setAlignment(Qt.AlignCenter)
            lbl_footer.setStyleSheet(f"color:{TEXT2}; background:transparent; border:none;")
            lay.addWidget(lbl_footer)

            screen = self._app.primaryScreen().geometry()
            w.move(
                screen.center().x() - w.width() // 2,
                screen.center().y() - w.height() // 2,
            )

            self._splash = w
            w.show()
            # OPTIMISATION : un seul processEvents() pour rendre le splash visible
            self._app.processEvents()

        except Exception as e:
            print(f"⚠️  Splash screen non disponible : {e}")
            self._splash = None

        return self

    def update(self, message: str, step: int = None):
        """Met à jour le message et la progression."""
        if self._splash is None:
            print(f"  → {message}")
            return
        try:
            if step is not None:
                self._step = step
            else:
                self._step += 1
            pct = min(100, int(self._step / self._total * 100))
            self._bar.setValue(pct)
            self._label.setText(message)
            # OPTIMISATION : processEvents uniquement si nécessaire (pas de sleep)
            self._app.processEvents()
        except Exception:
            pass

    def finish(self):
        """Ferme le splash screen proprement."""
        if self._splash is None:
            return
        try:
            self._bar.setValue(100)
            self._label.setText("✅  Chargement terminé !")
            self._app.processEvents()
            from PyQt5.QtCore import QThread
            QThread.msleep(300)   # réduit de 400ms → 300ms
            self._splash.close()
            self._splash = None
        except Exception:
            pass

    def __exit__(self, *args):
        self.finish()

#  validate_fast() — rapport de config rapide sans réseau ni thread

def validate_fast() -> dict:
    """
    Rapport de config IMMÉDIAT sans réseau ni thread.
    Ne vérifie que : présence des clés API (string), modèles .pkl/.pth existants.
    """
    try:
        from config import Config
        models_dir = Config.MODELS_DIR
        return {
            "gemini_key":    bool(Config.GEMINI_API_KEY  and len(Config.GEMINI_API_KEY)  > 10),
            "openai_key":    bool(Config.OPENAI_API_KEY  and len(Config.OPENAI_API_KEY)  > 10),
            "weather_key":   bool(Config.OPENWEATHER_API_KEY and len(Config.OPENWEATHER_API_KEY) > 10),
            "plant_model":   (models_dir / "plant_disease" / "model_rf.pkl").exists(),
            "soil_model":    (models_dir / "soil" / "model_soil.pkl").exists(),
            "openvino":      False,
            "version":       Config.APP_VERSION,
            "app_name":      Config.APP_NAME,
            "online_ready":  bool(Config.GEMINI_API_KEY or Config.OPENAI_API_KEY),
            "offline_ready": (models_dir / "plant_disease" / "model_rf.pkl").exists(),
            "cross_mode":    bool(Config.GEMINI_API_KEY and Config.OPENAI_API_KEY),
        }
    except Exception:
        return {
            "gemini_key": False, "openai_key": False, "online_ready": False,
            "offline_ready": False, "openvino": False,
            "version": "5.4", "app_name": "AgroCam IA", "cross_mode": False,
        }

#  Point d'entrée principal

def _ask_language() -> str:
    """
    Affiche un dialogue de choix de langue À CHAQUE DÉMARRAGE.
    """
    import os
    from pathlib import Path

    lang_file = Path(sys.executable).parent / ".agrocam_lang" \
                if getattr(sys, "frozen", False) \
                else Path(__file__).resolve().parent / ".agrocam_lang"

    # Lire le choix précédent (pour pré-sélection visuelle)
    saved = "fr"
    if lang_file.exists():
        try:
            saved = lang_file.read_text(encoding="utf-8").strip()
            if saved not in ("fr", "en"):
                saved = "fr"
        except Exception:
            saved = "fr"

    try:
        from PyQt5.QtWidgets import (QApplication, QDialog, QVBoxLayout,
                                      QHBoxLayout, QPushButton, QLabel,
                                      QFrame)
        from PyQt5.QtCore import Qt
        from PyQt5.QtGui  import QFont, QColor

        _app = QApplication.instance() or QApplication(sys.argv)

        #Dialog principal
        dlg = QDialog()
        dlg.setWindowTitle("AgroCam IA")
        dlg.setFixedSize(480, 360)
        dlg.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.FramelessWindowHint)

        # Fond global blanc cassé moderne
        dlg.setStyleSheet("""
            QDialog {
                background: #F0F4F0;
                border-radius: 16px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
        """)

        main_lay = QVBoxLayout(dlg)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        #Bandeau supérieur vert
        banner = QFrame()
        banner.setFixedHeight(110)
        banner.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #1A5C35,
                    stop:1 #2D7A4F
                );
                border-radius: 0px;
            }
        """)
        banner_lay = QVBoxLayout(banner)
        banner_lay.setContentsMargins(0, 18, 0, 18)
        banner_lay.setAlignment(Qt.AlignCenter)

        lbl_icon = QLabel("🌿")
        lbl_icon.setFont(QFont("Segoe UI", 34))
        lbl_icon.setAlignment(Qt.AlignCenter)
        lbl_icon.setStyleSheet("color:#FFFFFF; background:transparent; border:none;")
        banner_lay.addWidget(lbl_icon)

        lbl_appname = QLabel("AgroCam IA")
        lbl_appname.setFont(QFont("Segoe UI", 16, QFont.Bold))
        lbl_appname.setAlignment(Qt.AlignCenter)
        lbl_appname.setStyleSheet("color:#FFFFFF; background:transparent; border:none; letter-spacing:1px;")
        banner_lay.addWidget(lbl_appname)

        main_lay.addWidget(banner)

        # Corps blanc
        body = QFrame()
        body.setStyleSheet("QFrame { background:#F0F4F0; border:none; }")
        body_lay = QVBoxLayout(body)
        body_lay.setContentsMargins(36, 28, 36, 28)
        body_lay.setSpacing(20)

        # Sous-titre
        sub = QLabel("Choose your language  /  Choisissez votre langue")
        sub.setFont(QFont("Segoe UI", 11))
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("color:#52695A; background:transparent; border:none;")
        body_lay.addWidget(sub)

        # Ligne de boutons
        row = QHBoxLayout()
        row.setSpacing(20)

        chosen = [saved]

        # Style bouton actif (pré-sélectionné)
        def _btn_style(lang: str, is_selected: bool) -> str:
            if lang == "fr":
                bg_sel, bg_def = "#2D7A4F", "#FFFFFF"
                txt_sel, txt_def = "#FFFFFF", "#1C2B1C"
                border_sel = "#2D7A4F"
            else:
                bg_sel, bg_def = "#1A56A0", "#FFFFFF"
                txt_sel, txt_def = "#FFFFFF", "#1C2B1C"
                border_sel = "#1A56A0"

            bg  = bg_sel  if is_selected else bg_def
            txt = txt_sel if is_selected else txt_def
            bdr = border_sel if is_selected else "#B8CCBC"
            bw  = "2px" if is_selected else "1.5px"

            return f"""
                QPushButton {{
                    background: {bg};
                    color: {txt};
                    border: {bw} solid {bdr};
                    border-radius: 12px;
                    padding: 18px 10px;
                    font-size: 15px;
                    font-weight: bold;
                    font-family: 'Segoe UI';
                    min-width: 160px;
                }}
                QPushButton:hover {{
                    background: {'#245F3D' if lang == 'fr' else '#1245A0'};
                    color: #FFFFFF;
                    border-color: {'#245F3D' if lang == 'fr' else '#1245A0'};
                }}
                QPushButton:pressed {{
                    background: {'#1A4A2E' if lang == 'fr' else '#0D3580'};
                    color: #FFFFFF;
                }}
            """

        btn_fr = QPushButton("🇫🇷   Français")
        btn_fr.setFont(QFont("Segoe UI", 14, QFont.Bold))
        btn_fr.setMinimumHeight(68)
        btn_fr.setCursor(Qt.PointingHandCursor)
        btn_fr.setStyleSheet(_btn_style("fr", saved == "fr"))

        btn_en = QPushButton("🇬🇧   English")
        btn_en.setFont(QFont("Segoe UI", 14, QFont.Bold))
        btn_en.setMinimumHeight(68)
        btn_en.setCursor(Qt.PointingHandCursor)
        btn_en.setStyleSheet(_btn_style("en", saved == "en"))

        def _pick(lang: str):
            chosen[0] = lang
            # Mettre à jour les styles pour refléter la sélection
            btn_fr.setStyleSheet(_btn_style("fr", lang == "fr"))
            btn_en.setStyleSheet(_btn_style("en", lang == "en"))
            try:
                lang_file.write_text(lang, encoding="utf-8")
            except Exception:
                pass
            # Confirmer après un court délai pour que l'utilisateur voie la sélection
            from PyQt5.QtCore import QTimer
            QTimer.singleShot(150, dlg.accept)

        btn_fr.clicked.connect(lambda: _pick("fr"))
        btn_en.clicked.connect(lambda: _pick("en"))

        row.addWidget(btn_fr)
        row.addWidget(btn_en)
        body_lay.addLayout(row)

        # Note de bas de page
        note = QLabel("✓  Votre choix est mémorisé  /  Your choice is saved")
        note.setFont(QFont("Segoe UI", 9))
        note.setAlignment(Qt.AlignCenter)
        note.setStyleSheet("color:#8FA898; background:transparent; border:none;")
        body_lay.addWidget(note)

        main_lay.addWidget(body)

        # Centrer sur l'écran
        try:
            screen = _app.primaryScreen().geometry()
            dlg.move(
                screen.center().x() - dlg.width() // 2,
                screen.center().y() - dlg.height() // 2,
            )
        except Exception:
            pass

        dlg.exec_()
        return chosen[0]

    except Exception:
        return saved   # Fallback silencieux sur le dernier choix


def main():
    if sys.version_info < (3, 8):
        _show_error_dialog(
            f"Python 3.8 minimum requis.\n"
            f"Version détectée : Python {sys.version_info.major}.{sys.version_info.minor}"
        )
        sys.exit(1)

    _hide_console()

    if not check_deps_fast():
        sys.exit(1)

    create_env()

    # Langue par défaut : français (sera mise à jour après connexion)
    _chosen_lang = "fr"

    #  Splash screen + chargement progressif
    _en = False   # sera mis à jour après authentification

    with SplashScreen() as splash:

        # ÉTAPE 1 — Config
        splash.update("🔍  Loading configuration…" if _en else "🔍  Chargement de la configuration…", step=1)
        report = validate_fast()

        # ÉTAPE 2 — Numpy
        splash.update("🗂️  Loading calculation modules…" if _en else "🗂️  Chargement des modules de calcul…", step=2)
        try:
            import numpy  # noqa
        except Exception:
            pass

        # ÉTAPE 3 — styles + i18n
        splash.update("🎨  Preparing interface…" if _en else "🎨  Préparation de l'interface…", step=3)
        try:
            from styles import APP_SETTINGS  # noqa
            from i18n   import I18n          # noqa
            I18n.set_language(_chosen_lang)
            APP_SETTINGS.language = _chosen_lang
        except Exception:
            pass

        # ÉTAPE 4 — sklearn en arrière-plan
        splash.update("🧠  Preparing ML models…" if _en else "🧠  Préparation des modèles ML…", step=4)
        import threading as _threading
        def _preload_sklearn():
            try:
                import sklearn
                import joblib
            except Exception:
                pass
        _threading.Thread(target=_preload_sklearn, daemon=True).start()

        # ÉTAPE 5 — Connexion réseau
        splash.update("🌐  Checking connection…" if _en else "🌐  Vérification de la connexion…", step=5)
        _inet_result = [False]
        def _check_inet():
            try:
                import socket
                socket.setdefaulttimeout(3)
                socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
                _inet_result[0] = True
            except Exception:
                pass
        import threading as _threading2
        _t_inet = _threading2.Thread(target=_check_inet, daemon=True)
        _t_inet.start()
        _t_inet.join(timeout=4.0)
        report["inet_online"] = _inet_result[0]

        if report.get("inet_online") and report.get("online_ready"):
            _bk = 'Gemini+OpenAI' if report.get('cross_mode') else 'Gemini/OpenAI'
            splash.update(
                f"✅  Online — Backend {_bk} ready" if _en else
                f"✅  En ligne — Backend {_bk} prêt",
                step=5,
            )
        elif report.get("inet_online"):
            splash.update("🌐  Internet connection detected" if _en else "🌐  Connexion Internet détectée", step=5)
        else:
            splash.update("💾  Offline mode active" if _en else "💾  Mode hors-ligne activé", step=5)

        # ÉTAPE 6
        splash.update("📊  Finalizing…" if _en else "📊  Finalisation…", step=6)

        # ÉTAPE 7
        splash.update("⚙️  Loading Qt interface…" if _en else "⚙️  Chargement de l'interface Qt…", step=7)
        try:
            from PyQt5.QtWidgets import QMainWindow, QWidget
            from auth_dialog import AuthDialog, AuthSession
        except Exception:
            pass

        # ÉTAPE 8 — Résolution du dossier racine
        splash.update("🚀  Launching…" if _en else "🚀  Lancement…", step=8)

        # Résolution du dossier racine
        if getattr(sys, "frozen", False):
            _app_dir = Path(sys.executable).parent
        else:
            _app_dir = Path(__file__).resolve().parent

        _app_dir_str = str(_app_dir)
        if _app_dir_str not in sys.path:
            sys.path.insert(0, _app_dir_str)

        # Lancer l'application principale
        try:
            from PyQt5.QtWidgets import QApplication
            from PyQt5.QtCore    import Qt
            import importlib.util as _ilu

            _mw_path = _app_dir / "main_window.py"

            if getattr(sys, "frozen", False) or not _mw_path.exists():
                import main_window as _mw_mod
            else:
                _spec = _ilu.spec_from_file_location(
                    "main_window", str(_mw_path),
                    submodule_search_locations=[]
                )
                _mw_mod = _ilu.module_from_spec(_spec)
                sys.modules["main_window"] = _mw_mod
                _spec.loader.exec_module(_mw_mod)

            AgroIAApp = _mw_mod.AgroIAApp
            MWConfig  = _mw_mod.Config

            # Fermer le splash AVANT d'afficher l'interface d'authentification
            splash.finish()

            existing_app = QApplication.instance()
            if existing_app is None:
                existing_app = QApplication(sys.argv)

            existing_app.setApplicationName(MWConfig.APP_NAME)
            try:
                existing_app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
                existing_app.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
            except Exception:
                pass

            # Fermer le splash avant l'auth
            splash.finish()

            # ── Orchestrateur : gère auth → appli → déconnexion → auth ─────
            from auth_dialog import AuthDialog, AuthSession, AppOrchestrator
            from i18n   import I18n
            from styles import APP_SETTINGS

            def _apply_user_lang():
                """Applique la langue du profil utilisateur connecté."""
                try:
                    sess = AuthSession.get()
                    lang = sess.user_lang if hasattr(sess, 'user_lang') else 'fr'
                    I18n.set_language(lang)
                    APP_SETTINGS.language = lang
                except Exception:
                    pass

            def _make_main_win():
                """Crée la fenêtre principale APRÈS connexion réussie."""
                _apply_user_lang()
                win = AgroIAApp()
                return win

            orch = AppOrchestrator(existing_app)
            orch.set_main_factory(_make_main_win)
            orch.start()
            sys.exit(existing_app.exec_())

        except ImportError as e:
            import traceback
            traceback.print_exc()
            _show_error_dialog(
                f"Erreur d'import :\n{e}\n\n"
                f"Dossier app : {_app_dir}\n"
                f"sys.path[0] : {sys.path[0] if sys.path else 'vide'}\n\n"
                f"Vérifiez que tous les .py sont présents à côté du .exe."
            )
            sys.exit(1)
        except Exception as e:
            import traceback
            traceback.print_exc()
            _show_error_dialog(f"Erreur au démarrage :\n{e}")
            sys.exit(1)


if __name__ == "__main__":
    main()