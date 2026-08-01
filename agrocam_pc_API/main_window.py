"""
main_window.py — AgroCam IA v5.2 — Interface PyQt5 complète et livrable
"""
import sys, os, csv, threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QScrollArea, QFileDialog, QMessageBox,
    QComboBox, QLineEdit, QSlider, QProgressBar, QGridLayout, QStackedWidget,
    QSizePolicy,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize
from PyQt5.QtGui  import QPixmap, QFont, QFontMetrics, QIcon

try:
    import warnings as _mpl_warnings
    import matplotlib
    matplotlib.use('Qt5Agg')
    # Supprimer les warnings "Glyph NNN missing from font" (emoji non supportés par DejaVu Sans)
    _mpl_warnings.filterwarnings(
        "ignore",
        message=r".*Glyph \d+ .* missing from font.*",
        category=UserWarning,
        module="matplotlib"
    )
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    MATPLOTLIB_OK = True
except Exception:
    MATPLOTLIB_OK = False

from config           import Config
from styles           import APP_SETTINGS, AppSettings, PALETTES, build_stylesheet, apply_responsive
from i18n             import I18n, setup_language
from gemini_client    import AIClient
from weather_client   import WeatherClient
from local_models     import LocalModelManager
from yield_prediction import YieldPredictor
from validators       import Validators
from gpu_utils        import gpu_status_line, get_gpu_info

# ── Authentification ─────────────────────────────────────────────────────────
try:
    from auth_dialog import AuthDialog, AuthSession, UserBadgeWidget, ensure_authenticated
    _HAS_AUTH = True
except ImportError:
    _HAS_AUTH = False

# ── Chatbot (import différé pour éviter blocage si manquant) ──────────────────
try:
    from agro_chatbot    import AgroChatbot
    from chatbot_widget  import ChatbotWidget
    _CHATBOT_OK = True
except ImportError:
    _CHATBOT_OK = False

#  Helpers globaux

def S() -> AppSettings: return APP_SETTINGS
def C() -> dict:         return APP_SETTINGS.colors
def t(key: str, **kwargs) -> str: return I18n.t(key, **kwargs)  # Raccourci traduction
def HT() -> str:         return "#000000" if APP_SETTINGS.is_light else "#FFFFFF"  # Hover text

def mk_lbl(text, size=None, bold=False, color=None, wrap=False) -> QLabel:
    w = QLabel(str(text))
    f = QFont(S().font_family, size or S().font_size_body)
    f.setBold(bold)
    w.setFont(f)
    # En l'absence de couleur explicite, utiliser la couleur de texte du thème actif
    effective_color = color or C()['text']
    st = f"background:transparent; border:none; color:{effective_color};"
    w.setStyleSheet(st)
    if wrap:
        w.setWordWrap(True)
    w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    return w

def mk_hline(color=None) -> QFrame:
    ln = QFrame(); ln.setFrameShape(QFrame.HLine); ln.setFixedHeight(1)
    ln.setStyleSheet(f"background:{color or C()['surface2']}; border:none; max-height:1px;")
    return ln

def mk_card(accent=False) -> QFrame:
    f = QFrame(); obj = "card_accent" if accent else "card"; f.setObjectName(obj)
    c = C()   # couleurs du thème courant
    border = c["accent"] if accent else c["surface2"]
    f.setStyleSheet(
        f"QFrame#{obj}{{background-color:{c['card_bg']};color:{c['text']};"
        f"border:1px solid {border};"
        f"border-radius:{S().card_radius}px;}}"
        f"QFrame#{obj} QLabel{{background:transparent;color:{c['text']};}}"
    )
    f.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    return f

class _ScrollInner(QWidget):
    """Widget interne d'une QScrollArea qui ne force jamais de largeur minimale."""
    def minimumSizeHint(self):
        h = super().minimumSizeHint()
        return QSize(0, h.height())
    def sizeHint(self):
        h = super().sizeHint()
        return QSize(0, h.height())

def mk_scroll_page():
    c     = C()   # lire les couleurs du thème actuel au moment de la construction
    outer = QWidget()
    outer.setObjectName("scroll_page_outer")
    ol    = QVBoxLayout(outer); ol.setContentsMargins(0,0,0,0); ol.setSpacing(0)
    sa    = QScrollArea(); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame)
    sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    sa.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
    sa.setStyleSheet(f"background:{c['bg']};border:none;")
    inner = _ScrollInner()
    inner.setObjectName("scroll_page_inner")
    inner.setStyleSheet(f"background:{c['bg']};")
    inner.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    # Marges et espacements adaptés à la taille d'écran
    pad = max(10, S().font_size_body + 4)
    lay   = QVBoxLayout(inner)
    lay.setContentsMargins(pad, pad, pad, pad)
    lay.setSpacing(max(6, S().font_size_body - 4))
    sa.setWidget(inner); ol.addWidget(sa)
    return outer, lay

def mk_badge(text, bg, fg="white") -> QLabel:
    lb = QLabel(f"  {text}  ")
    lb.setFont(QFont(S().font_family, S().font_size_body-2, QFont.Bold))
    lb.setStyleSheet(
        f"QLabel{{background:{bg};color:{fg};border-radius:5px;"
        f"padding:3px 8px;border:none;}}"
    )
    lb.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
    lb.setWordWrap(False)
    return lb

def mk_section(icon, title) -> QWidget:
    w = QWidget(); lay = QVBoxLayout(w)
    lay.setContentsMargins(0,0,0,6); lay.setSpacing(6)
    row = QHBoxLayout(); row.setSpacing(10)
    row.addWidget(mk_lbl(icon, S().font_size_title+4))
    row.addWidget(mk_lbl(title, S().font_size_title+2, True, C()["text"]))
    row.addStretch()
    lay.addLayout(row); lay.addWidget(mk_hline(C()["accent"]))
    return w


def mk_nav_btn(label: str, is_next: bool = True) -> QPushButton:
    """Bouton de navigation Précédent/Suivant avec hover dynamique et flèche visuelle."""
    c = C(); s = S()
    btn = QPushButton(label)
    btn.setMinimumHeight(44)
    btn.setFont(QFont(s.font_family, s.font_size_body + 1, QFont.Bold))
    btn.setCursor(Qt.PointingHandCursor)
    # Couleur texte hover : blanc en clair (sur fond vert), vert lime en sombre
    hover_fg = "#FFFFFF" if s.is_light else "#CCFF90"
    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: {c['surface2']};
            color: {c['text']};
            border: 1.5px solid {c['border']};
            border-radius: {s.btn_radius}px;
            padding: 8px 22px;
            font-weight: bold;
            font-size: {s.font_size_body + 1}px;
        }}
        QPushButton:hover {{
            background-color: {c['accent']};
            color: {hover_fg};
            border: 2px solid {c['highlight']};
        }}
        QPushButton:pressed {{
            background-color: {c['btn_hover']};
            color: {hover_fg};
            border: 2px solid {c['accent']};
        }}
    """)
    return btn

def mk_mini_stat(icon, value, label, color) -> QFrame:
    card = mk_card(accent=True); lay = QVBoxLayout(card)
    lay.setContentsMargins(12,10,12,10); lay.setSpacing(3)
    lay.setAlignment(Qt.AlignCenter)
    lay.addWidget(mk_lbl(icon, S().font_size_body+4))
    v = mk_lbl(str(value), S().font_size_section, True, color)
    v.setAlignment(Qt.AlignCenter)
    v.setWordWrap(True)
    v.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    lay.addWidget(v)
    lb = mk_lbl(label, S().font_size_body-2, False, C()["text2"])
    lb.setAlignment(Qt.AlignCenter)
    lb.setWordWrap(True)
    lb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    lay.addWidget(lb)
    return card

#  Workers QThread
class ConnCheckWorker(QThread):
    result   = pyqtSignal(bool)
    progress = pyqtSignal(str)

    # Compteur partagé entre instances — persiste entre les checks périodiques.
    # On ne bascule OFFLINE qu'après 2 échecs consécutifs (évite les faux-négatifs
    # sur micro-coupure < 15 s). On bascule ONLINE au 1er succès immédiatement.
    _fail_count = 0
    _CONFIRM_OFFLINE = 2   # nombre d'échecs consécutifs avant de déclarer offline

    def run(self):
        """
        5 sondes DNS/HTTP parallèles, timeout 2 s chacune.
        Résultat en < 300 ms si connecté, < 2.5 s si vraiment déconnecté.
        Logique :
          - 1 sonde réussit  → Online immédiat, compteur remis à 0
          - toutes échouent  → compteur + 1, offline seulement si compteur >= 2
        """
        import threading as _t
        import socket    as _s
        import time      as _tm

        self.progress.emit("🔄")

        _found  = _t.Event()
        _online = [False]

        def _probe_tcp(host, port):
            try:
                s = _s.create_connection((host, port), timeout=2.0)
                s.close()
                _online[0] = True
                _found.set()
            except Exception:
                pass

        def _probe_http(url):
            try:
                import urllib.request
                urllib.request.urlopen(url, timeout=2.0)
                _online[0] = True
                _found.set()
            except Exception:
                pass

        threads = [
            _t.Thread(target=_probe_tcp,  args=("8.8.8.8",       53),  daemon=True),
            _t.Thread(target=_probe_tcp,  args=("1.1.1.1",       53),  daemon=True),
            _t.Thread(target=_probe_tcp,  args=("208.67.222.222", 53), daemon=True),
            _t.Thread(target=_probe_tcp,  args=("9.9.9.9",       53),  daemon=True),
            _t.Thread(target=_probe_http, args=("http://connectivitycheck.gstatic.com/generate_204",), daemon=True),
        ]
        for th in threads:
            th.start()
        _found.wait(timeout=2.5)

        if _online[0]:
            # Succès → Online immédiat, compteur remis à zéro
            ConnCheckWorker._fail_count = 0
            result = True
        else:
            # Échec → incrémenter; déclarer offline seulement après confirmation
            ConnCheckWorker._fail_count += 1
            result = ConnCheckWorker._fail_count >= ConnCheckWorker._CONFIRM_OFFLINE

        # Synchroniser le cache Config
        try:
            Config._internet_cache      = _online[0]
            Config._internet_cache_time = _tm.monotonic()
        except Exception:
            pass

        self.result.emit(result)

class WeatherWorker(QThread):
    done  = pyqtSignal(dict, list)
    error = pyqtSignal(str)
    def __init__(self, client, city):
        super().__init__(); self._c, self._city = client, city
    def run(self):
        cur  = self._c.get_current(city=self._city)
        fore = self._c.get_forecast(city=self._city, days=14)
        if cur.get("success"): self.done.emit(cur, fore)
        else: self.error.emit(cur.get("error","Erreur météo"))

class OnlineAnalysisWorker(QThread):
    done     = pyqtSignal(dict)
    error    = pyqtSignal(str)
    progress = pyqtSignal(str)
    def __init__(self, ai_client, plant_path, soil_path, weather_data, crop):
        super().__init__()
        self.ai = ai_client
        self.plant_path = plant_path
        self.soil_path = soil_path
        self.weather_data = weather_data
        self.crop = crop

    def run(self):
        try:
            if self.ai.is_cross_mode():
                self.progress.emit("🔀 Interrogation simultanée Gemini + OpenAI…")
            else:
                from i18n import I18n as _I18n
                self.progress.emit(f"🌐 {_I18n.t('analysis_provider', prov=self.ai.get_provider().upper())}")

            result = self.ai.analyze_both(
                self.plant_path, self.soil_path,
                self.weather_data, self.crop
            )
            if isinstance(result, dict):
                result["crop_params"] = self.crop
            self.done.emit(result if isinstance(result, dict) else {})
        except Exception as e:
            self.error.emit(str(e))

class LocalAnalysisWorker(QThread):
    done  = pyqtSignal(dict)
    error = pyqtSignal(str)
    def __init__(self, local_model, plant_path, soil_path, weather=None, crop_params=None):
        super().__init__()
        self.local = local_model
        self.plant_path = plant_path
        self.soil_path = soil_path
        self.weather = weather or {}
        self.crop_params = crop_params or {}

    def run(self):
        try:
            result = self.local.analyze_both(
                self.plant_path, self.soil_path,
                weather=self.weather, crop_params=self.crop_params
            )
            self.done.emit(result if isinstance(result, dict) else {})
        except Exception as e:
            self.error.emit(str(e))


class TrainModelWorker(QThread):
    done         = pyqtSignal(dict)
    progress     = pyqtSignal(str)
    progress_pct = pyqtSignal(int)   # 0..100 pour la barre de progression
    error        = pyqtSignal(str)

    def __init__(self, local_model, plant_csv: str, soil_csv: str):
        super().__init__()
        self.local = local_model
        self.plant_csv = plant_csv
        self.soil_csv = soil_csv
        self._is_running = False

    def run(self):
        """Exécute l'entraînement des modèles locaux dans un thread dédié."""
        self._is_running = True

        try:
            self.progress.emit("⏳ Préparation de l'entraînement...")
            self.progress_pct.emit(5)

            if not self.plant_csv and not self.soil_csv:
                self.error.emit("Aucun fichier CSV spécifié")
                return

            if self.plant_csv and not os.path.exists(self.plant_csv):
                self.error.emit(f"Fichier CSV plante introuvable : {self.plant_csv}")
                return

            if self.soil_csv and not os.path.exists(self.soil_csv):
                self.error.emit(f"Fichier CSV sol introuvable : {self.soil_csv}")
                return

            self.progress_pct.emit(10)

            def _progress_cb(pct_float, msg):
                if self._is_running:
                    self.progress.emit(str(msg))
                    self.progress_pct.emit(min(98, int(pct_float * 100)))

            results = self.local.train_from_csv(
                plant_csv=self.plant_csv if self.plant_csv else None,
                soil_csv=self.soil_csv if self.soil_csv else None,
                progress_cb=_progress_cb,
                img_base_dir=getattr(self.local, '_img_base_dir', None),
            )

            self.progress_pct.emit(100)

            if self._is_running:
                self.done.emit(results if isinstance(results, dict) else {})

        except SystemExit:
            # Empêcher sys.exit() ou os._exit() d'un sous-module de fermer l'app
            if self._is_running:
                self.error.emit("Entraînement interrompu de manière inattendue.")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            if self._is_running:
                self.error.emit(f"Training error: {str(e)}")
        finally:
            self._is_running = False

    def stop(self):
        """Arrête proprement l'entraînement"""
        self._is_running = False

#  Widgets spéciaux
class ColorSwatch(QFrame):
    clicked = pyqtSignal(str)
    def __init__(self, color, size=34, parent=None):
        super().__init__(parent); self._color = color; self._sel = False
        self.setFixedSize(size, size); self.setCursor(Qt.PointingHandCursor)
        self.setObjectName("swatch"); self._refresh()
    def _refresh(self):
        bw = 3 if self._sel else 1
        bc = "#FFFFFF" if self._sel else "rgba(255,255,255,0.2)"
        self.setStyleSheet(
            f"QFrame#swatch{{background:{self._color};"
            f"border-radius:{self.width()//2}px;border:{bw}px solid {bc};}}"
        )
    def set_selected(self, v):
        self._sel = v; self._refresh()
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.clicked.emit(self._color)


class ImageDropZone(QLabel):
    image_selected = pyqtSignal(str)
    EXT = ('.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tif', '.tiff')

    def __init__(self, placeholder, parent=None):
        super().__init__(parent)
        self._ph = placeholder
        self.img_path = ""
        self.setMinimumSize(240, 190)
        self.setMaximumHeight(280)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAlignment(Qt.AlignCenter)
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setWordWrap(True)
        self._update_display()

    def _update_display(self):
        if self.img_path:
            pm = QPixmap(self.img_path)
            if not pm.isNull():
                self.setPixmap(pm.scaled(
                    max(self.width() - 10, 10),
                    max(self.height() - 10, 10),
                    Qt.KeepAspectRatio, Qt.SmoothTransformation
                ))
                c = C()
                self.setStyleSheet(
                    f"border:2px solid {c['highlight']}; "
                    f"border-radius:{S().card_radius}px;"
                )
                return
        super().clear()
        self.setText(f"📷\n\n{self._ph}\n\n" + t("img_click_drop"))
        self.setFont(QFont(S().font_family, S().font_size_body))
        c = C()
        self.setStyleSheet(
            f"border:2px dashed {c['accent']}; "
            f"border-radius:{S().card_radius}px; "
            f"background:{c['surface']}; color:{c['text2']};"
        )

    def clear(self):
        self.img_path = ""
        self._update_display()

    def set_image(self, path: str):
        self.img_path = path
        self._update_display()
        self.image_selected.emit(path)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            path, _ = QFileDialog.getOpenFileName(
                self, t("img_choose_dialog"), "",
                "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
            )
            if path:
                self.set_image(path)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for url in e.mimeData().urls():
            path = url.toLocalFile()
            if any(path.lower().endswith(ext) for ext in self.EXT):
                self.set_image(path)
                break

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.img_path:
            self._update_display()


class QuickAnalysisWorker(QThread):
    done = pyqtSignal(dict, dict)
    error = pyqtSignal(str)
    timeout = pyqtSignal()

    def __init__(self, ai, local, plant_path, soil_path, use_online):
        super().__init__()
        self.ai = ai
        self.local = local
        self.plant_path = plant_path
        self.soil_path = soil_path
        self.use_online = use_online
        self._is_running = False
        self._timeout_timer = None

    def run(self):
        """Exécute l'analyse rapide avec timeout et gestion d'erreurs"""
        self._is_running = True

        import threading as _threading
        self._timeout_timer = _threading.Timer(60.0, self._on_timeout)
        self._timeout_timer.daemon = True
        self._timeout_timer.start()

        try:
            plant_r = {}
            soil_r  = {}

            if self.use_online and self.ai and self.ai.is_available():
                # Mode en ligne
                result = self.ai.quick_analyze(self.plant_path, self.soil_path)
                if isinstance(result, tuple) and len(result) == 2:
                    plant_r, soil_r = result
                elif isinstance(result, dict):
                    plant_r = result.get('plant', {})
                    soil_r  = result.get('soil',  {})
            else:
                # Mode local
                if self.local:
                    if self.plant_path:
                        plant_r = self.local.analyze_plant(self.plant_path)
                    if self.soil_path:
                        soil_r  = self.local.analyze_soil(self.soil_path)

            plant_r = plant_r if isinstance(plant_r, dict) else {}
            soil_r  = soil_r  if isinstance(soil_r,  dict) else {}

            # Annuler le timer — analyse terminée avant timeout
            if self._timeout_timer:
                self._timeout_timer.cancel()

            if self._is_running:
                self.done.emit(plant_r, soil_r)

        except Exception as e:
            import traceback
            if self._timeout_timer:
                self._timeout_timer.cancel()
            if self._is_running:
                self.error.emit(f"Quick analysis error: {str(e)}")

        finally:
            self._is_running = False

    def _on_timeout(self):
        """Gère le timeout — appelé depuis threading.Timer (thread daemon)"""
        if self._is_running:
            self._is_running = False
            self.timeout.emit()
            self.error.emit("L'analyse a pris trop de temps (60 secondes max)")

    def stop(self):
        """Arrête proprement l'analyse"""
        self._is_running = False
        if self._timeout_timer:
            self._timeout_timer.cancel()

#  Application principale
class AgroIAApp(QMainWindow):

    _ai_initialized = pyqtSignal()
    logout_signal   = pyqtSignal()   # émis pour retourner à l'écran d'auth

    PAGE_IMAGES   = 0
    PAGE_PARAMS   = 1
    PAGE_WEATHER  = 2
    PAGE_DIAG     = 3
    PAGE_TREAT    = 4
    PAGE_PRED     = 5
    PAGE_SUIVI    = 6
    PAGE_SETTINGS = 7
    PAGE_CHATBOT  = 8
    PAGE_HISTORY  = 9

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{Config.APP_NAME}  v{Config.APP_VERSION}")
        self.setMinimumSize(1024, 700)
        self.setWindowIcon(QIcon("agro.ico"))

        # ── Démarrage maximisé (plein écran application) ─────────────────
        screen = QApplication.primaryScreen()
        if screen:
            geom = screen.availableGeometry()
            apply_responsive(geom.width(), geom.height())
            self.setGeometry(geom)
        else:
            self.resize(1360, 900)
        self.showMaximized()

        self._last_breakpoint = self._current_breakpoint()

        self._plant_path    = ""
        self._soil_path     = ""
        self._weather_data  = {}
        self._analysis      = {}
        self._is_online     = False
        self._w_worker      = None
        self._a_worker      = None
        self._q_worker      = None
        self._train_worker  = None
        self._plant_csv_path = ""
        self._soil_csv_path  = ""
        self._img_dir_path   = ""

        self._ai     = None          # Initialisé en arrière-plan (évite blocage hors-ligne)
        self._ai_ready = False
        self._weather = WeatherClient()
        self._local   = LocalModelManager()

        # ── Chatbot agronomique post-analyse ──────────────────────────────────
        self._chatbot: Optional['AgroChatbot'] = None
        self._chatbot_widget: Optional['ChatbotWidget'] = None
        if _CHATBOT_OK:
            try:
                self._chatbot = AgroChatbot(ai_client=None,
                                            lang=I18n.get_language())
            except Exception:
                self._chatbot = None

        # choisit librement ses fichiers via Réglages → Modèles locaux
        # (tout format : CSV, TSV, XLSX, JSON, JSONL, Parquet, ImageFolder)

        self.setStyleSheet(build_stylesheet())
        self._build_ui()

        # ── Ajouter le badge utilisateur à la barre de statut ────────────────
        if _HAS_AUTH and AuthSession.get().is_logged_in:
            self._user_badge = UserBadgeWidget(self)
            self._user_badge.logout_requested.connect(self._on_logout_requested)
            self.statusBar().addPermanentWidget(self._user_badge)

        # Connecter le signal AI-prêt AVANT de lancer le thread
        self._ai_initialized.connect(self._refresh_backend_label)

        # Lancer l'init en parallèle : IA + modèles locaux + connexion

        threading.Thread(target=self._init_ai_background, daemon=True).start()
        threading.Thread(target=self._local.initialize, daemon=True).start()
        self._start_conn_check()

    def _on_logout_requested(self):
        """Déconnexion : émet logout_signal → AppOrchestrator rouvre l'écran auth."""
        self.logout_signal.emit()

    def _init_ai_background(self):
        """
        Communication thread→UI via signal Qt (_ai_initialized) — seule méthode thread-safe.
        """
        try:
            ai = AIClient()
            self._ai = ai
            self._ai_ready = True
            # Injecter l'IA dans le chatbot
            if self._chatbot is not None:
                self._chatbot._ai = ai
            self._ai_initialized.emit()
        except Exception as e:
            self._ai_ready = False

    def _auto_load_default_csvs(self):
        """
        Cette méthode est conservée comme stub vide pour la compatibilité.
        """
        pass

    #  Construction UI
    def _build_ui(self):
        root = QWidget()
        root.setStyleSheet(f"background:{C()['bg']};")
        self.setCentralWidget(root)

        vlay = QVBoxLayout(root)
        vlay.setContentsMargins(0,0,0,0); vlay.setSpacing(0)
        vlay.addWidget(self._build_header())

        body = QHBoxLayout()
        body.setContentsMargins(0,0,0,0); body.setSpacing(0)

        self._sidebar = self._build_sidebar()
        body.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        self._stack.setStyleSheet(f"background:{C()['bg']};")
        self._pages: List[QWidget] = []

        for builder in [self._pg_images, self._pg_params, self._pg_weather,
                        self._pg_diag, self._pg_treat, self._pg_pred,
                        self._pg_suivi,  self._pg_settings, self._pg_chatbot,
                        self._pg_history]:
            p = builder()
            self._pages.append(p)
            self._stack.addWidget(p)

        body.addWidget(self._stack, 1)
        vlay.addLayout(body, 1)
        vlay.addWidget(self._build_statusbar())
        self._navigate(self.PAGE_IMAGES)

    def _apply_style(self):
        """Applique la feuille de style Qt globale et ajuste les dimensions.
        En thème clair, tous les fonds deviennent blancs, tous les textes noirs.
        """
        self.setStyleSheet(build_stylesheet())
        c = C()
        # Forcer le fond du widget racine (certains systèmes ignorent le QMainWindow)
        root = self.centralWidget()
        if root:
            root.setStyleSheet(f"background:{c['bg']};")
        if hasattr(self, '_stack'):
            self._stack.setStyleSheet(f"background:{c['bg']};")
        self._sidebar.setFixedWidth(S().sidebar_width)

    # ── Header ────────────────────────────────────────────────
    def _build_header(self) -> QFrame:
        c = C()
        hdr = QFrame(); hdr.setObjectName("header")
        hdr.setMinimumHeight(S().header_height)
        hdr.setMaximumHeight(S().header_height + 20)
        lay = QHBoxLayout(hdr)
        lay.setContentsMargins(18,0,18,0); lay.setSpacing(10)

        lay.addWidget(mk_lbl("🌿", S().font_size_title + 16))

        vb = QVBoxLayout(); vb.setSpacing(2)
        # Stocker les références pour _refresh_persistent_widgets
        self._hdr_app_name = mk_lbl(Config.APP_NAME, S().font_size_title + 8, True, c["text"])
        self._hdr_subtitle = mk_lbl(t("app_subtitle"), S().font_size_body, False, c["text2"])
        self._hdr_version  = mk_lbl(f"v{Config.APP_VERSION} ", S().font_size_body - 3, False, c["accent"])
        vb.addWidget(self._hdr_app_name)
        vb.addWidget(self._hdr_subtitle)
        vb.addWidget(self._hdr_version)
        lay.addLayout(vb)
        lay.addStretch()

        # Indicateur croisement
        self._lbl_cross = QLabel("")
        self._lbl_cross.setFont(QFont(S().font_family, S().font_size_body - 2, QFont.Bold))
        self._lbl_cross.setStyleSheet(f"color:{c['success']};background:transparent;border:none;")
        lay.addWidget(self._lbl_cross)

        lay.addWidget(mk_lbl(t("lbl_backend"), S().font_size_body - 1, False, c["text2"]))
        self._lbl_back = QLabel("🔄")
        self._lbl_back.setFont(QFont(S().font_family, S().font_size_body - 1, QFont.Bold))
        self._lbl_back.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;")
        lay.addWidget(self._lbl_back)

        # ── Statut GPU ────────────────────────────────────────────────────────
        self._lbl_gpu = QLabel("🖥️")
        self._lbl_gpu.setFont(QFont(S().font_family, S().font_size_body - 2))
        self._lbl_gpu.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;")
        try:
            self._lbl_gpu.setText(gpu_status_line())
            gpu_info = get_gpu_info()
            if gpu_info.get("available"):
                self._lbl_gpu.setStyleSheet(f"color:{c['success']};background:transparent;border:none;")
        except Exception:
            pass
        self._lbl_gpu.setToolTip(t("gpu_available"))
        lay.addWidget(self._lbl_gpu)

        self._lbl_conn = QLabel("●")
        self._lbl_conn.setFont(QFont(S().font_family, 20))
        self._lbl_conn.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;")
        self._lbl_conn.setToolTip(t("conn_checking"))
        lay.addWidget(self._lbl_conn)

        lay.addWidget(mk_lbl(t("lbl_mode"), S().font_size_body - 2, False, c["text2"]))
        self._cb_backend = QComboBox()
        self._cb_backend.addItems(["Hybrid", "Online", "Offline"])
        self._cb_backend.setCurrentText(Config.PREFERRED_BACKEND.capitalize())
        self._cb_backend.setFixedWidth(100)
        self._cb_backend.setFont(QFont(S().font_family, S().font_size_body - 1))
        self._cb_backend.currentTextChanged.connect(self._on_backend_change)
        lay.addWidget(self._cb_backend)

        btn_set = QPushButton("⚙")
        btn_set.setFixedSize(42, 42)
        btn_set.setFont(QFont(S().font_family, 18))
        btn_set.setToolTip(t("settings_title"))
        btn_set.setCursor(Qt.PointingHandCursor)
        _ht = "#FFFFFF" if S().is_light else "#CCFF90"
        btn_set.setStyleSheet(f"""
            QPushButton {{
                background: {C()['surface2']};
                color: {C()['text']};
                border: 1.5px solid {C()['border']};
                border-radius: 8px;
                font-size: 18px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: {C()['accent']};
                color: {_ht};
                border: 2px solid {C()['highlight']};
            }}
            QPushButton:pressed {{
                background: {C()['btn_hover']};
                color: {_ht};
            }}
        """)
        self._hdr_btn_set = btn_set   # référence pour refresh thème
        btn_set.clicked.connect(lambda: self._navigate(self.PAGE_SETTINGS))
        lay.addWidget(btn_set)
        return hdr

    # ── Sidebar ───────────────────────────────────────────────
    def _build_sidebar(self) -> QFrame:
        c = C()
        bar = QFrame(); bar.setObjectName("sidebar")
        bar.setFixedWidth(S().sidebar_width)
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(0, 16, 0, 16); lay.setSpacing(0)

        lbl_menu = QLabel("🌿  MENU")
        lbl_menu.setFont(QFont(S().font_family, S().font_size_sidebar + 2, QFont.Bold))
        lbl_menu.setStyleSheet(
            f"color:{c['text2']};background:transparent;border:none;"
            f"padding:0 16px 14px 16px; letter-spacing: 1px;"
        )
        lay.addWidget(lbl_menu)

        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background:{c['surface2']};border:none;max-height:1px;")
        lay.addWidget(sep)
        lay.addSpacing(8)

        self._nav_btns: List[QPushButton] = []
        items = [
            ("📷", t("nav_images"),      t("nav_tip_images")),
            ("🌱", t("nav_culture"),     t("nav_tip_culture")),
            ("🌦️", t("nav_meteo"),      t("nav_tip_meteo")),
            ("🔬", t("nav_diagnostic"),  t("nav_tip_diagnostic")),
            ("💊", t("nav_traitements"), t("nav_tip_traitements")),
            ("📊", t("nav_prediction"),  t("nav_tip_prediction")),
            ("📅", t("nav_suivi"),       t("nav_tip_suivi")),
            ("⚙",  t("nav_reglages"),   t("nav_tip_reglages")),
            ("🤖", "AgroBot",           t("chatbot_subtitle")),
            ("🕘", "Historique",        "Historique des consultations"),
        ]
        for i, (icon, name, tip) in enumerate(items):
            btn = QPushButton(f"  {icon}   {name}")
            btn.setObjectName("btn_nav")
            btn.setMinimumHeight(max(36, S().font_size_sidebar * 2 + 4))
            btn.setFont(QFont(S().font_family, S().font_size_sidebar + 1))
            btn.setToolTip(tip)
            btn.clicked.connect(lambda _, idx=i: self._navigate(idx))
            self._nav_btns.append(btn)
            lay.addWidget(btn)

        lay.addStretch()

        sep2 = QFrame(); sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet(f"background:{c['surface2']};border:none;max-height:1px;")
        lay.addWidget(sep2)
        lay.addSpacing(8)

        self._lbl_ai_info = QLabel("")
        self._lbl_ai_info.setFont(QFont(S().font_family, S().font_size_sidebar - 1))
        self._lbl_ai_info.setAlignment(Qt.AlignCenter)
        self._lbl_ai_info.setWordWrap(True)
        self._lbl_ai_info.setStyleSheet(
            f"color:{c['text2']};background:transparent;border:none;padding:4px 8px;"
        )
        lay.addWidget(self._lbl_ai_info)
        return bar

    def _build_statusbar(self) -> QFrame:
        c = C(); sb = QFrame(); sb.setObjectName("statusbar")
        sb.setFixedHeight(max(22, S().font_size_body + 10))
        lay = QHBoxLayout(sb); lay.setContentsMargins(16,0,16,0)
        self._lbl_status = QLabel(t("status_ready"))
        self._lbl_status.setFont(QFont(S().font_family, S().font_size_body - 2))
        self._lbl_status.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;")
        lay.addWidget(self._lbl_status); lay.addStretch()
        self._lbl_progress = QLabel("")
        self._lbl_progress.setFont(QFont(S().font_family, S().font_size_body - 2, QFont.Bold))
        self._lbl_progress.setStyleSheet(f"color:{c['info']};background:transparent;border:none;")
        lay.addWidget(self._lbl_progress)
        ver = QLabel(f"{Config.APP_NAME}  v{Config.APP_VERSION}")
        ver.setFont(QFont(S().font_family, S().font_size_body - 2))
        ver.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;")
        lay.addWidget(ver)
        return sb

    def _status(self, msg):
        self._lbl_status.setText(msg)

    def _set_progress(self, msg):
        if hasattr(self, '_lbl_progress'):
            self._lbl_progress.setText(msg)

    def _navigate(self, idx):
        self._stack.setCurrentIndex(idx)
        c = C()
        # Texte actif : blanc en clair, vert lime en sombre
        _active_fg = "#FFFFFF" if S().is_light else "#CCFF90"
        # Texte hover inactif : accent lisible sur fond transparent
        _hover_txt = c['accent'] if S().is_light else c['text']
        for i, btn in enumerate(self._nav_btns):
            is_active = (i == idx)
            btn.setObjectName("btn_nav_active" if is_active else "btn_nav")
            if is_active:
                btn.setStyleSheet(
                    f"QPushButton{{"
                    f"  background:{c['accent']};color:{_active_fg};"
                    f"  border:none;border-left:4px solid {c['highlight']};"
                    f"  border-radius:0px;text-align:left;padding:10px 12px;"
                    f"  font-size:{S().font_size_sidebar}px;font-weight:bold;"
                    f"}}"
                    f"QPushButton:hover{{"
                    f"  background:{c['highlight']};color:{_active_fg};"
                    f"  border-left:4px solid {c['btn_hover']};"
                    f"}}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton{{"
                    f"  background:transparent;"
                    f"  color:{c['text2']};"
                    f"  border:none;border-radius:8px;"
                    f"  text-align:left;padding:10px 16px;"
                    f"  font-size:{S().font_size_sidebar}px;"
                    f"}}"
                    f"QPushButton:hover{{"
                    f"  background:transparent;"
                    f"  color:{c['text'] if not S().is_light else c['accent']};"
                    f"  font-weight:bold;"
                    f"}}"
                )

    def _rebuild_results(self):
        """Reconstruit DIAG, TREAT, PRED, SUIVI sans décaler les index."""
        pages_to_rebuild = [
            (self.PAGE_DIAG,     self._pg_diag),
            (self.PAGE_TREAT,    self._pg_treat),
            (self.PAGE_PRED,     self._pg_pred),
            (self.PAGE_SUIVI,    self._pg_suivi),
        ]
        for page_idx, page_func in pages_to_rebuild:
            old = self._stack.widget(page_idx)
            if old is not None:
                self._stack.removeWidget(old)
                old.deleteLater()
            try:
                new_page = page_func()
            except Exception as e:
                new_page = QWidget()
                lbl = QLabel(f"{t("status_error")} : {e}")
                lbl.setWordWrap(True)
                QVBoxLayout(new_page).addWidget(lbl)
            self._stack.insertWidget(page_idx, new_page)
            self._pages[page_idx] = new_page

        # Notifier le chatbot que l'analyse est disponible
        if self._analysis and self._chatbot_widget is not None:
            try:
                self._chatbot_widget.update_context(self._analysis)
            except Exception:
                pass

    # ── Connexion ──────────────────────────────────────────────
    def _start_conn_check(self):
        """Lance une vérification de connexion — résultat affiché en temps réel.
        Appelée au démarrage et toutes les 30s pour détecter les changements."""
        if hasattr(self, '_conn_worker') and self._conn_worker and self._conn_worker.isRunning():
            self._conn_worker.quit()

        self._conn_worker = ConnCheckWorker()
        self._conn_worker.result.connect(self._on_conn_result)
        self._conn_worker.progress.connect(self._on_conn_progress)
        self._conn_worker.start()

        # Recheck toutes les 12 s — détecte connexion/déconnexion rapidement
        QTimer.singleShot(12000, self._start_conn_check)

    def _on_conn_progress(self, msg: str):
        """Affiche l'indicateur 'vérification en cours' pendant le ping."""
        c = C()
        self._lbl_conn.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;")
        self._lbl_conn.setToolTip(t("conn_checking"))
        self._lbl_conn.setText(msg)

    def _on_conn_result(self, is_online: bool):
        """
        Gère la bascule automatique Online ↔ Offline selon la connexion réelle.

        Règles :
          • Connecté   → bascule Online immédiatement (dès qu'une clé API est présente)
          • Déconnecté → bascule Offline immédiatement (après confirmation par 2 échecs)
          • L'utilisateur garde la priorité : s'il a choisi "Online" ou "Offline"
            manuellement via le ComboBox, on respecte son choix SAUF si la
            connexion disparaît (forcer Offline est toujours fait).
        """
        prev_online = self._is_online
        self._is_online = is_online

        # Indicateur visuel ●
        c = C()
        col = c["success"] if is_online else c["error"]
        tip = t("conn_online") if is_online else t("conn_offline")
        self._lbl_conn.setText("●")
        self._lbl_conn.setStyleSheet(f"color:{col};background:transparent;border:none;")
        self._lbl_conn.setToolTip(tip)

        # ── Bascule automatique du mode backend ──────────────────────────────
        if hasattr(self, '_cb_backend'):
            ai_key_ok = bool(
                getattr(Config, 'GEMINI_API_KEY', '') or
                getattr(Config, 'OPENAI_API_KEY', '')
            )
            current = self._cb_backend.currentText().lower()

            if is_online and ai_key_ok and current != "online":
                # Connexion détectée → passer Online
                self._cb_backend.blockSignals(True)
                self._cb_backend.setCurrentText("Online")
                self._cb_backend.blockSignals(False)
                Config.PREFERRED_BACKEND = "online"

            elif not is_online and current != "offline":
                # Connexion perdue (confirmée après 2 échecs) → forcer Offline
                self._cb_backend.blockSignals(True)
                self._cb_backend.setCurrentText("Offline")
                self._cb_backend.blockSignals(False)
                Config.PREFERRED_BACKEND = "offline"

        self._refresh_backend_label()
        if hasattr(self, '_info_backend_lbl'):
            self._update_info_backend()

    def _refresh_backend_label(self):
        c = C()
        ai_ready = self._ai is not None and self._ai.is_available()
        if self._is_online and ai_ready:
            if self._ai.is_cross_mode():
                txt = "🔀 Gemini × OpenAI"
                col = c["success"]
                self._lbl_cross.setText(t("cross_active"))
            else:
                provider = self._ai.get_provider().upper()
                model    = self._ai.get_model_name()
                txt      = f"🌐 {provider} · {model}"
                col      = c["success"]
                self._lbl_cross.setText("")
        elif self._is_online and not ai_ready:
            txt = "⏳ " + t("status_loading") if not self._ai_ready else "🌐 " + t("status_ai_online")
            col = c["warning"]
            self._lbl_cross.setText("")
        else:
            txt = "💾 Local (hors ligne)"; col = c["info"]
            self._lbl_cross.setText("")
        self._lbl_back.setText(txt)
        self._lbl_back.setStyleSheet(f"color:{col};background:transparent;border:none;")
        self._lbl_ai_info.setText(txt)

        # Mettre à jour les labels de la page Réglages si elle a déjà été construite
        if self._ai is not None and hasattr(self, '_lbl_ai_prov'):
            try:
                prov         = self._ai.get_provider()
                model        = self._ai.get_model_name()
                ai_status    = t("settings_ai_available") if self._ai.is_available() else t("settings_ai_unavailable")
                cross_status = t("settings_ai_cross_active") if self._ai.is_cross_mode() else t("settings_ai_simple")
                self._lbl_ai_prov.setText(t("lbl_provider", prov=prov.upper(), model=model, status=ai_status))
                self._lbl_ai_cross.setText(cross_status)
                self._lbl_ai_cross.setStyleSheet(
                    f"color:{c['success'] if self._ai.is_cross_mode() else c['info']};"
                    f"background:transparent;border:none;"
                )
            except Exception:
                pass

    def _default_crop_params(self) -> dict:
        """
        Retourne les paramètres culture par défaut dans la langue active.
        Utilise toujours les valeurs des widgets UI si disponibles,
        sinon des valeurs de repli traduites (jamais de chaînes FR codées en dur).
        """
        try:
            ph = float(self._sl_ph.value() / 10.0) if hasattr(self, '_sl_ph') else 6.5
            return {
                "culture":       self._f_culture.currentText() if hasattr(self, '_f_culture') else I18n.crop_list()[0],
                "superficie":    self._f_sup.text()            if hasattr(self, '_f_sup')     else "2.0",
                "localisation":  self._f_loc.text()            if hasattr(self, '_f_loc')     else "",
                "type_sol":      self._f_sol.currentText()     if hasattr(self, '_f_sol')     else I18n.soil_list()[2],
                "irrigation":    self._f_irr.currentText()     if hasattr(self, '_f_irr')     else t("irr_rain"),
                "fertilisation": self._f_fer.currentText()     if hasattr(self, '_f_fer')     else t("fer_none"),
                "stade":         self._f_std.currentText()     if hasattr(self, '_f_std')     else I18n.stage_list()[1],
                "variete":       self._f_var.text()            if hasattr(self, '_f_var')     else "",
                "ph":            ph,
            }
        except Exception:
            return {
                "culture":       I18n.crop_list()[0],
                "superficie":    "2.0",
                "localisation":  "",
                "type_sol":      I18n.soil_list()[2],
                "irrigation":    t("irr_rain"),
                "fertilisation": t("fer_none"),
                "stade":         I18n.stage_list()[1],
                "variete":       "",
                "ph":            6.5,
            }

    def _should_use_online(self) -> bool:
        if self._ai is None:
            return False  # IA pas encore initialisée
        if not hasattr(self, '_cb_backend'):
            return self._is_online and self._ai.is_available()
        mode = self._cb_backend.currentText().lower()
        if mode == "offline": return False
        if mode == "online":  return self._is_online and self._ai.is_available()
        return self._is_online and self._ai.is_available()

    def _on_backend_change(self, val):
        Config.PREFERRED_BACKEND = val.lower()
        # Choix manuel → réinitialiser le compteur d'échecs pour que
        # le prochain check reparte proprement
        try:
            ConnCheckWorker._fail_count = 0
        except Exception:
            pass
        self._refresh_backend_label()
        # Mettre à jour le message d'info sur la page images
        if hasattr(self, '_info_backend_lbl'):
            self._update_info_backend()

    def _train_local_models(self):
        """Lance l'entraînement des modèles locaux depuis les CSV configurés."""

        # ── Helper : retire le suffixe  [label=..., image=...]  ajouté par _browse_csv
        def _clean_csv_path(p: str) -> str:
            if '  [' in p:
                return p.split('  [')[0].strip()
            return p.strip()

        # Récupérer les chemins depuis les champs de texte et nettoyer
        plant_csv = _clean_csv_path(
            self._e_plant_csv.text() if hasattr(self, '_e_plant_csv') else ''
        )
        soil_csv = _clean_csv_path(
            self._e_soil_csv.text() if hasattr(self, '_e_soil_csv') else ''
        )
        img_dir = (self._e_img_dir.text().strip()
                   if hasattr(self, '_e_img_dir') else '') or self._img_dir_path or ''

        # Mettre à jour les chemins internes propres
        if plant_csv:
            self._plant_csv_path = plant_csv
        if soil_csv:
            self._soil_csv_path = soil_csv
        if img_dir:
            self._img_dir_path = img_dir

        if not plant_csv and not soil_csv:
            QMessageBox.warning(self, t("training_no_data").replace("⚠️ ", ""),
                                t("training_no_data") + "\n\n" +
                                t("train_no_csv_msg"))
            self._navigate(self.PAGE_SETTINGS)
            return

        # Vérifier l'existence des fichiers
        missing = []
        if plant_csv and not os.path.exists(plant_csv):
            missing.append(f"• {t('img_plant_label')} : {plant_csv}")
        if soil_csv and not os.path.exists(soil_csv):
            missing.append(f"• {t('img_soil_label')} : {soil_csv}")

        if missing:
            QMessageBox.warning(self, t("img_missing_title"),
                                "\n".join(missing) +
                                t("train_missing_files"))
            return

        # ── Synchroniser img_base_dir et colonnes choisies sur LocalModelManager ──
        if img_dir and os.path.isdir(img_dir):
            self._local._img_base_dir = img_dir

        # Passer les colonnes manuellement sélectionnées (si disponibles)
        plant_label_col = getattr(self, '_plant_label_col', None)
        plant_image_col = getattr(self, '_plant_image_col', None)
        soil_label_col  = getattr(self, '_soil_label_col', None)
        soil_image_col  = getattr(self, '_soil_image_col', None)
        if any([plant_label_col, plant_image_col, soil_label_col, soil_image_col]):
            if hasattr(self._local, 'set_column_overrides'):
                self._local.set_column_overrides(
                    plant_label_col=plant_label_col,
                    plant_image_col=plant_image_col,
                    soil_label_col=soil_label_col,
                    soil_image_col=soil_image_col,
                )
            else:
                # Fallback : écrire directement les attributs
                if plant_label_col: self._local._plant_label_col = plant_label_col
                if plant_image_col: self._local._plant_image_col = plant_image_col
                if soil_label_col:  self._local._soil_label_col  = soil_label_col
                if soil_image_col:  self._local._soil_image_col  = soil_image_col

        # Désactiver le bouton pendant l'entraînement + bouton analyser
        if hasattr(self, '_btn_train'):
            self._btn_train.setEnabled(False)
            self._btn_train.setText("⏳ Entraînement en cours...")

        if hasattr(self, '_btn_quick'):
            self._btn_quick.setEnabled(False)

        # Afficher la barre de progression d'entraînement
        if hasattr(self, '_progress_local'):
            self._progress_local.setVisible(True)
            self._progress_local.setValue(0)
            self._progress_local.setRange(0, 100)
            self._progress_local.setTextVisible(True)
            self._progress_local.setFormat("%p%  %v / 100")

        if hasattr(self, '_lbl_train_status'):
            self._lbl_train_status.setText("⏳ Préparation de l'entraînement...")

        # Créer et démarrer le worker
        self._train_worker = TrainModelWorker(
            self._local,
            plant_csv if plant_csv else None,
            soil_csv if soil_csv else None,
        )

        # Connecter les signaux
        self._train_worker.progress.connect(
            lambda msg: self._lbl_train_status.setText(msg) if hasattr(self, '_lbl_train_status') else None
        )
        self._train_worker.progress_pct.connect(
            lambda pct: self._progress_local.setValue(pct) if hasattr(self, '_progress_local') else None
        )
        self._train_worker.done.connect(self._on_train_done)
        self._train_worker.error.connect(self._on_train_err)

        # Nettoyer l'ancien worker si nécessaire
        if hasattr(self, '_old_train_worker') and self._old_train_worker:
            self._old_train_worker.stop()
            self._old_train_worker.wait(1000)

        self._old_train_worker = self._train_worker
        self._train_worker.start()

        self._status(t("train_preparing"))

    def _on_train_done(self, results: dict):
        # Masquer la barre de progression après un court délai
        if hasattr(self, '_progress_local'):
            self._progress_local.setValue(100)
            QTimer.singleShot(1200, lambda: (
                self._progress_local.setVisible(False),
                self._progress_local.setTextVisible(False),
            ) if hasattr(self, '_progress_local') else None)

        if hasattr(self, '_btn_train'):
            self._btn_train.setEnabled(True)
            self._btn_train.setText(t("settings_train_btn"))

        # Réactiver le bouton analyser
        if hasattr(self, '_btn_quick'):
            self._btn_quick.setEnabled(True)

        msgs = results.get("messages", [])
        status_txt = " | ".join(msgs) if msgs else t("training_done").replace("✅ ","")
        if hasattr(self, '_lbl_train_status'):
            self._lbl_train_status.setText(status_txt)
        if results.get("plant") or results.get("soil"):
            QMessageBox.information(self, t("train_success_title"),
                "\n".join(msgs) or t("training_done"))
        else:
            QMessageBox.warning(self, t("train_failed_title"),
                "\n".join(msgs) or t("training_error"))
        self._status(t("train_done_label"))

    def _on_train_err(self, msg: str):
        if hasattr(self, '_progress_local'):
            self._progress_local.setVisible(False)
            self._progress_local.setTextVisible(False)

        if hasattr(self, '_btn_train'):
            self._btn_train.setEnabled(True)
            self._btn_train.setText(t("settings_train_offline"))

        # Réactiver le bouton analyser
        if hasattr(self, '_btn_quick'):
            self._btn_quick.setEnabled(True)

        if hasattr(self, '_lbl_train_status'):
            self._lbl_train_status.setText(t("train_error_label", msg=msg))
        self._status(t("train_error_full", msg=msg))

    #  Page 0 — Images
    def _pg_images(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("📷", t("page_images_title")))

        self._info_backend_lbl = mk_lbl(
            t("status_loading"),
            S().font_size_body - 1, False, c["text2"]
        )
        self._info_backend_lbl.setWordWrap(True)
        lay.addWidget(self._info_backend_lbl)
        lay.addSpacing(8)

        row = QHBoxLayout(); row.setSpacing(16)
        for attr, ph_key, icon_t, lbl_attr, on_fn, clear_fn in [
            ("_drop_plant", "img_plant_ph", "🌿  " + t("img_plant_label"),
             "_lbl_plant", self._on_plant, self._clear_plant),
            ("_drop_soil",  "img_soil_ph",  "🪨  " + t("img_soil_label"),
             "_lbl_soil",  self._on_soil,  self._clear_soil),
        ]:
            card = mk_card(accent=True)
            cl   = QVBoxLayout(card)
            cl.setContentsMargins(14,14,14,14); cl.setSpacing(8)
            cl.addWidget(mk_lbl(icon_t, S().font_size_section + 2, True, c["highlight"]))
            dz   = ImageDropZone(t(ph_key))
            setattr(self, attr, dz)
            cl.addWidget(dz)
            lbl  = mk_lbl("", S().font_size_body - 2, False, c["text2"])
            lbl.setWordWrap(True)
            setattr(self, lbl_attr, lbl)
            cl.addWidget(lbl)
            dz.image_selected.connect(on_fn)
            btn_c = QPushButton(t("btn_clear"))
            btn_c.setObjectName("btn_secondary")
            btn_c.clicked.connect(clear_fn)
            cl.addWidget(btn_c)
            row.addWidget(card, 1)
        lay.addLayout(row)
        lay.addSpacing(6)

        # ── Avertissement type d'image (plante vs sol) ───────────────────
        c2 = C()
        self._lbl_img_warn = mk_lbl("", S().font_size_body - 1, False, c2["warning"], wrap=True)
        self._lbl_img_warn.setVisible(False)
        self._lbl_img_warn.setWordWrap(True)
        self._lbl_img_warn.setStyleSheet(
            f"background:{c2['warning']}22; color:{c2['warning']}; "
            f"border:2px solid {c2['warning']}; border-radius:8px; padding:10px;"
        )
        lay.addWidget(self._lbl_img_warn)
        lay.addSpacing(8)

        # Conseils qualité image
        tips = mk_card()
        tl   = QVBoxLayout(tips); tl.setContentsMargins(16,12,16,12); tl.setSpacing(6)
        tl.addWidget(mk_lbl(t("img_quality_ok") if False else "💡 " + t("img_tips_title").replace("💡 ", ""),
                             S().font_size_body, True, c["highlight"]))
        for tip in [
            (t("img_tip1")),
            (t("img_tip2")),
            (t("img_tip3")),
            (t("img_tip4")),
        ]:
            tl.addWidget(mk_lbl(tip, S().font_size_body - 1, False, c["text2"]))
        lay.addWidget(tips)
        lay.addSpacing(10)

        self._btn_quick = QPushButton(
            t("btn_quick_analyze")
        )
        self._btn_quick.setMinimumHeight(max(36, S().font_size_body * 3))
        self._btn_quick.setFont(QFont(S().font_family, S().font_size_body + 1, QFont.Bold))
        self._btn_quick.setStyleSheet(f"""
            QPushButton {{
                background-color: {c['success']};
                color: white;
                font-weight: bold;
                border-radius: {max(S().card_radius - 2, 6)}px;
                padding: 10px 24px;
                border: none;
            }}
            QPushButton:hover {{ background-color: {c['highlight']}; color: {HT()}; }}
            QPushButton:disabled {{ background-color: {c['surface2']}; color: {c['text2']}; }}
        """)
        self._btn_quick.clicked.connect(self._analyze_and_go_to_params)
        lay.addWidget(self._btn_quick)

        # Label d'état de l'analyse/entraînement
        self._lbl_train_status = mk_lbl("", S().font_size_body - 2, False, c["text2"])
        self._lbl_train_status.setWordWrap(True)
        lay.addWidget(self._lbl_train_status)

        # Barre de progression locale (hors ligne)
        self._progress_local = QProgressBar()
        self._progress_local.setVisible(False)
        self._progress_local.setRange(0, 100)
        self._progress_local.setFixedHeight(8)
        self._progress_local.setTextVisible(False)
        lay.addWidget(self._progress_local)

        btn_skip = QPushButton(t("btn_skip_auto"))
        btn_skip.setObjectName("btn_secondary")
        btn_skip.setMinimumHeight(38)
        btn_skip.clicked.connect(lambda: self._navigate(self.PAGE_PARAMS))
        lay.addWidget(btn_skip)

        lay.addStretch()
        return page

    def _on_plant(self, p):
        self._plant_path = p
        self._lbl_plant.setText(f"📁  {os.path.basename(p)}")
        self._status(t("img_lbl_plant", name=os.path.basename(p)))
        self._validate_image_types()
        self._update_info_backend()

    def _on_soil(self, p):
        self._soil_path = p
        self._lbl_soil.setText(f"📁  {os.path.basename(p)}")
        self._status(t("img_lbl_soil", name=os.path.basename(p)))
        self._validate_image_types()
        self._update_info_backend()

    def _validate_image_types(self):
        """
        Détecte si les deux images sont du même type (deux plantes ou deux sols)
        """
        if not self._plant_path or not self._soil_path:
            # Pas encore les deux images — effacer tout avertissement précédent
            if hasattr(self, '_lbl_img_warn'):
                self._lbl_img_warn.setText("")
                self._lbl_img_warn.setVisible(False)
            if hasattr(self, '_btn_quick'):
                self._btn_quick.setEnabled(True)
            return

        try:
            from local_models import _image_type_scores
            from PIL import Image as PILImage
            img_p = PILImage.open(self._plant_path).convert("RGB")
            img_s = PILImage.open(self._soil_path).convert("RGB")
            sc_p  = _image_type_scores(img_p)
            sc_s  = _image_type_scores(img_s)

            c = C()
            msg = ""
            is_blocking = False

            # Cas : les DEUX images sont clairement des plantes
            if sc_p["plant"] > 0.62 and sc_s["plant"] > 0.62:
                is_blocking = True
                msg = (
                    t("img_two_plants_err") +
                    t("img_two_plants_slot_p", pct=f"{sc_p['plant']*100:.0f}") +
                    t("img_greenery_pct", pct=f"{sc_p['green_vivid']*100:.0f}") + "\n" +
                    t("img_two_plants_slot_s", pct=f"{sc_s['plant']*100:.0f}") +
                    t("img_two_plants_fix")
                )

            # Cas : les DEUX images sont clairement du sol
            elif sc_p["soil"] > 0.62 and sc_s["soil"] > 0.62:
                is_blocking = True
                msg = (
                    t("img_two_soils_err") +
                    t("img_two_soils_slot_p", pct=f"{sc_p['soil']*100:.0f}") +
                    t("img_two_soils_slot_s", pct=f"{sc_s['soil']*100:.0f}") +
                    t("img_brown_pct", pct=f"{sc_s['brown_soil']*100:.0f}") + "\n\n" +
                    t("img_two_soils_fix")
                )

            # Cas : inversion probable (plante à droite, sol à gauche)
            elif sc_p["soil"] > 0.58 and sc_s["plant"] > 0.58:
                is_blocking = False
                msg = (
                    t("img_inversion_probable") +
                    t("img_inversion_right", pct=f"{sc_p['soil']*100:.0f}") +
                    f"({sc_s['plant']*100:.0f}%).\n" +
                    t("img_inversion_tip")
                )

            if hasattr(self, '_lbl_img_warn'):
                if msg:
                    color = c['error'] if is_blocking else c['warning']
                    self._lbl_img_warn.setText(msg)
                    self._lbl_img_warn.setStyleSheet(
                        f"background:{color}22; color:{color}; border:2px solid {color}; "
                        f"border-radius:8px; padding:10px;"
                    )
                    self._lbl_img_warn.setVisible(True)
                    if hasattr(self, '_btn_quick'):
                        self._btn_quick.setEnabled(not is_blocking)
                else:
                    self._lbl_img_warn.setText("")
                    self._lbl_img_warn.setVisible(False)
                    if hasattr(self, '_btn_quick'):
                        self._btn_quick.setEnabled(True)

        except Exception:
            pass

    def _clear_plant(self):
        self._plant_path = ""
        if hasattr(self, '_drop_plant'): self._drop_plant.clear()
        if hasattr(self, '_lbl_plant'):  self._lbl_plant.setText("")

    def _clear_soil(self):
        self._soil_path = ""
        if hasattr(self, '_drop_soil'): self._drop_soil.clear()
        if hasattr(self, '_lbl_soil'):  self._lbl_soil.setText("")

    def _update_info_backend(self):
        if not hasattr(self, '_info_backend_lbl'): return
        c = C()
        ai_ready = self._ai is not None and self._ai.is_available()
        if self._is_online and ai_ready:
            if self._ai.is_cross_mode():
                msg = t("cross_coherence_ok", pct="100").split("—")[0].strip() + " — " + t("analysis_running").replace("⏳ ", "").replace("…", "")
                msg = "🔀 " + t("settings_ai_cross_active").replace("✅ ", "") + " — " + t("btn_analyze")
                col = c["success"]
            else:
                prov = self._ai.get_provider().upper()
                model = self._ai.get_model_name()
                msg = t("mode_online_active", prov=prov, model=model)
                col = c["success"]
        elif self._is_online:
            msg = t("mode_online_no_key")
            col = c["warning"]
        else:
            models_ready = (
                self._local.plant_model and self._local.soil_model and
                (getattr(self._local.plant_model, '_clf', None) or getattr(self._local.plant_model, '_nn', None)) and
                getattr(self._local.soil_model, '_clf', None)
            )
            if models_ready:
                msg = t("mode_offline_ready")
            else:
                msg = t("mode_offline_train")
            col = c["info"]
        self._info_backend_lbl.setText(msg)
        self._info_backend_lbl.setStyleSheet(f"background:transparent; border:none; color:{col};")

    def _analyze_and_go_to_params(self):
        if not self._plant_path or not self._soil_path:
            QMessageBox.warning(self, t("img_missing_title"), t("img_missing_msg"))
            return

        # Vérifier si l'avertissement de type d'image bloque l'analyse
        if hasattr(self, '_lbl_img_warn') and self._lbl_img_warn.isVisible():
            warn_txt = self._lbl_img_warn.text()
            if "🚫" in warn_txt:
                QMessageBox.critical(
                    self, t("img_invalid_title"),
                    warn_txt + t("img_invalid_blocked")
                )
                return
            elif "⚠️" in warn_txt:
                rep = QMessageBox.question(
                    self, t("img_inversion_warn"),
                    warn_txt + "\n\n" + t("img_inversion_msg"),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if rep == QMessageBox.No:
                    return

        try:
            from image_quality import check_both_images
            can_proceed, blur_msg = check_both_images(self._plant_path, self._soil_path)
            if not can_proceed:
                QMessageBox.critical(self, "📷 Image trop floue", blur_msg)
                self._status("⚠️ Image trop floue — rechargez")
                return
            if blur_msg:
                self._status(f"⚠️ {blur_msg.splitlines()[0]}")
        except ImportError:
            pass

        if hasattr(self, '_btn_quick'):
            self._btn_quick.setEnabled(False)

        use_online = self._should_use_online()

        if use_online:
            # ── MODE EN LIGNE : utiliser Gemini / OpenAI directement ──────────
            self._btn_quick.setText(t("analysis_running"))
            self._status(t("analysis_running"))
            if hasattr(self, '_lbl_train_status') and self._ai is not None:
                provider = "Gemini × OpenAI" if self._ai.is_cross_mode() else self._ai.get_provider().upper()
                self._lbl_train_status.setText(t("analysis_provider", prov=provider))

            self._q_worker = QuickAnalysisWorker(
                self._ai, self._local,
                self._plant_path, self._soil_path, True
            )
            self._q_worker.done.connect(self._on_quick_done)
            self._q_worker.error.connect(self._on_quick_err)
            self._q_worker.start()

        else:
            # ── MODE HORS LIGNE : entraîner si nécessaire puis analyser ───────
            models_ready = (
                self._local.plant_model and self._local.soil_model and
                (self._local.plant_model._clf or self._local.plant_model._nn) and
                self._local.soil_model._clf
            )

            if models_ready:
                self._btn_quick.setText(t("analysis_local"))
                self._status(t("analysis_local_ml"))
                if hasattr(self, '_lbl_train_status'):
                    self._lbl_train_status.setText(t("analysis_local_ml"))
                self._run_local_analysis_only()
            else:
                self._btn_quick.setText("⏳  " + t("analysis_training_first"))
                self._status(t("analysis_training_first"))
                if hasattr(self, '_lbl_train_status'):
                    self._lbl_train_status.setText(t("analysis_training_first"))
                if hasattr(self, '_progress_local'):
                    self._progress_local.setVisible(True)
                    self._progress_local.setValue(0)
                self._run_train_then_analyze()

    def _run_local_analysis_only(self):
        """Lance l'analyse locale directement (modèles déjà prêts)."""
        self._q_worker = QuickAnalysisWorker(
            self._ai, self._local,
            self._plant_path, self._soil_path, False
        )
        self._q_worker.done.connect(self._on_quick_done)
        self._q_worker.error.connect(self._on_quick_err)
        self._q_worker.start()

    def _run_train_then_analyze(self):
        """Entraîne les modèles puis lance l'analyse locale."""
        plant_csv = self._plant_csv_path or ''
        soil_csv  = self._soil_csv_path  or ''
        img_dir   = self._img_dir_path   or ''

        self._train_worker = TrainModelWorker(
            self._local,
            plant_csv if plant_csv and os.path.exists(plant_csv) else None,
            soil_csv  if soil_csv  and os.path.exists(soil_csv)  else None,
        )
        # Passer img_base_dir via l'instance locale
        if img_dir:
            self._local._img_base_dir = img_dir

        def _on_progress(msg):
            if hasattr(self, '_lbl_train_status'):
                self._lbl_train_status.setText(msg)
            # Mettre à jour la barre de progression (estimation)
            if hasattr(self, '_progress_local'):
                pct = 30 if any(k in msg.lower() for k in ("plant","plante","plantes")) \
                      else (60 if any(k in msg.lower() for k in ("soil","sol")) else 10)
                self._progress_local.setValue(pct)

        def _on_train_done_then_analyze(results: dict):
            if hasattr(self, '_progress_local'):
                self._progress_local.setValue(100)
                QTimer.singleShot(800, lambda: self._progress_local.setVisible(False))

            msgs = results.get("messages", [])
            has_model = results.get("plant") or results.get("soil")

            if has_model:
                if hasattr(self, '_lbl_train_status'):
                    self._lbl_train_status.setText(t("analysis_done") + " — " + t("analysis_local_ml").replace("⏳ ", "").replace("…", ""))
                self._status(t("training_done") + " — " + t("analysis_local_ml").replace("⏳ ", "").replace("…", ""))
                # Lancer l'analyse maintenant
                self._run_local_analysis_only()
            else:
                # Entraînement échoué → utiliser heuristiques
                if hasattr(self, '_lbl_train_status'):
                    self._lbl_train_status.setText(
                        t("train_fallback_warn") +
                        ("\n".join(msgs) if msgs else "")
                    )
                self._status(t("analysis_heuristic"))
                self._run_local_analysis_only()

        def _on_train_err_then_analyze(msg: str):
            if hasattr(self, '_progress_local'):
                self._progress_local.setVisible(False)
            if hasattr(self, '_lbl_train_status'):
                self._lbl_train_status.setText(t("train_heuristic_warn", msg=msg[:80]))
            self._status(t("analysis_heuristic_local"))
            self._run_local_analysis_only()

        self._train_worker.progress.connect(_on_progress)
        self._train_worker.done.connect(_on_train_done_then_analyze)
        self._train_worker.error.connect(_on_train_err_then_analyze)
        self._train_worker.start()

    def _on_quick_done(self, plant_r: dict, soil_r: dict):
        if hasattr(self, '_btn_quick'):
            self._btn_quick.setEnabled(True)
            self._btn_quick.setText(t("btn_quick_analyze"))
        if hasattr(self, '_progress_local'):
            self._progress_local.setVisible(False)
        if hasattr(self, '_lbl_train_status'):
            n_fields = sum(1 for v in (plant_r.get("crop_type"), soil_r.get("soil_type"), soil_r.get("ph_value")) if v)
            src = t("status_ai_online") if self._should_use_online() else t("train_running_label")
            self._lbl_train_status.setText(t("analysis_autodetect_ok", src=src, n_fields=n_fields))
        self._navigate(self.PAGE_PARAMS)
        self._auto_fill_crop_params(plant_r, soil_r)

    def _on_quick_err(self, msg):
        if hasattr(self, '_btn_quick'):
            self._btn_quick.setEnabled(True)
            self._btn_quick.setText(t("btn_quick_analyze"))
        if hasattr(self, '_progress_local'):
            self._progress_local.setVisible(False)
        if hasattr(self, '_lbl_train_status'):
            self._lbl_train_status.setText(f"⚠️ {msg[:100]}")
        self._status(t("analysis_auto_failed"))
        self._navigate(self.PAGE_PARAMS)

    def _auto_fill_crop_params(self, plant_r: dict, soil_r: dict):
        try:
            mods = []

            # ── Avertissement inversion détecté en analyse rapide ──────────────
            if plant_r.get("_quick_inversion_detected"):
                note = plant_r.get("_quick_inversion_note", "")
                QMessageBox.warning(
                    self, t("img_inversion_warn"),
                    t("img_inversion_ai", note=note) + t("img_inversion_check")
                )

            # ── Culture : correspondance intelligente avec synonymes ──────────
            # Table de synonymes agronomiques (EN/dialectes → FR liste officielle)
            _CROP_SYNONYMS = {
                "corn":          "Maïs",    "maize":         "Maïs",
                "mais":          "Maïs",    "mays":          "Maïs",
                "rice":          "Riz",     "paddy":         "Riz",
                "sorghum":       "Sorgho",  "guinea corn":   "Sorgho",
                "millet":        "Millet",  "pearl millet":  "Millet",
                "groundnut":     "Arachide","peanut":        "Arachide",
                "arachide":      "Arachide",
                "soybean":       "Soja",    "soya":          "Soja",
                "bean":          "Haricot", "common bean":   "Haricot",
                "cowpea":        "Niébé",   "niebe":         "Niébé",
                "blackeye":      "Niébé",
                "cassava":       "Manioc",  "manioc":        "Manioc",
                "tapioca":       "Manioc",  "yuca":          "Manioc",
                "yam":           "Igname",  "igname":        "Igname",
                "sweet potato":  "Patate douce",
                "patate":        "Patate douce",
                "coffee":        "Café",    "cafe":          "Café",
                "cocoa":         "Cacao",   "cacao":         "Cacao",
                "chocolate":     "Cacao",
                "cotton":        "Coton",
                "sugarcane":     "Canne à sucre",
                "sugar cane":    "Canne à sucre",
                "canne":         "Canne à sucre",
                "sesame":        "Sésame",  "sesame seed":   "Sésame",
                "sesamum":       "Sésame",
                "banana":        "Banane",  "plantain":      "Plantain",
                "pineapple":     "Ananas",  "ananas":        "Ananas",
                "watermelon":    "Pastèque","melon":         "Pastèque",
                "tomato":        "Tomate",  "tomatoes":      "Tomate",
                "tomate":        "Tomate",
                "onion":         "Oignon",
                "pepper":        "Piment",  "chili":         "Piment",
                "okra":          "Gombo",   "okro":          "Gombo",
                "gumbo":         "Gombo",
                "moringa":       "Moringa", "drumstick":     "Moringa",
            }

            crop_detected = (plant_r.get("crop_type") or "").strip()
            invalid_crops = {"", "unknown", "n/a", "none", t("autofill_unknown"), "autre", "other",
                             "culture", "plant", "plante", "vegetation"}

            if crop_detected and crop_detected.lower() not in invalid_crops and hasattr(self, '_f_culture'):
                crops_available = [self._f_culture.itemText(i) for i in range(self._f_culture.count())]
                crop_lower = crop_detected.lower().strip()
                matched = False

                # Niveau 1 : Table de synonymes agronomiques
                # Les synonymes pointent vers des noms FR internes — on les traduit
                # dans la langue courante avant de chercher dans le dropdown
                if crop_lower in _CROP_SYNONYMS:
                    target_fr = _CROP_SYNONYMS[crop_lower]
                    target = I18n.t_crop(target_fr)   # FR→EN si EN actif, sinon FR
                    if target in crops_available:
                        self._f_culture.setCurrentText(target)
                        mods.append(f"culture ({target})")
                        matched = True
                    elif target_fr in crops_available:   # fallback FR direct
                        self._f_culture.setCurrentText(target_fr)
                        mods.append(f"culture ({target_fr})")
                        matched = True

                # Niveau 1b : synonyme partiel (mots-clés dans le texte détecté)
                if not matched:
                    for syn_key, syn_val_fr in _CROP_SYNONYMS.items():
                        syn_val = I18n.t_crop(syn_val_fr)
                        if syn_key in crop_lower and (syn_val in crops_available or syn_val_fr in crops_available):
                            final = syn_val if syn_val in crops_available else syn_val_fr
                            self._f_culture.setCurrentText(final)
                            mods.append(f"culture ({final})")
                            matched = True
                            break

                # Niveau 2 : Correspondance exacte (insensible à casse)
                if not matched:
                    for c_item in crops_available:
                        if c_item.lower() == crop_lower:
                            self._f_culture.setCurrentText(c_item)
                            mods.append(f"culture ({c_item})")
                            matched = True
                            break

                # Niveau 3 : Correspondance partielle bidirectionnelle
                if not matched:
                    for c_item in crops_available:
                        ci_lower = c_item.lower()
                        if (ci_lower in crop_lower or crop_lower in ci_lower) \
                                and ci_lower not in invalid_crops:
                            self._f_culture.setCurrentText(c_item)
                            mods.append(f"culture ({c_item})")
                            matched = True
                            break

                # Niveau 4 : Recherche par token (mots-clés séparés)
                if not matched:
                    crop_tokens = set(crop_lower.replace("-", " ").split())
                    best_match = None; best_score = 0
                    for c_item in crops_available:
                        ci_tokens = set(c_item.lower().replace("-", " ").split())
                        score = len(crop_tokens & ci_tokens)
                        if score > best_score and score > 0:
                            best_score = score; best_match = c_item
                    if best_match:
                        self._f_culture.setCurrentText(best_match)
                        mods.append(f"culture ({best_match})")
                        matched = True

                if not matched:
                    pass  # culture non reconnue — pas de crash

            # ── Sol ────────────────────────────────────────────────────────────
            soil = (soil_r.get("soil_type") or "").strip()
            if soil and hasattr(self, '_f_sol'):
                soils = [self._f_sol.itemText(i) for i in range(self._f_sol.count())]
                # Build FR↔EN soil lookup for cross-language matching
                _soils_fr  = ["Argileux","Sableux","Limoneux","Latérite",
                               "Tourbeux","Calcaire","Humifère","Volcanique"]
                _soils_cur = I18n.soil_list()
                _soil_lookup = {}
                for fr_s, cur_s in zip(_soils_fr, _soils_cur):
                    _soil_lookup[fr_s.lower()]  = cur_s
                    _soil_lookup[cur_s.lower()] = cur_s
                soil_lower = soil.lower()
                # Try exact match in lookup first, then substring
                if soil_lower in _soil_lookup:
                    target_s = _soil_lookup[soil_lower]
                    if target_s in soils:
                        self._f_sol.setCurrentText(target_s)
                        mods.append(f"sol ({target_s})")
                else:
                    for s_item in soils:
                        if s_item.lower() == soil_lower or s_item.lower() in soil_lower or soil_lower in s_item.lower():
                            self._f_sol.setCurrentText(s_item)
                            mods.append(f"sol ({s_item})")
                            break

            # ── pH : priorité 1 PLANTE (bio-indicateurs = plus précis),
            #         priorité 2 sol numérique, priorité 3 estimation texte ───
            ph_val = None
            ph_source = ""

            # Priorité 1 : pH estimé depuis plante (bio-indicateurs IA — plus fiable)
            raw_ph_plant = plant_r.get("ph_from_plant")
            if raw_ph_plant is not None:
                try:
                    v = float(raw_ph_plant)
                    if 3.0 <= v <= 10.0:
                        ph_val = v
                        ph_source = "plante (bio-indicateurs)"
                except (ValueError, TypeError):
                    pass

            # Priorité 2 : valeur numérique directe depuis analyse sol
            if ph_val is None:
                raw_ph = soil_r.get("ph_value")
                if raw_ph is not None:
                    try:
                        v = float(raw_ph)
                        if 3.0 <= v <= 10.0:
                            ph_val = v
                            ph_source = "sol"
                    except (ValueError, TypeError):
                        pass

            # Priorité 3 : estimer depuis ph_estimate (texte ACIDE/NEUTRE/ALCALIN)
            if ph_val is None:
                ph_text = (soil_r.get("ph_estimate") or "").upper()
                if "ACIDE" in ph_text:
                    ph_val = 5.3; ph_source = "estimation (ACIDE)"
                elif "ALCALIN" in ph_text:
                    ph_val = 7.8; ph_source = "estimation (ALCALIN)"
                elif "NEUTRE" in ph_text:
                    ph_val = 6.5; ph_source = "estimation (NEUTRE)"

            if ph_val is not None:
                try:
                    ph_val = max(4.0, min(9.0, float(ph_val)))
                    if hasattr(self, '_sl_ph'):
                        self._sl_ph.setValue(int(ph_val * 10))
                    if hasattr(self, '_lbl_ph'):
                        self._lbl_ph.setText(f"{ph_val:.1f}")
                    mods.append(f"pH {ph_val:.1f} (depuis {ph_source})")
                except Exception:
                    pass

            # ── Stade phénologique — table de correspondance étendue ──────────
            _STAGE_MAP = {
                "germination":            "Germination",
                "levée":                  "Germination",
                "emergence":              "Germination",
                "seedling":               "Germination",
                "croissance":             "Croissance végétative",
                "vegetative":             "Croissance végétative",
                "végétatif":              "Croissance végétative",
                "growth":                 "Croissance végétative",
                "tallage":                "Tallage/Ramification",
                "ramification":           "Tallage/Ramification",
                "tillering":              "Tallage/Ramification",
                "branching":              "Tallage/Ramification",
                "floraison":              "Floraison",
                "flowering":              "Floraison",
                "anthèse":                "Floraison",
                "anthesis":               "Floraison",
                "fructification":         "Fructification",
                "fruiting":               "Fructification",
                "fruit":                  "Fructification",
                "grain fill":             "Fructification",
                "remplissage":            "Fructification",
                "maturité":               "Maturité",
                "maturity":               "Maturité",
                "mature":                 "Maturité",
                "ripening":               "Maturité",
                "grain maturation":       "Maturité",
                "récolte":                "Récolte",
                "harvest":                "Récolte",
                "harvesting":             "Récolte",
            }

            stage = (plant_r.get("growth_stage") or "").strip()
            if stage and hasattr(self, '_f_std'):
                stages = [self._f_std.itemText(i) for i in range(self._f_std.count())]
                # Build reverse map: FR stage name → current-lang stage name
                _stages_fr = ["Germination","Croissance végétative","Tallage/Ramification",
                               "Floraison","Fructification","Maturité","Récolte"]
                _stages_cur = I18n.stage_list()
                _fr_to_cur  = dict(zip(_stages_fr, _stages_cur))
                stage_lower = stage.lower()
                matched_stage = False

                # Niveau 1 : table de correspondance étendue (FR interne → langue courante)
                for key_stage, val_stage_fr in _STAGE_MAP.items():
                    val_stage = _fr_to_cur.get(val_stage_fr, val_stage_fr)
                    if key_stage in stage_lower and (val_stage in stages or val_stage_fr in stages):
                        final = val_stage if val_stage in stages else val_stage_fr
                        self._f_std.setCurrentText(final)
                        mods.append(f"stade ({final})")
                        matched_stage = True
                        break

                # Niveau 2 : correspondance substring directe
                if not matched_stage:
                    for s_item in stages:
                        if s_item.lower() in stage_lower or stage_lower in s_item.lower():
                            self._f_std.setCurrentText(s_item)
                            mods.append(f"stade ({s_item})")
                            break

            if mods:
                self._status(f"✅ Auto-rempli : {', '.join(mods)}")
                for field in [getattr(self, '_f_culture', None), getattr(self, '_f_sol', None),
                              getattr(self, '_f_std', None)]:
                    if field: self._flash_field(field)
            else:
                self._status(t("autofill_no_fields"))
        except Exception:
            pass

    def _flash_field(self, field):
        orig = field.styleSheet()
        c = C()
        field.setStyleSheet(f"border:2px solid {c['success']};")
        QTimer.singleShot(2500, lambda: field.setStyleSheet(orig))

    #  Page 1 — Paramètres culture
    def _pg_params(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("🌱", t("page_crop_title")))
        lay.addWidget(mk_lbl(
            (t("img_params_hint")),
            S().font_size_body - 1, False, c["text2"], wrap=True
        ))
        lay.addSpacing(8)

        card = mk_card()
        cl   = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        font_cb = QFont(S().font_family, S().font_size_body)

        def _row(label_txt: str, widget) -> QVBoxLayout:
            """Crée un groupe label + widget en colonne (pas de débordement)."""
            vb = QVBoxLayout(); vb.setSpacing(3)
            lbl = mk_lbl(label_txt, S().font_size_body - 1, False, c["text2"])
            lbl.setWordWrap(True)
            vb.addWidget(lbl)
            widget.setFont(font_cb)
            widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            vb.addWidget(widget)
            return vb

        def _pair(label1, w1, label2, w2):
            """Deux champs côte à côte — chacun avec stretch égal."""
            row = QHBoxLayout(); row.setSpacing(12)
            for lbl_t, w in [(label1, w1), (label2, w2)]:
                vb = QVBoxLayout(); vb.setSpacing(3)
                lbl = mk_lbl(lbl_t, S().font_size_body - 1, False, c["text2"])
                lbl.setWordWrap(True)
                vb.addWidget(lbl)
                w.setFont(font_cb)
                w.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
                vb.addWidget(w)
                row.addLayout(vb, 1)
            cl.addLayout(row)

        # ── Ligne 1 : Culture + Localisation ────────────────────────────────
        self._f_culture = QComboBox()
        self._f_culture.addItems(I18n.crop_list())
        self._f_loc = QLineEdit("")
        self._f_loc.setPlaceholderText("Ex: Garoua, Yaoundé, Abidjam...")
        _pair(t("field_crop_type"), self._f_culture,
              t("field_location"),   self._f_loc)

        # ── Ligne 2 : Superficie + Type de sol ──────────────────────────────
        self._f_sup = QLineEdit("2.5")
        self._f_sol = QComboBox()
        self._f_sol.addItems(I18n.soil_list())
        self._f_sol.setCurrentText(I18n.t_soil("Limoneux"))
        _pair(t("field_area"),      self._f_sup,
              t("field_soil_type"), self._f_sol)

        # ── Ligne 3 : Irrigation + Fertilisation ────────────────────────────
        self._f_irr = QComboBox()
        self._f_irr.addItems([t("irr_rain"), t("irr_drip"), t("irr_sprinkler"), t("irr_flood"), t("irr_gravity")])
        self._f_fer = QComboBox()
        self._f_fer.addItems([t("fer_none"), t("fer_npk"), t("fer_organic"), t("fer_mixed"), t("fer_bio")])
        _pair(t("field_irrigation"),    self._f_irr,
              t("field_fertilization"), self._f_fer)

        # ── Ligne 4 : Stade phénologique + Variété ──────────────────────────
        self._f_std = QComboBox()
        self._f_std.addItems(I18n.stage_list())
        self._f_std.setCurrentIndex(1)
        self._f_var = QLineEdit()
        self._f_var.setPlaceholderText(t("field_variety_hint"))
        _pair(t("field_stage"),   self._f_std,
              t("field_variety"), self._f_var)

        cl.addWidget(mk_hline(c["surface2"]))

        ph_row = QHBoxLayout()
        ph_row.addWidget(mk_lbl(t("field_ph"), S().font_size_body, False, c["text2"]))
        ph_row.addStretch()
        self._lbl_ph = mk_lbl("6.5", S().font_size_body + 4, True, c["highlight"])
        ph_row.addWidget(self._lbl_ph)
        cl.addLayout(ph_row)

        self._sl_ph = QSlider(Qt.Horizontal)
        self._sl_ph.setRange(40, 90); self._sl_ph.setValue(65)
        self._sl_ph.valueChanged.connect(lambda v: self._lbl_ph.setText(f"{v/10:.1f}"))
        cl.addWidget(self._sl_ph)
        cl.addWidget(mk_lbl(
            t("ph_scale"),
            S().font_size_body - 3, False, c["text2"]
        ))

        lay.addWidget(card)
        lay.addSpacing(12)

        # Bouton recalcul prédiction (visible après analyse)
        self._btn_recalc = QPushButton(t("btn_recalc"))
        self._btn_recalc.setMinimumHeight(38)
        self._btn_recalc.setObjectName("btn_secondary")
        self._btn_recalc.setFont(QFont(S().font_family, S().font_size_body))
        self._btn_recalc.setToolTip((t("btn_recalc_tip")))
        self._btn_recalc.clicked.connect(self._recalculate_prediction)
        self._btn_recalc.setVisible(bool(self._analysis))
        lay.addWidget(self._btn_recalc)

        # ── Validation en temps réel avec Validators ──────────────────────────
        def _validate_superficie(text):
            ok, err = Validators.validate_superficie(text)
            if not ok and text:
                self._f_sup.setStyleSheet(f"border:1.5px solid {C()['error']};border-radius:{S().btn_radius}px;")
                self._f_sup.setToolTip(err or "")
            else:
                self._f_sup.setStyleSheet("")
                self._f_sup.setToolTip("")

        def _validate_ph(val):
            ok, msg = Validators.validate_ph(val / 10.0)
            if not ok:
                self._sl_ph.setStyleSheet("QSlider::handle:horizontal{background:#EF5350;}")
                self._lbl_ph.setStyleSheet(f"color:{C()['error']};background:transparent;border:none;")
            elif msg:
                self._sl_ph.setStyleSheet("QSlider::handle:horizontal{background:#FFD54F;}")
                self._lbl_ph.setStyleSheet(f"color:{C()['warning']};background:transparent;border:none;")
            else:
                self._sl_ph.setStyleSheet("")
                self._lbl_ph.setStyleSheet(f"color:{C()['highlight']};background:transparent;border:none;")

        def _validate_localisation(text):
            ok, err = Validators.validate_localisation(text)
            if not ok and text:
                self._f_loc.setStyleSheet(f"border:1.5px solid {C()['error']};border-radius:{S().btn_radius}px;")
                self._f_loc.setToolTip(err or "")
            else:
                self._f_loc.setStyleSheet("")
                self._f_loc.setToolTip("")

        self._f_sup.textChanged.connect(_validate_superficie)
        self._sl_ph.valueChanged.connect(_validate_ph)
        self._f_loc.textChanged.connect(_validate_localisation)

        # Connecter les champs pour mise à jour automatique si analyse disponible
        def _on_param_change(*args):
            if self._analysis and hasattr(self, '_btn_recalc'):
                self._btn_recalc.setVisible(True)
                self._btn_recalc.setText(t("btn_recalc_changed"))
        for field in [self._f_culture, self._f_sol, self._f_irr, self._f_fer]:
            field.currentIndexChanged.connect(_on_param_change)
        self._sl_ph.valueChanged.connect(_on_param_change)
        self._f_sup.textChanged.connect(_on_param_change)

        nav = QHBoxLayout()
        b1 = mk_nav_btn(t("btn_prev_images"), is_next=False)
        b1.clicked.connect(lambda: self._navigate(self.PAGE_IMAGES)); nav.addWidget(b1)
        nav.addStretch()
        b2 = mk_nav_btn(t("btn_next_weather"), is_next=True)
        b2.clicked.connect(lambda: self._navigate(self.PAGE_WEATHER)); nav.addWidget(b2)
        lay.addLayout(nav)
        lay.addStretch()
        return page

    #  Page 2 — Météo
    # ══════════════════════════════════════════════════════════
    def _pg_weather(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("🌦️", t("page_weather_title")))
        if not self._weather.is_available():
            warn = mk_lbl(
                (t("weather_key_missing")),
                S().font_size_body - 1, False, c["warning"]
            )
            warn.setWordWrap(True); lay.addWidget(warn)
        lay.addSpacing(6)

        sc = mk_card(); sl = QHBoxLayout(sc)
        sl.setContentsMargins(14,10,14,10); sl.setSpacing(10)
        self._w_input = QLineEdit()
        self._w_input.setFont(QFont(S().font_family, S().font_size_body))
        self._w_input.setPlaceholderText(t("weather_city_hint"))
        if hasattr(self, '_f_loc'):
            self._w_input.setText(self._f_loc.text())
        self._w_input.returnPressed.connect(self._fetch_weather)
        sl.addWidget(self._w_input, 1)
        btn_w = QPushButton(t("btn_weather_get"))
        btn_w.setMinimumHeight(40)
        btn_w.setFont(QFont(S().font_family, S().font_size_body))
        btn_w.clicked.connect(self._fetch_weather)
        sl.addWidget(btn_w)
        lay.addWidget(sc); lay.addSpacing(8)

        self._weath_cont = QWidget(); self._weath_cont.setStyleSheet("background:transparent;")
        self._weath_lay  = QVBoxLayout(self._weath_cont)
        self._weath_lay.setContentsMargins(0,0,0,0); self._weath_lay.setSpacing(10)
        self._show_w_placeholder()
        lay.addWidget(self._weath_cont); lay.addSpacing(14)

        nav = QHBoxLayout()
        b1 = mk_nav_btn(t("btn_prev_crop"), is_next=False)
        b1.clicked.connect(lambda: self._navigate(self.PAGE_PARAMS)); nav.addWidget(b1)
        nav.addStretch()
        self._btn_analyse = QPushButton(t("btn_launch_analysis"))
        self._btn_analyse.setMinimumHeight(max(40, S().font_size_body * 3 + 6))
        self._btn_analyse.setFont(QFont(S().font_family, S().font_size_body + 2, QFont.Bold))
        self._btn_analyse.setStyleSheet(f"""
            QPushButton {{
                background-color: {c['accent']};
                color: white;
                border-radius: {S().card_radius}px;
                border: none;
                padding: 12px 28px;
            }}
            QPushButton:hover {{ background-color: {c['highlight']}; color: {HT()}; }}
            QPushButton:disabled {{ background-color: {c['surface2']}; color: {c['text2']}; }}
        """)
        self._btn_analyse.clicked.connect(self._run_analysis)
        nav.addWidget(self._btn_analyse)
        lay.addLayout(nav); lay.addStretch()
        return page

    def _clr_layout(self, lay):
        while lay.count():
            item = lay.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            elif item.layout(): self._clr_layout(item.layout())

    def _show_w_placeholder(self):
        self._clr_layout(self._weath_lay); c = C()
        card = mk_card(); cl = QVBoxLayout(card); cl.setContentsMargins(30,36,30,36)
        pl = mk_lbl(
            t("weather_enter_city") + t("weather_no_data_avg"),
            S().font_size_body, False, c["text2"]
        )
        pl.setAlignment(Qt.AlignCenter); cl.addWidget(pl); self._weath_lay.addWidget(card)

    def _fetch_weather(self):
        city = self._w_input.text().strip() or (
            self._f_loc.text().strip() if hasattr(self, "_f_loc") else ""
        )
        if not city:
            QMessageBox.critical(self,
                t("status_error"),
                t("weather_city_hint"))
            return
        if not self._weather.is_available():
            QMessageBox.warning(self, t("weather_missing_key"),
                "Ajoutez OPENWEATHER_API_KEY \nhttps://openweathermap.org/api")
            return
        self._status(t("weather_loading", city=city))
        self._clr_layout(self._weath_lay)
        card = mk_card(); cl = QVBoxLayout(card); cl.setContentsMargins(20,20,20,20)
        cl.addWidget(mk_lbl(t("lbl_loading"), S().font_size_body))
        pb = QProgressBar(); pb.setRange(0,0); cl.addWidget(pb)
        self._weath_lay.addWidget(card)
        self._w_worker = WeatherWorker(self._weather, city)
        self._w_worker.done.connect(self._on_weather_ok)
        self._w_worker.error.connect(self._on_weather_err)
        self._w_worker.start()

    def _on_weather_ok(self, cur, fore):
        self._weather_data = {"current": cur, "forecast": fore}
        self._status(t("weather_loaded_ok", city=cur.get('city',''))); self._render_weather(cur, fore)

    def _on_weather_err(self, msg):
        self._clr_layout(self._weath_lay)
        e = mk_lbl(f"❌  {msg}", S().font_size_body, False, C()["error"]); e.setWordWrap(True)
        self._weath_lay.addWidget(e); self._status(t("weather_error_msg", msg=msg))

    def _render_weather(self, cur, fore):
        self._clr_layout(self._weath_lay); c = C()
        mc = mk_card(accent=True); ml = QVBoxLayout(mc)
        ml.setContentsMargins(20,16,20,16); ml.setSpacing(12)
        ml.addWidget(mk_lbl(f"{cur.get('city','?')}, {cur.get('country','')}",
                             S().font_size_title, True, c["highlight"]))
        ml.addWidget(mk_lbl(cur.get("description",""), S().font_size_body, False, c["text2"]))
        ml.addWidget(mk_hline(c["surface2"]))

        sg = QGridLayout(); sg.setSpacing(8)
        stats = [
            ("🌡️", f"{cur.get('temperature','?')}°C",  t("weather_temperature"), 0, 0),
            ("💧", f"{cur.get('humidity','?')}%",       t("weather_humidity"),    0, 1),
            ("💨", f"{cur.get('wind_speed','?')} km/h", t("weather_wind"),        0, 2),
            ("☁️", f"{cur.get('clouds','?')}%",         t("section_weather"),     0, 3),
            ("🌅", cur.get("sunrise","?"),              t("weather_forecast").split()[0] if " " in t("weather_forecast") else "↑", 1, 0),
            ("🌇", cur.get("sunset","?"),               "↓",                      1, 1),
            ("👁️", f"{cur.get('visibility','?')} km",  t("result_confidence")[:5], 1, 2),
            ("📊", f"{cur.get('pressure','?')} hPa",    t("weather_pressure_lbl"), 1, 3),
        ]
        for icon, val, lbl_t, r, col in stats:
            sc2 = mk_card(); scl = QVBoxLayout(sc2)
            scl.setContentsMargins(8,8,8,8); scl.setAlignment(Qt.AlignCenter)
            scl.addWidget(mk_lbl(icon, S().font_size_body + 2))
            v = mk_lbl(str(val), S().font_size_body + 1, True, c["text"])
            v.setAlignment(Qt.AlignCenter); scl.addWidget(v)
            scl.addWidget(mk_lbl(lbl_t, S().font_size_body - 3, False, c["text2"]))
            sg.addWidget(sc2, r, col)
        ml.addLayout(sg); self._weath_lay.addWidget(mc)

        if fore:
            n_days = len(fore)
            self._weath_lay.addWidget(mk_lbl(
                t("weather_forecast_n", n=n_days),
                S().font_size_section, True, c["text"]
            ))

            # ── Répartition en 2 lignes de 7 jours ──────────────────────────
            half = (n_days + 1) // 2  # jours ligne 1 (≤7), reste ligne 2
            for row_idx in range(2):
                chunk = fore[row_idx * half : (row_idx + 1) * half]
                if not chunk:
                    break
                fw = QWidget(); fw.setStyleSheet("background:transparent;")
                fl = QHBoxLayout(fw); fl.setSpacing(6); fl.setContentsMargins(0, 0, 0, 0)
                for d in chunk:
                    dc = mk_card(); dl = QVBoxLayout(dc)
                    dl.setContentsMargins(8, 8, 8, 8); dl.setSpacing(3)
                    try:
                        dt = datetime.strptime(d["date"], "%Y-%m-%d").strftime("%a %d")
                    except Exception:
                        dt = d.get("date", "")
                    dl.addWidget(mk_lbl(dt, S().font_size_body - 1, True, c["highlight"]))
                    dl.addWidget(mk_lbl(
                        f"↑{d.get('temp_max','?')}° ↓{d.get('temp_min','?')}°",
                        S().font_size_body, False, c["text"]
                    ))
                    dl.addWidget(mk_lbl(
                        f"💧 {d.get('humidity_avg','?')}%",
                        S().font_size_body - 2, False, c["text2"]
                    ))
                    try:
                        rain_val = float(d.get('rain_total', 0) or 0)
                    except (TypeError, ValueError):
                        rain_val = 0.0
                    dl.addWidget(mk_lbl(
                        f"🌧️ {rain_val:.1f}mm",
                        S().font_size_body - 2, False, c["info"]
                    ))
                    dl.addWidget(mk_lbl(
                        d.get("description", "")[:16],
                        S().font_size_body - 3, False, c["text2"]
                    ))
                    fl.addWidget(dc)
                fl.addStretch()
                self._weath_lay.addWidget(fw)

        # ── Indicateur précision IA locale ───────────────────────────────────
        try:
            plant_clf = getattr(self._local.plant_model, '_clf', None) if self._local.plant_model else None
            soil_clf  = getattr(self._local.soil_model,  '_clf', None) if self._local.soil_model  else None

            ai_lines = []
            if plant_clf is not None:
                acc_p = getattr(plant_clf, 'accuracy_cv', None)
                ens_p = getattr(plant_clf, 'ensemble_used', False)
                if acc_p is not None:
                    acc_pct = int(round(acc_p * 100))
                    col_p   = c["success"] if acc_pct >= 90 else (c["warning"] if acc_pct >= 70 else c["error"])
                    mode_p  = "Ensemble RF+ET+GB" if ens_p else "RandomForest"
                    ai_lines.append((f'🌿 {t("img_plant_label")} — {mode_p} : {acc_pct}%', col_p))
                else:
                    ai_lines.append((t("ai_plant_model_ok"), c["info"]))
            else:
                ai_lines.append((t("ai_plant_heuristic"), c["warning"]))

            if soil_clf is not None:
                acc_s = getattr(soil_clf, 'accuracy_cv', None)
                ens_s = getattr(soil_clf, 'ensemble_used', False)
                if acc_s is not None:
                    acc_pct_s = int(round(acc_s * 100))
                    col_s     = c["success"] if acc_pct_s >= 90 else (c["warning"] if acc_pct_s >= 70 else c["error"])
                    mode_s    = "Ensemble RF+ET+GB" if ens_s else "RandomForest"
                    ai_lines.append((f"🪨 {t('img_soil_label')} — {mode_s} : {acc_pct_s}%", col_s))
                else:
                    ai_lines.append((t("ai_soil_model_ok"), c["info"]))
            else:
                ai_lines.append((t("ai_soil_heuristic"), c["warning"]))

            # Carte précision IA
            ai_card = mk_card(); ai_lay = QVBoxLayout(ai_card)
            ai_lay.setContentsMargins(14, 10, 14, 10); ai_lay.setSpacing(6)
            hdr_row = QHBoxLayout()
            hdr_row.addWidget(mk_lbl(t("lbl_local_accuracy"), S().font_size_body + 1, True, c["highlight"]))
            hdr_row.addStretch()
            # Mode réseau — badge court pour éviter le débordement
            online_mode = self._should_use_online() if hasattr(self, '_should_use_online') else False
            mode_lbl = t("mode_online_lbl") if online_mode else t("mode_offline_lbl")
            mode_col  = c["success"] if online_mode else c["info"]
            hdr_row.addWidget(mk_badge(mode_lbl, mode_col))
            ai_lay.addLayout(hdr_row)
            ai_lay.addWidget(mk_hline(c["surface2"]))
            for line_txt, line_col in ai_lines:
                row_ai = QHBoxLayout()
                lbl_ai = mk_lbl(line_txt, S().font_size_body - 1, False, line_col)
                lbl_ai.setWordWrap(True)
                row_ai.addWidget(lbl_ai, 1)
                # Barre de progression si précision dispo
                if "%" in line_txt and "non calculée" not in line_txt:
                    try:
                        pct_str = line_txt.split(":")[-1].strip().rstrip("%")
                        pct_val = int(pct_str)
                        pb_ai = QProgressBar(); pb_ai.setRange(0, 100); pb_ai.setValue(pct_val)
                        pb_ai.setFixedWidth(100); pb_ai.setFixedHeight(14); pb_ai.setFormat(f"{pct_val}%")
                        pb_ai.setStyleSheet(f"""
                            QProgressBar{{background:{'#C8D8C8' if S().is_light else c['surface2']};border-radius:7px;
                            text-align:center;color:white;font-size:10px;font-weight:bold;}}
                            QProgressBar::chunk{{background:{line_col};border-radius:7px;}}
                        """)
                        row_ai.addWidget(pb_ai)
                    except Exception:
                        pass
                ai_lay.addLayout(row_ai)
            self._weath_lay.addWidget(ai_card)
        except Exception:
            pass  # Ne jamais crasher la page météo à cause du widget précision

    #  Analyse principale
    # ══════════════════════════════════════════════════════════
    def _run_analysis(self):
        if not self._plant_path or not self._soil_path:
            QMessageBox.warning(self, t("img_missing_title"), t("img_missing_msg2"))
            return

        # Vérifier la validation des types d'image
        if hasattr(self, '_lbl_img_warn') and self._lbl_img_warn.isVisible():
            warn_txt = self._lbl_img_warn.text()
            if "🚫" in warn_txt:
                QMessageBox.critical(
                    self, t("img_invalid_title"),
                    t("img_invalid_msg2") + t("img_invalid_fix")
                )
                self._navigate(self.PAGE_IMAGES)
                return

        try:
            crop = self._default_crop_params()
        except Exception as e:
            crop = self._default_crop_params()

        if hasattr(self, '_btn_analyse'):
            self._btn_analyse.setEnabled(False)
            self._btn_analyse.setText(t("analysis_running"))

        use_online = self._should_use_online()

        if use_online:
            self._a_worker = OnlineAnalysisWorker(
                self._ai, self._plant_path, self._soil_path,
                self._weather_data, crop
            )
            self._a_worker.progress.connect(self._set_progress)
            self._a_worker.done.connect(self._on_done)
        else:
            self._status(t("analysis_local"))
            self._a_worker = LocalAnalysisWorker(
                self._local, self._plant_path, self._soil_path,
                weather=self._weather_data, crop_params=crop
            )
            self._a_worker.done.connect(
                lambda r: self._on_done_local(r, crop)
            )

        self._a_worker.error.connect(self._on_err)
        self._a_worker.start()

    def _on_done(self, result: dict):
        self._set_progress("")
        try:
            if hasattr(self, '_btn_analyse'):
                self._btn_analyse.setEnabled(True)
                self._btn_analyse.setText(t("btn_launch_analysis"))

            if not isinstance(result, dict):
                self._on_err(t("analysis_invalid_result"))
                return

            has_analyses = (result.get("plant_analysis") and result.get("soil_analysis"))
            online_success = result.get("success", False)

            if not online_success and not has_analyses:
                if self._is_online and self._ai is not None and self._ai.is_available():
                    self._fallback_to_local()
                else:
                    self._on_err(result.get("error", "Analyse échouée"))
                return

            enriched = self._enrich_with_yield(result)
            if not isinstance(enriched, dict): enriched = result
            enriched["report_id"] = f"AGR-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            enriched.setdefault("success", True)

            self._analysis = enriched
            model = result.get("model_used", "IA locale")
            cross = result.get("cross_validated", False)
            cross_coh = result.get("cross_coherence", 0)
            if cross:
                self._status(t("analysis_cross_ok", pct=f"{cross_coh*100:.0f}", model=model))
            else:
                self._status(f'{t("analysis_done")} — {model}')

            # ── Mise à jour automatique stade phénologique + pH depuis résultats ──
            try:
                pa = enriched.get("plant_analysis", {}) or {}
                sa = enriched.get("soil_analysis",  {}) or {}
                # Stade phénologique détecté — chercher dans les deux langues
                detected_stage = pa.get("growth_stage", "")
                if detected_stage and hasattr(self, '_f_std'):
                    stages = [self._f_std.itemText(i) for i in range(self._f_std.count())]
                    ds_lower = detected_stage.lower()
                    # Chercher dans la liste courante + noms FR équivalents
                    all_stage_names = set(stages)
                    all_stage_names.update(["Germination","Croissance végétative",
                        "Tallage/Ramification","Floraison","Fructification","Maturité","Récolte"])
                    for s_item in stages:
                        if s_item.lower() in ds_lower or ds_lower in s_item.lower():
                            self._f_std.setCurrentText(s_item)
                            break
                # pH depuis plante (priorité) ou sol
                ph_plant = pa.get("ph_from_plant")
                ph_soil  = sa.get("ph_value")
                ph_use   = ph_plant if ph_plant is not None else ph_soil
                if ph_use is not None:
                    try:
                        ph_use = max(4.0, min(9.0, float(ph_use)))
                        if hasattr(self, '_sl_ph'):
                            self._sl_ph.setValue(int(ph_use * 10))
                        if hasattr(self, '_lbl_ph'):
                            self._lbl_ph.setText(f"{ph_use:.1f}")
                    except (ValueError, TypeError):
                        pass
            except Exception:
                pass

            # ── Avertissement inversion d'images ──────────────────────────
            inv_warn = enriched.get("image_inversion_warning", "")
            if inv_warn:
                inv_detected = enriched.get("image_inversion_detected", False)
                box = QMessageBox(self)
                box.setWindowTitle(t("img_inversion_warn"))
                box.setText(inv_warn)
                if inv_detected:
                    box.setIcon(QMessageBox.Warning)
                    box.setInformativeText(t("img_inversion_msg"))
                    box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
                    box.setDefaultButton(QMessageBox.No)
                    if box.exec_() == QMessageBox.No:
                        self._set_progress("")
                        if hasattr(self, '_btn_analyse'):
                            self._btn_analyse.setEnabled(True)
                        self._navigate(self.PAGE_IMAGES)  # Retour à la page Images
                        return
                else:
                    box.setIcon(QMessageBox.Information)
                    box.setStandardButtons(QMessageBox.Ok)
                    box.exec_()

            self._rebuild_results()
            self._navigate(self.PAGE_DIAG)

            # ── Sauvegarder l'analyse dans l'historique API (arrière-plan) ──
            try:
                if _HAS_AUTH and AuthSession.get().is_logged_in:
                    yp   = enriched.get("yield_prediction", {}) or {}
                    cp   = enriched.get("crop_params", {}) or {}
                    pa   = enriched.get("plant_analysis", {}) or {}
                    AuthSession.get().save_analysis(
                        ana_type  = "disease",
                        crop      = cp.get("culture", ""),
                        location  = cp.get("localisation", ""),
                        score_agro= float(yp.get("score_agro", 0) or 0),
                        gain_fcfa = float((yp.get("economics", {}) or {}).get(
                                           "gain_optimized_fcfa", 0) or 0),
                        result    = {
                            "plant":    pa.get("primary_disease", ""),
                            "severity": pa.get("severity", ""),
                            "yield_current": yp.get("current_yield_tons_per_ha", 0),
                            "yield_optimized": yp.get("optimized_yield_tons_per_ha", 0),
                        }
                    )
            except Exception:
                pass

        except Exception as e:
            self._on_err(str(e))

    def _fallback_to_local(self):
        self._status(t("analysis_fallback_local"))
        crop = self._default_crop_params()
        self._a_worker = LocalAnalysisWorker(
            self._local, self._plant_path, self._soil_path,
            weather=self._weather_data, crop_params=crop
        )
        self._a_worker.done.connect(lambda r: self._on_done_local(r, crop))
        self._a_worker.error.connect(self._on_err)
        self._a_worker.start()

    def _on_done_local(self, result: dict, crop: dict = None):
        if not isinstance(result, dict):
            self._on_err(t("analysis_invalid_local")); return
        if hasattr(self, '_btn_analyse'):
            self._btn_analyse.setEnabled(True)
            self._btn_analyse.setText("🔬  " + t("btn_launch_full"))
        if crop is None:
            crop = self._default_crop_params()
        result["crop_params"] = crop
        result["success"]     = True
        self._on_done(result)

    def _recalculate_prediction(self):
        """Recalcule la prédiction de rendement avec les paramètres actuels."""
        if not self._analysis:
            return
        try:
            # Vider la prédiction en cache pour forcer le recalcul complet
            if "yield_prediction" in self._analysis:
                del self._analysis["yield_prediction"]
            # Vider aussi les crop_params en cache pour forcer la relecture des champs UI
            if "crop_params" in self._analysis:
                del self._analysis["crop_params"]

            enriched = self._enrich_with_yield(self._analysis)
            if isinstance(enriched, dict):
                self._analysis = enriched
            self._rebuild_results()
            self._navigate(self.PAGE_PRED)
            self._status(t("pred_recalc_ok"))
            if hasattr(self, '_btn_recalc'):
                self._btn_recalc.setText("🔄  Recalculer la prédiction de rendement")
        except Exception as e:
            self._status(t("pred_recalc_err", e=str(e)))

    def _enrich_with_yield(self, result: dict) -> dict:
        try:
            if not isinstance(result, dict):
                return {"success": False, "error": t("pred_invalid_title")}

            plant = result.get("plant_analysis", {}) or {}
            soil  = result.get("soil_analysis",  {}) or {}

            # ── TOUJOURS lire les valeurs fraîches depuis l'interface ──────────
            try:
                cp_fresh = self._default_crop_params()
            except Exception:
                # Fallback si les widgets n'existent pas encore
                cp_cache_tmp = result.get("crop_params", {}) or {}
                cp_fresh = cp_cache_tmp if cp_cache_tmp else self._default_crop_params()

            # Fusionner : les valeurs fraîches UI écrasent le cache
            cp_cache = result.get("crop_params", {}) or {}
            cp = {**cp_cache, **cp_fresh}  # cp_fresh prioritaire

            # ── Extraire les valeurs pour la prédiction ─────────────────────
            disease_sev   = plant.get("severity", "medium") or "medium"
            # Priorité sol : détection IA > champ UI
            soil_type_ai  = soil.get("soil_type", "")
            soil_type_ui  = cp.get("type_sol", I18n.soil_list()[2])
            soil_type     = soil_type_ai if soil_type_ai else soil_type_ui

            crop          = cp.get("culture", I18n.crop_list()[0]) or I18n.crop_list()[0]
            irrigation    = cp.get("irrigation", t("irr_rain")) or t("irr_rain")
            fertilisation = cp.get("fertilisation", t("fer_none")) or t("fer_none")

            try:
                ph = float(cp.get("ph", 6.5) or 6.5)
                ph = max(4.0, min(9.0, ph))
            except (ValueError, TypeError):
                ph = 6.5

            try:
                superficie = float(cp.get("superficie", 2.0) or 2.0)
                if superficie <= 0:
                    superficie = 2.0
            except (ValueError, TypeError):
                superficie = 2.0

            yp = YieldPredictor.predict(
                crop=crop,
                disease_severity=disease_sev,
                soil_type=soil_type,
                weather=self._weather_data,
                ph_value=ph,
                irrigation=irrigation,
                fertilisation=fertilisation,
                superficie=superficie,
                # BUG FIX M1: stade manquant → _stage_factor() retournait toujours 1.0
                stade=cp.get("stade", ""),
                # BUG FIX M3: localisation manquante → uncertainty_pct +2% injustifié
                localisation=cp.get("localisation", ""),
            )
            # En mode en ligne, enrichir la prédiction avec les données FAO réelles (FAOSTAT)
            # En local, on utilise les données embarquées — en ligne, on récupère les valeurs 2022-2023
            if isinstance(yp, dict) and self._is_online:
                try:
                    fao_online = YieldPredictor._get_fao_data_online(crop)
                    if fao_online.get("source", "").startswith("FAOSTAT"):
                        # Remplacer base_yield par la donnée FAO réelle si plausible
                        fao_base = float(fao_online.get("baseline", 0) or 0)
                        if fao_base > 0:
                            yp["base_yield"] = fao_base
                            yp["fao_source"]  = fao_online.get("source", "FAOSTAT en ligne")
                            # Recalculer le potentiel si disponible
                            fao_pot = float(fao_online.get("potential", 0) or 0)
                            if fao_pot > 0:
                                yp["potential_yield_fao"] = fao_pot
                except Exception:
                    pass  # Fallback silencieux sur données locales
            if isinstance(yp, dict):
                # ── CORRECTIF: ajouter les clés manquantes attendues par _pg_pred ──
                # base_yield = rendement de référence FAO (même que potential_yield_fao / 2.5)
                if "base_yield" not in yp:
                    # Lire le rendement de base FAO depuis la table statique
                    from yield_prediction import YieldPredictor as _YP
                    raw_base = float(_YP.BASE.get(crop, 0) or 0)
                    fao_pot  = float(yp.get("potential_yield_fao", 0) or 0)
                    yp["base_yield"] = raw_base if raw_base > 0 else round(fao_pot / 2.5, 3)

                # improvement_percentage = (opt - cur) / potential * 100
                cur = float(yp.get("current_yield_tons_per_ha", 0) or 0)
                opt = float(yp.get("optimized_yield_tons_per_ha", 0) or 0)
                pot = float(yp.get("potential_yield_fao", 1) or 1)
                if pot > 0 and opt > cur:
                    yp["improvement_percentage"] = round((opt - cur) / pot * 100, 1)
                else:
                    yp["improvement_percentage"] = 0.0

                # gap_to_fao_pct = (pot - cur) / pot * 100
                if pot > 0:
                    yp["gap_to_fao_pct"] = round((pot - cur) / pot * 100, 1)
                else:
                    yp["gap_to_fao_pct"] = 0.0

                # fao_source alias
                if "fao_source" not in yp:
                    yp["fao_source"] = yp.get("fao_data_source", "FAO local")

                result["yield_prediction"] = yp
            result["crop_params"] = cp

        except Exception as e:
            if not isinstance(result, dict):
                return {"success": False, "error": str(e)}
        return result

    def _on_err(self, msg):
        self._set_progress("")
        if hasattr(self, '_btn_analyse'):
            self._btn_analyse.setEnabled(True)
            self._btn_analyse.setText("🔬  " + t("btn_launch_full"))
        self._status(f"❌  {msg}")
        QMessageBox.critical(self, t("analysis_error"), msg)

    #  Page 3 — Diagnostic
    # ══════════════════════════════════════════════════════════
    def _pg_diag(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("🔬", t("page_diag_title")))

        if not self._analysis or not isinstance(self._analysis, dict):
            info = mk_card()
            il   = QVBoxLayout(info); il.setContentsMargins(24,24,24,24)
            il.addWidget(mk_lbl(t("diag_no_analysis"),
                                S().font_size_body+2, True, c["info"]))
            il.addWidget(mk_lbl(t("diag_no_analysis_hint"),
                                S().font_size_body, False, c["text2"]))
            lay.addWidget(info); lay.addStretch(); return page

        r     = self._analysis
        plant = r.get("plant_analysis", {}) or {}
        soil  = r.get("soil_analysis",  {}) or {}
        cp    = r.get("crop_params",    {}) or {}
        yp    = r.get("yield_prediction",{}) or {}
        cross = r.get("cross_validated", False)
        cross_coh = r.get("cross_coherence", 0)

        # ── Bannière croisement ──────────────────────────────────────────────
        if cross:
            xc = mk_card(accent=True)
            xl = QHBoxLayout(xc); xl.setContentsMargins(16,10,16,10)
            coh_color = c["success"] if cross_coh >= 0.6 else c["warning"]
            xl.addWidget(mk_lbl("🔀", S().font_size_body+6))
            xv = QVBoxLayout(); xv.setSpacing(2)
            lbl_cross_title = mk_lbl(t("diag_cross_title"), S().font_size_body+1, True, coh_color, wrap=True)
            lbl_cross_title.setWordWrap(True)
            xv.addWidget(lbl_cross_title)
            lbl_cross_note = mk_lbl(r.get("cross_note",""), S().font_size_body-1, False, c["text2"], wrap=True)
            lbl_cross_note.setWordWrap(True)
            xv.addWidget(lbl_cross_note)
            if not r.get("cross_disease_ok"):
                lbl_sev = mk_lbl(f"⚠️ {r.get('_severity_note','')}", S().font_size_body-1, False, c["warning"], wrap=True)
                lbl_sev.setWordWrap(True)
                xv.addWidget(lbl_sev)
            if not r.get("cross_soil_ok"):
                lbl_soil_note = mk_lbl(f"ℹ️ {r.get('_soil_note','')}", S().font_size_body-1, False, c["info"], wrap=True)
                lbl_soil_note.setWordWrap(True)
                xv.addWidget(lbl_soil_note)
            xl.addLayout(xv, 1)
            coh_bar = QProgressBar()
            coh_bar.setRange(0,100); coh_bar.setValue(int(cross_coh*100))
            coh_bar.setFixedWidth(max(80, S().sidebar_width // 2))
            coh_bar.setFixedHeight(max(12, S().font_size_body - 2))
            coh_bar.setFormat(f"{cross_coh*100:.0f}%")
            coh_bar.setStyleSheet(f"""
                QProgressBar{{background:{'#C8D8C8' if S().is_light else c['surface2']};border-radius:8px;
                text-align:center;color:white;font-weight:bold;}}
                QProgressBar::chunk{{background:{coh_color};border-radius:8px;}}
            """)
            xl.addWidget(coh_bar)
            lay.addWidget(xc)

        # ── Bannière avertissement inversion ─────────────────────────────────
        inv_warn = r.get("image_inversion_warning", "")
        if inv_warn:
            inv_detected = r.get("image_inversion_detected", False)
            inv_card = mk_card()
            inv_card.setStyleSheet(
                f"QFrame#card{{background:{c['warning']}22;"
                f"border:2px solid {c['warning']};border-radius:{S().card_radius}px;}}"
            )
            inv_l = QVBoxLayout(inv_card); inv_l.setContentsMargins(16, 12, 16, 12); inv_l.setSpacing(6)
            title_row = QHBoxLayout()
            title_row.addWidget(mk_lbl(
                "⚠️  " + (t("diag_inversion_detected") if inv_detected else t("diag_inversion_check")),
                S().font_size_body + 1, True, c["warning"]
            ))
            title_row.addStretch()
            inv_l.addLayout(title_row)
            for line in inv_warn.split("\n"):
                if line.strip():
                    inv_l.addWidget(mk_lbl(line, S().font_size_body - 1, False, c["text"], wrap=True))
            lay.addWidget(inv_card)

        # ── En-tête rapport ──────────────────────────────────────────────────
        hdr = mk_card(accent=True); hl = QVBoxLayout(hdr)
        hl.setContentsMargins(20,16,20,16)
        ir = QHBoxLayout()
        ir.addWidget(mk_lbl(f"🆔 {r.get('report_id','N/A')}", S().font_size_body-1, False, c["text2"]))
        ir.addStretch()
        ir.addWidget(mk_lbl(f"📅 {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                             S().font_size_body-1, False, c["text2"]))
        hl.addLayout(ir)

        score = int(yp.get("score_agro", 50) or 50)
        score_col = c["error"] if score < 40 else (c["warning"] if score < 65 else c["success"])
        sr = QHBoxLayout()
        sr.addWidget(mk_lbl(t("diag_score_label"), S().font_size_body, True, c["text2"]))
        sr.addStretch()
        sr.addWidget(mk_lbl(f"{score}/100", S().font_size_section+4, True, score_col))
        hl.addLayout(sr)

        score_bar = QProgressBar(); score_bar.setRange(0,100); score_bar.setValue(score)
        score_bar.setFixedHeight(max(12, S().font_size_body)); score_bar.setFormat(f"{score}%")
        _sb_bg = "#C8D8C8" if S().is_light else c['surface2']
        score_bar.setStyleSheet(f"""
            QProgressBar{{background:{_sb_bg};border-radius:9px;
            text-align:center;color:{c['text']};font-weight:bold;
            border:{'1px solid ' + c['border'] if S().is_light else 'none'};}}
            QProgressBar::chunk{{background:{score_col};border-radius:9px;}}
        """)
        hl.addWidget(score_bar)
        lay.addWidget(hdr)

        # ── Analyse plante COMPLÈTE ──────────────────────────────────────────
        disease  = plant.get("primary_disease", "Inconnu")
        conf     = plant.get("confidence", 0)
        severity = plant.get("severity", "")
        if not isinstance(severity, str): severity = str(severity) if severity else ""

        sev_colors = {"high": c["error"], "medium": c["warning"], "low": c["success"]}
        sev_txt    = {"high": t("diag_severity_high"), "medium": t("diag_severity_medium"), "low": t("diag_severity_low")}

        pc = mk_card(); pl = QVBoxLayout(pc); pl.setContentsMargins(18,14,18,14); pl.setSpacing(10)
        pr = QHBoxLayout()
        pr.addWidget(mk_lbl(t("diag_plant_section"), S().font_size_section, True, c["highlight"]))
        pr.addStretch()
        badge_text  = sev_txt.get(severity, severity.upper()) if severity else "N/A"
        badge_color = sev_colors.get(severity, c["info"])
        pr.addWidget(mk_badge(badge_text, badge_color))
        pl.addLayout(pr)

        stats_row = QHBoxLayout(); stats_row.setSpacing(8)
        mini_cards = []
        mini_cards.append(mk_mini_stat("🦠", disease[:28] if disease else "Inconnu",
                                         t("nav_diagnostic"), sev_colors.get(severity, c["text"])))
        if plant.get("crop_type"):
            mini_cards.append(mk_mini_stat("🌾", str(plant["crop_type"])[:22],
                                             t("diag_crop_detected"), c["info"]))
        if plant.get("growth_stage"):
            mini_cards.append(mk_mini_stat("📅", str(plant["growth_stage"])[:24],
                                             t("diag_stage_label"), c["text"]))
        try:
            conf_pct = f"{float(conf)*100:.0f}%" if isinstance(conf, (int,float)) else str(conf)
        except: conf_pct = "N/A"
        mini_cards.append(mk_mini_stat("📊", conf_pct, t("diag_confidence"), c["highlight"]))
        for mc in mini_cards:
            mc.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            stats_row.addWidget(mc, 1)
        pl.addLayout(stats_row)

        # Impact sur rendement
        if plant.get("estimated_yield_impact"):
            lbl_yi = mk_lbl(f'{t("diag_yield_impact")} {plant["estimated_yield_impact"]}',
                             S().font_size_body-1, True, c["warning"], wrap=True)
            lbl_yi.setWordWrap(True)
            pl.addWidget(lbl_yi)

        # Symptômes (TOUS affichés)
        symptoms = plant.get("symptoms", [])
        if symptoms and isinstance(symptoms, list):
            pl.addWidget(mk_lbl(t("diag_symptoms"), S().font_size_body-1, True, c["text2"]))
            for s in symptoms:
                if s:
                    row = QHBoxLayout()
                    row.addWidget(mk_lbl("  •", S().font_size_body, True, c["accent"]))
                    lbl_s = mk_lbl(str(s), S().font_size_body, False, c["text"], wrap=True)
                    lbl_s.setWordWrap(True)
                    row.addWidget(lbl_s, 1)
                    pl.addLayout(row)

        # Notes phénologiques
        if plant.get("phenological_notes"):
            pl.addWidget(mk_hline(c["surface2"]))
            pl.addWidget(mk_lbl(f'{t("diag_pheno_notes")} {plant["phenological_notes"]}',
                                 S().font_size_body-1, False, c["text2"], wrap=True))

        # Avertissement heuristique local
        if plant.get("heuristic_warning"):
            warn_fr = mk_card(); wl = QVBoxLayout(warn_fr)
            wl.setContentsMargins(12,8,12,8)
            wl.addWidget(mk_lbl(plant["heuristic_warning"], S().font_size_body-2,
                                 False, c["warning"], wrap=True))
            pl.addWidget(warn_fr)

        # Alternatives diagnostics locaux
        alternatives = plant.get("alternatives", [])
        if alternatives and isinstance(alternatives, list):
            pl.addWidget(mk_lbl(t("diag_alt_diag"), S().font_size_body-1, True, c["text2"]))
            for alt in alternatives:
                if isinstance(alt, dict):
                    alt_name = alt.get("name","")
                    alt_conf = float(alt.get("confidence",0) or 0)
                    lbl_alt = mk_lbl(f"  • {alt_name} ({alt_conf*100:.0f}%)",
                                     S().font_size_body-1, False, c["text2"], wrap=True)
                    lbl_alt.setWordWrap(True)
                    pl.addWidget(lbl_alt)
        lay.addWidget(pc)

        # ── Analyse sol COMPLÈTE ─────────────────────────────────────────────
        if soil and isinstance(soil, dict):
            sc = mk_card(); sl_lay = QVBoxLayout(sc)
            sl_lay.setContentsMargins(18,14,18,14); sl_lay.setSpacing(10)
            sr2 = QHBoxLayout()
            sr2.addWidget(mk_lbl(t("diag_soil_section"), S().font_size_section, True, c["highlight"]))
            sr2.addStretch()
            if soil.get("confidence"):
                conf_soil = float(soil["confidence"] or 0)
                sr2.addWidget(mk_badge(t("diag_confidence_pct", pct=f"{conf_soil*100:.0f}"), c["info"]))
            sl_lay.addLayout(sr2)

            sg = QGridLayout(); sg.setSpacing(8)
            sg.setColumnStretch(0, 1)
            sg.setColumnStretch(1, 1)
            _sf = t("diag_soil_fields")  # list of translated field names
            soil_fields = [
                (_sf[0], str(soil.get("soil_type","?")),         0, 0),
                (_sf[1], str(soil.get("texture","?")),            0, 1),
                (_sf[2], str(soil.get("organic_matter","?")),     1, 0),
                (_sf[3], str(soil.get("ph_estimate","?")),        1, 1),
                (_sf[4], str(soil.get("ph_value","?")),           2, 0),
                (_sf[5], str(soil.get("drainage","?")),           2, 1),
            ]
            if soil.get("structure"):
                soil_fields.append((_sf[6], str(soil["structure"]), 3, 0))
            if soil.get("color"):
                soil_fields.append((_sf[7], str(soil["color"]), 3, 1))

            for label, val, row_idx, col_idx in soil_fields:
                fr2 = QFrame()
                fr2.setStyleSheet(f"background:{c['surface2']};border-radius:{S().card_radius-2}px;")
                frl = QVBoxLayout(fr2); frl.setContentsMargins(10,8,10,8); frl.setSpacing(2)
                lk = mk_lbl(label, S().font_size_body-2, False, c["text2"], wrap=True)
                lk.setWordWrap(True)
                lv = mk_lbl(str(val), S().font_size_body, True, c["text"], wrap=True)
                lv.setWordWrap(True)
                frl.addWidget(lk); frl.addWidget(lv)
                sg.addWidget(fr2, row_idx, col_idx)
            sl_lay.addLayout(sg)

            suitable_crops = soil.get("suitable_crops", [])
            if suitable_crops and isinstance(suitable_crops, list):
                crops_str = ", ".join([str(cr) for cr in suitable_crops[:8]])
                sl_lay.addWidget(mk_lbl(f'{t("diag_suitable_crops")} {crops_str}',
                                         S().font_size_body-1, False, c["info"], wrap=True))

            # Recommandations sol (TOUTES)
            soil_recs = soil.get("recommendations", [])
            if soil_recs and isinstance(soil_recs, list):
                sl_lay.addWidget(mk_lbl(t("diag_soil_recs"),
                                         S().font_size_body-1, True, c["text2"]))
                for sr_item in soil_recs:
                    row = QHBoxLayout()
                    row.addWidget(mk_lbl("  •", S().font_size_body, True, c["accent"]))
                    lbl_sr = mk_lbl(str(sr_item), S().font_size_body, False, c["text"])
                    lbl_sr.setWordWrap(True)
                    row.addWidget(lbl_sr, 1)
                    sl_lay.addLayout(row)

            if soil.get("heuristic_warning"):
                warn_s = mk_card(); wsl = QVBoxLayout(warn_s)
                wsl.setContentsMargins(12,8,12,8)
                wsl.addWidget(mk_lbl(soil["heuristic_warning"], S().font_size_body-2,
                                      False, c["warning"], wrap=True))
                sl_lay.addWidget(warn_s)
            lay.addWidget(sc)

        # ── Section RAVAGEURS ────────────────────────────────────────────────
        cp_culture   = cp.get("culture", "")
        pest_ai      = plant.get("pest_detected", []) or []
        pest_risk_ai = plant.get("pest_risk", "") or ""

        # Détection heuristique locale si image plante disponible
        pest_heuristic = {}
        if hasattr(self, "_plant_path") and self._plant_path:
            try:
                from pest_detection import detect_pests_heuristic
                pest_heuristic = detect_pests_heuristic(
                    self._plant_path,
                    crop=cp_culture,
                    weather=self._weather_data,
                ) or {}
            except Exception:
                pest_heuristic = {}

        # Importer les helpers de traduction
        try:
            from pest_detection import (PEST_DATABASE, CROP_PEST_PRIORITY,
                                        _pest_name, _pest_cues, _pest_urgency,
                                        _pest_threshold, _pest_monitoring,
                                        _pest_cultural, _pest_risk_label,
                                        _pest_crops)
        except Exception:
            PEST_DATABASE = {}; CROP_PEST_PRIORITY = {}
            def _pest_name(d): return d.get("en", d.get("fr", ""))
            def _pest_cues(d): return d.get("visual_cues", [])
            def _pest_urgency(d): return d.get("urgency", "")
            def _pest_threshold(d): return d.get("economic_threshold", "")
            def _pest_monitoring(d): return d.get("monitoring", "")
            def _pest_cultural(d): return d.get("treatment", {}).get("cultural", [])
            def _pest_risk_label(l): return l
            def _pest_crops(d): return d.get("crops", [])

        # Fusionner suspects IA + heuristique
        all_suspects = []
        if pest_ai and isinstance(pest_ai, list):
            for pid in pest_ai:
                if pid in PEST_DATABASE:
                    db = PEST_DATABASE[pid]
                    all_suspects.append({
                        "pest_id": pid,
                        "name":    _pest_name(db),
                        "urgency": _pest_urgency(db),
                        "score":   0.9,
                        "source":  "AI" if I18n.get_language() == "en" else "IA",
                    })

        for s in pest_heuristic.get("suspects", []):
            pid = s.get("pest_id", "")
            if pid and not any(x["pest_id"] == pid for x in all_suspects):
                db  = PEST_DATABASE.get(pid, {})
                all_suspects.append({
                    **s,
                    "name":    _pest_name(db) if db else s.get("name", pid),
                    "urgency": _pest_urgency(db) if db else s.get("urgency", ""),
                    "source":  "heuristic" if I18n.get_language() == "en" else "heuristique",
                })

        # Niveau de risque — convertir vers langue active
        _raw_risk  = pest_risk_ai or pest_heuristic.get("pest_risk", "FAIBLE")
        risk_level = _pest_risk_label(_raw_risk)
        risk_col   = (c["error"]   if _raw_risk in ("ÉLEVÉ",  "HIGH") else
                     (c["warning"] if _raw_risk in ("MODÉRÉ", "MODERATE") else c["success"]))

        pest_card = mk_card()
        pest_card.setStyleSheet(
            f"QFrame#card{{background:{c['card_bg']};"
            f"border:1px solid {risk_col if all_suspects else c['surface2']};"
            f"border-radius:{S().card_radius}px;}}"
        )
        pestl = QVBoxLayout(pest_card); pestl.setContentsMargins(18,14,18,14); pestl.setSpacing(10)

        pest_hdr = QHBoxLayout()
        pest_hdr.addWidget(mk_lbl(t("diag_pest_section"), S().font_size_section, True, c["highlight"]))
        pest_hdr.addStretch()
        risk_badge_txt = t("diag_risk_level", level=risk_level)
        pest_hdr.addWidget(mk_badge(risk_badge_txt, risk_col))
        pestl.addLayout(pest_hdr)

        if pest_heuristic.get("note"):
            pestl.addWidget(mk_lbl(
                t("diag_pest_heuristic"),
                S().font_size_body-1, False, c["text2"]))

        if not all_suspects:
            pestl.addWidget(mk_lbl(
                t("diag_pest_none"),
                S().font_size_body, False, c["success"]))
        else:
            _n = len(all_suspects)
            _pest_lbl = (f"⚠️ {_n} suspect pest(s):" if I18n.get_language() == "en"
                         else f"⚠️ {_n} ravageur(s) suspect(s) :")
            pestl.addWidget(mk_lbl(_pest_lbl, S().font_size_body, True, c["warning"]))

            for s in all_suspects[:5]:
                sid  = s.get("pest_id", "")
                db   = PEST_DATABASE.get(sid, {})
                name = s.get("name") or _pest_name(db) if db else sid
                urg  = s.get("urgency") or _pest_urgency(db) if db else ""
                src  = s.get("source", "")

                s_card = QFrame()
                s_card.setStyleSheet(
                    f"QFrame{{background:{c['surface2']};border-radius:{S().card_radius-2}px;"
                    f"border:1px solid {c['border']};}}")
                sl2 = QVBoxLayout(s_card); sl2.setContentsMargins(12,8,12,8); sl2.setSpacing(4)
                hr2 = QHBoxLayout()
                lbl_sf = mk_lbl(f"🐛 {name}", S().font_size_body, True, c["text"], wrap=True)
                lbl_sf.setWordWrap(True)
                hr2.addWidget(lbl_sf, 1)
                hr2.addStretch()
                if src:
                    hr2.addWidget(mk_badge(src[:14], c["info"]))
                sl2.addLayout(hr2)

                # Urgence
                if urg:
                    lbl_urg = mk_lbl(f'{t("diag_pest_urgency")} {urg}',
                                     S().font_size_body-2, False, c["warning"])
                    lbl_urg.setWordWrap(True)
                    sl2.addWidget(lbl_urg)

                # Seuil économique — traduit
                thresh = _pest_threshold(db) if db else ""
                if thresh:
                    lbl_th = mk_lbl(f'{t("diag_pest_threshold")} {thresh}',
                                    S().font_size_body-2, False, c["text2"])
                    lbl_th.setWordWrap(True)
                    sl2.addWidget(lbl_th)

                # Signes visuels — traduits
                cues = s.get("visual_cues") or (_pest_cues(db) if db else [])
                if cues:
                    lbl_vis = mk_lbl("🔍 " + " | ".join(str(v)[:30] for v in cues[:2]),
                                     S().font_size_body-2, False, c["text2"], wrap=True)
                    sl2.addWidget(lbl_vis)

                # Traitements — labels traduits
                treat_db = db.get("treatment", {}) if db else {}
                _chem_lbl = "Chemical" if I18n.get_language() == "en" else "Chimique"
                _bio_lbl  = "Biological" if I18n.get_language() == "en" else "Bio"
                _cult_lbl = "Cultural" if I18n.get_language() == "en" else "Cultural"
                for items, cat_n, cat_ic in [
                    (treat_db.get("chemical", []), _chem_lbl, "🧪"),
                    (treat_db.get("organic",  []), _bio_lbl,  "🌿"),
                    (_pest_cultural(db) if db else [], _cult_lbl, "🪴"),
                ]:
                    if items:
                        lbl_tr = mk_lbl(f"{cat_ic} {cat_n} : {str(items[0])}",
                                        S().font_size_body-2, False, c["text2"], wrap=True)
                        lbl_tr.setWordWrap(True)
                        sl2.addWidget(lbl_tr)
                pestl.addWidget(s_card)

        # Ravageurs prioritaires pour la culture sélectionnée
        if cp_culture:
            try:
                priority_ids = CROP_PEST_PRIORITY.get(cp_culture, [])
                if priority_ids:
                    pestl.addWidget(mk_hline(c["surface2"]))
                    pestl.addWidget(mk_lbl(
                        t("diag_pest_priority_crop", crop=cp_culture),
                        S().font_size_body-1, True, c["text2"]))
                    prio_names = [_pest_name(PEST_DATABASE[pid]) for pid in priority_ids
                                  if pid in PEST_DATABASE]
                    pestl.addWidget(mk_lbl(
                        "  • " + "\n  • ".join(prio_names),
                        S().font_size_body-1, False, c["text2"], wrap=True))
            except Exception:
                pass
                pass

        lay.addWidget(pest_card)

        # ── Recommandations globales (TOUTES) ────────────────────────────────
        recs = r.get("recommendations", [])
        if not isinstance(recs, list): recs = []
        recs = [rec for rec in recs if isinstance(rec, dict)]
        if recs:
            lay.addWidget(mk_lbl(t("diag_recommendations"),
                                  S().font_size_section, True, c["highlight"]))
            for i, rec in enumerate(recs):
                lay.addWidget(self._mk_rec_card(rec, i))

        # Navigation
        nav = QHBoxLayout()
        b1 = mk_nav_btn(t("btn_prev_weather"), is_next=False)
        b1.clicked.connect(lambda: self._navigate(self.PAGE_WEATHER)); nav.addWidget(b1)
        nav.addStretch()
        # AgroBot shortcut
        if _CHATBOT_OK:
            b_bot = QPushButton("🤖  AgroBot")
            b_bot.setObjectName("btn_secondary")
            b_bot.setToolTip(t("chatbot_subtitle"))
            b_bot.clicked.connect(lambda: self._navigate(self.PAGE_CHATBOT))
            nav.addWidget(b_bot)
        b2 = mk_nav_btn(t("btn_next_treat"), is_next=True)
        b2.clicked.connect(lambda: self._navigate(self.PAGE_TREAT)); nav.addWidget(b2)
        lay.addLayout(nav)
        lay.addStretch()
        return page

    def _mk_rec_card(self, rec: dict, index: int = 0) -> QFrame:
        c = C(); card = mk_card(); lay = QVBoxLayout(card)
        lay.setContentsMargins(16,12,16,12); lay.setSpacing(8)
        prio   = rec.get("priority","advised")
        colors = {"urgent": c["error"], "important": c["warning"], "conseillé": c["info"], "advised": c["info"]}
        pc2    = colors.get(prio, c["info"])
        hr     = QHBoxLayout()
        nb_size = max(22, S().font_size_body + 10)
        nb     = QLabel(f"{index+1}")
        nb.setFixedSize(nb_size, nb_size); nb.setAlignment(Qt.AlignCenter)
        nb.setStyleSheet(f"background:{pc2};color:white;border-radius:{nb_size//2}px;font-weight:bold;")
        hr.addWidget(nb)
        lbl_action = mk_lbl(rec.get("action",""), S().font_size_body+1, True, c["text"], wrap=True)
        lbl_action.setWordWrap(True)
        hr.addWidget(lbl_action, 1)
        hr.addStretch()
        impact = rec.get("gain") or rec.get("expected_impact","")
        if impact: hr.addWidget(mk_badge(f"📈 {impact}", c["success"]))
        lay.addLayout(hr)
        if rec.get("details"):
            det = mk_lbl(rec["details"], S().font_size_body-1, False, c["text2"], wrap=True)
            det.setWordWrap(True); lay.addWidget(det)
        return card

    #  Page 4 — Traitements COMPLETS
    # ══════════════════════════════════════════════════════════
    def _pg_treat(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("💊", t("page_treat_title")))

        if not self._analysis:
            lay.addWidget(mk_lbl(t("treat_no_data"), S().font_size_body, False, c["text2"]))
            lay.addStretch(); return page

        r     = self._analysis
        plant = r.get("plant_analysis", {}) or {}
        soil  = r.get("soil_analysis",  {}) or {}
        cp    = r.get("crop_params",    {}) or {}

        disease  = plant.get("primary_disease","")
        severity = plant.get("severity","medium")

        # Alerte urgence
        if severity == "high" and disease not in ("Healthy",""):
            ac = mk_card(accent=True); al = QHBoxLayout(ac)
            al.setContentsMargins(16,12,16,12)
            al.addWidget(mk_lbl("🚨", S().font_size_section+4))
            av = QVBoxLayout(); av.setSpacing(2)
            av.addWidget(mk_lbl(
                f"{t('rec_urgent')} — {disease} ({t('diag_severity_high')})",
                S().font_size_section, True, c["error"]))
            av.addWidget(mk_lbl(t("treat_urgency_banner"),
                                  S().font_size_body, False, c["warning"]))
            al.addLayout(av, 1); lay.addWidget(ac)

        # ── Traitements phyto COMPLETS ───────────────────────────────────────
        treat = plant.get("treatment", {})
        if treat:
            for cat_key, cat_name, icon in [
                ("chemical", t("treat_chem").replace("🧪 ",""),  "🧪"),
                ("organic",  t("treat_org").replace("🌿 ",""),  "🌿"),
                ("cultural", t("treat_cult").replace("🪴 ",""), "🪴"),
            ]:
                items = treat.get(cat_key, [])
                if not items: continue
                tc = mk_card(); tl = QVBoxLayout(tc)
                tl.setContentsMargins(16,12,16,12); tl.setSpacing(8)
                tl.addWidget(mk_lbl(f"{icon} {cat_name}",
                                     S().font_size_section, True, c["highlight"]))
                tl.addWidget(mk_hline(c["surface2"]))
                for item in items:  # TOUS les items, sans limite
                    row = QHBoxLayout()
                    row.addWidget(mk_lbl("  •", S().font_size_body, True, c["accent"]))
                    lbl = mk_lbl(str(item), S().font_size_body, False, c["text"], wrap=True)
                    lbl.setWordWrap(True); row.addWidget(lbl, 1)
                    tl.addLayout(row)
                lay.addWidget(tc)

        # ── Recommandations sol COMPLÈTES ────────────────────────────────────
        soil_recs = soil.get("recommendations", [])
        if soil_recs:
            sc = mk_card(); sl_lay = QVBoxLayout(sc)
            sl_lay.setContentsMargins(16,12,16,12); sl_lay.setSpacing(8)
            sl_lay.addWidget(mk_lbl(t("treat_soil_title"),
                                     S().font_size_section, True, c["highlight"]))
            sl_lay.addWidget(mk_hline(c["surface2"]))
            for sr_item in soil_recs:
                row = QHBoxLayout()
                row.addWidget(mk_lbl("  •", S().font_size_body, True, c["accent"]))
                lbl = mk_lbl(str(sr_item), S().font_size_body, False, c["text"], wrap=True)
                lbl.setWordWrap(True); row.addWidget(lbl, 1)
                sl_lay.addLayout(row)
            lay.addWidget(sc)

        # ── Plan de fertilisation (depuis LocalModelManager) ─────────────────
        try:
            from local_models import CropAdvisorModel
            ph = float(cp.get("ph", 6.5) or 6.5)
            fert_plan = CropAdvisorModel.fertilization_plan(
                cp.get("culture", I18n.crop_list()[0]),
                soil.get("soil_type", I18n.soil_list()[2]),
                ph
            )
            if fert_plan:
                fc = mk_card(); fl = QVBoxLayout(fc)
                fl.setContentsMargins(16,12,16,12); fl.setSpacing(10)
                fl.addWidget(mk_lbl((t("treat_fert_custom")),
                                     S().font_size_section, True, c["highlight"]))
                for fp in fert_plan:
                    fp_fr = QFrame()
                    prio_c = {"urgent":c["error"],"important":c["warning"],"conseillé":c["info"],"advised":c["info"]}
                    bc = prio_c.get(fp.get("priority","advised"), c["accent"])
                    fp_fr.setStyleSheet(
                        f"background:{c['surface2']};border-radius:{S().card_radius-2}px;"
                        f"border-left:3px solid {bc};"
                    )
                    fpl = QHBoxLayout(fp_fr); fpl.setContentsMargins(10,8,10,8); fpl.setSpacing(10)
                    fpv = QVBoxLayout(); fpv.setSpacing(2)
                    fpv.addWidget(mk_lbl(fp.get("timing",""), S().font_size_body-1, True, c["highlight"]))
                    fpv.addWidget(mk_lbl(f"{fp.get('product','')} — {fp.get('dose','')}",
                                          S().font_size_body, False, c["text"]))
                    fpv.addWidget(mk_lbl(fp.get("purpose",""), S().font_size_body-2, False, c["text2"]))
                    fpl.addLayout(fpv, 1)
                    fl.addWidget(fp_fr)
                lay.addWidget(fc)
        except Exception:
            pass
        calendar = self._build_calendar(plant, soil)
        # ── Calendrier d'intervention (basé sur analyse réelle) ──────────────
        lay.addWidget(mk_lbl((t("treat_calendar_intvn")),
                              S().font_size_section+1, True, c["highlight"]))
        for week_data in calendar:
            lay.addWidget(self._mk_week_card(week_data))

        nav = QHBoxLayout()
        b1 = mk_nav_btn(t("btn_prev_diag"), is_next=False)
        b1.clicked.connect(lambda: self._navigate(self.PAGE_DIAG)); nav.addWidget(b1)
        nav.addStretch()
        b2 = mk_nav_btn(t("btn_next_pred"), is_next=True)
        b2.clicked.connect(lambda: self._navigate(self.PAGE_PRED)); nav.addWidget(b2)
        lay.addLayout(nav); lay.addStretch()
        return page

    def _build_calendar(self, plant: dict, soil: dict) -> list:
        cal     = []
        disease = plant.get("primary_disease","")
        severity= plant.get("severity","medium")
        soil_type= soil.get("soil_type","")
        now     = datetime.now()

        # IMMÉDIAT
        urgent = []
        if severity == "high":
            urgent.append({"icon":"🚨","action":f'{t("rec_urgent")} — {t("cal_treatment_lbl")} {disease}',
                           "details":(t("cal_imm_treat")),
                           "priority":"critique"})
        # Matière organique faible — comparer dans les deux langues
        org_matter = soil.get("organic_matter","")
        if org_matter in ("FAIBLE", "LOW", t("organic_matter_low")):
            urgent.append({"icon":"","action":(t("cal_organic_urgent")),
                           "details":(t("cal_compost")),
                           "priority":"high"})
        if urgent:
            cal.append({"label":(t("cal_today")),
                        "date":now.strftime("%d/%m/%Y"),
                        "actions":urgent})

        # SEMAINES 1-2
        s1 = []
        if disease and disease not in ("Healthy","Unknown",""):
            treat_data = plant.get("treatment",{})
            _consult = t("cal_imm_treat")  # fallback localisé
            chem = (treat_data.get("chemical",[]) or [_consult])[0]
            s1.append({"icon":"🧪","action":f'{t("cal_treatment_lbl")} — {disease}',
                       "details":chem,"priority":"high"})
            bio = treat_data.get("organic",[])
            if bio:
                s1.append({"icon":"🌿","action":t("treat_org").replace("🌿 ",""),
                           "details":bio[0],"priority":"normale"})
        # pH acide — comparer en FR et EN
        ph_est = soil.get("ph_estimate","").upper()
        if "ACIDE" in ph_est or "ACID" in ph_est:
            s1.append({"icon":"⚗️","action":(t("cal_ph_correct")),
                       "details":(t("cal_lime")),"priority":"high"})
        if soil_type:
            s1.append({"icon":"💊","action":f'{t("cal_init_fert")} ({soil_type})',
                       "details":t("wk_npk"),"priority":"normale"})
        if s1:
            cal.append({"label":(t("cal_wk12")),
                        "date":(now + timedelta(weeks=1)).strftime("%d/%m"),
                        "actions":s1})

        # SEMAINES 3-4
        s3 = []
        if disease and disease not in ("Healthy","Unknown",""):
            s3.append({"icon":"🔁","action":(t("cal_2nd_treat")),
                       "details":f'{t("cal_repeat")} — {disease}',
                       "priority":"high"})
        s3.append({"icon":"🔍","action":(t("cal_followup")),
                   "details":(t("cal_followup_det")),"priority":"normale"})
        s3.append({"icon":"💧","action":(t("cal_irr_adj")),
                   "details":(t("cal_irr_det")),"priority":"normale"})
        cal.append({"label":(t("cal_wk34")),
                    "date":(now + timedelta(weeks=3)).strftime("%d/%m"),
                    "actions":s3})

        # SEMAINES 5-7
        s5 = [
            {"icon":"🔍","action":(t("cal_monitoring")),
             "details":(t("cal_monitoring_det")),"priority":"normale"},
            {"icon":"🌱","action":(t("cal_nitrogen")),
             "details":(t("cal_nitrogen_det")),"priority":"normale"},
        ]
        if severity in ("medium","high"):
            s5.append({"icon":"📸","action":(t("cal_photodoc")),
                       "details":(t("cal_photo_det")),"priority":"faible"})
        cal.append({"label":(t("cal_wk57")),
                    "date":(now + timedelta(weeks=5)).strftime("%d/%m"),
                    "actions":s5})

        # SEMAINES 8-12
        s8 = [
            {"icon":"📊","action":(t("cal_midseason")),
             "details":(t("cal_midseason_det")),"priority":"normale"},
            {"icon":"🌾","action":(t("cal_harvest_prep")),
             "details":(t("cal_harvest_det")),"priority":"normale"},
        ]
        if soil_type in ("Sableux","Latérite","Sandy","Laterite"):
            s8.append({"icon":"🪴","action":(t("cal_organic2")),
                       "details":(t("cal_mulch")),"priority":"faible"})
        cal.append({"label":(t("cal_wk812")),
                    "date":(now + timedelta(weeks=8)).strftime("%d/%m"),
                    "actions":s8})
        return cal

    def _mk_week_card(self, week_data: dict) -> QFrame:
        c = C(); card = mk_card(); lay = QVBoxLayout(card)
        lay.setContentsMargins(16,12,16,12); lay.setSpacing(8)
        hr = QHBoxLayout()
        hr.addWidget(mk_lbl(week_data.get("label",""), S().font_size_section, True, c["highlight"]))
        if week_data.get("date"):
            hr.addStretch()
            hr.addWidget(mk_lbl(week_data["date"], S().font_size_body-2, False, c["text2"]))
        lay.addLayout(hr)
        lay.addWidget(mk_hline(c["surface2"]))
        for action in week_data.get("actions", []):
            ac = QFrame()
            prio_c = {"critique":c["error"],"high":c["warning"],"élevée":c["warning"],"normale":c["info"],"faible":c["text2"]}
            border_c = prio_c.get(action.get("priority","normale"), c["accent"])
            ac.setStyleSheet(
                f"background:{c['surface2']};border-radius:{S().card_radius-2}px;"
                f"border-left:3px solid {border_c};"
            )
            al = QHBoxLayout(ac); al.setContentsMargins(10,8,10,8); al.setSpacing(10)
            al.addWidget(mk_lbl(action.get("icon","•"), S().font_size_body+3))
            dv = QVBoxLayout(); dv.setSpacing(2)
            dv.addWidget(mk_lbl(action["action"], S().font_size_body, True, c["text"]))
            det = mk_lbl(action.get("details",""), S().font_size_body-1, False, c["text2"])
            det.setWordWrap(True); dv.addWidget(det)
            al.addLayout(dv, 1)
            lay.addWidget(ac)
        return card

    #  Page 5 — Prédiction COMPLÈTE
    # ══════════════════════════════════════════════════════════
    def _pg_pred(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("📊", t("page_pred_title")))

        if not self._analysis:
            lay.addWidget(mk_lbl(t("pred_no_data"), S().font_size_body, False, c["text2"]))
            lay.addStretch(); return page

        r   = self._analysis
        yp  = r.get("yield_prediction", {}) or {}
        cp  = r.get("crop_params", {}) or {}
        plant_r = r.get("plant_analysis", {}) or {}
        soil_r  = r.get("soil_analysis",  {}) or {}

        # Si aucune prédiction de rendement n'a pu être calculée
        if not yp or not yp.get("base_yield"):
            info = mk_card()
            il = QVBoxLayout(info); il.setContentsMargins(24, 20, 24, 20); il.setSpacing(8)
            il.addWidget(mk_lbl(t("pred_no_data") + " ⚠️",
                                 S().font_size_body + 2, True, c["warning"]))
            il.addWidget(mk_lbl(
                t("pred_no_params_msg"),
                S().font_size_body, False, c["text2"], wrap=True
            ))
            if hasattr(self, '_btn_recalc'):
                b = QPushButton(t("btn_recalc"))
                b.clicked.connect(self._recalculate_prediction)
                il.addWidget(b)
            lay.addWidget(info)
            lay.addStretch()
            return page

        # ── Avertissement inversion si présent ───────────────────────────
        inv_warn = r.get("image_inversion_warning", "")
        if inv_warn:
            iw = mk_card()
            iw.setStyleSheet(
                f"QFrame#card{{background:{c['warning']}22;"
                f"border:1px solid {c['warning']};border-radius:{S().card_radius}px;}}"
            )
            iwl = QVBoxLayout(iw); iwl.setContentsMargins(14, 10, 14, 10)
            iwl.addWidget(mk_lbl((t("img_swapped_warn")),
                                  S().font_size_body, True, c["warning"]))
            lay.addWidget(iw)

        cult   = cp.get("culture", "?")
        try:   surf = float(cp.get("superficie", 2.0) or 2.0)
        except: surf = 2.0

        cur_y  = float(yp.get("current_yield_tons_per_ha",  0) or 0)
        opt_y  = float(yp.get("optimized_yield_tons_per_ha",0) or 0)
        base_y = float(yp.get("base_yield",                 0) or 0)
        imp    = float(yp.get("improvement_percentage",     0) or 0)

        # ── Bandeau récapitulatif des paramètres utilisés (grille 2×4, pas de débordement) ──
        ic = mk_card(); ig = QGridLayout(ic)
        ig.setContentsMargins(14, 10, 14, 10); ig.setSpacing(8)
        soil_used    = soil_r.get("soil_type") or cp.get("type_sol", "?")
        disease_used = plant_r.get("primary_disease", "?")
        sev_used     = plant_r.get("severity", "?")
        ph_used      = cp.get("ph", "?")
        irr_used     = cp.get("irrigation", "?")
        fer_used     = cp.get("fertilisation", "?")
        score_agro   = int(yp.get("score_agro", 0) or 0)
        fao_src      = yp.get("fao_source", "FAO local")
        params_grid = [
            (t("sum_crop"),           str(cult)[:20]),
            (t("sum_soil"),               str(soil_used)[:18]),
            (t("sum_disease"),        f"{str(disease_used)[:15]} ({sev_used})"),
            ("⚗️ pH",                                                                str(ph_used)),
            (t("sum_irrigation"),  str(irr_used)[:16]),
            (t("sum_fertilisation"),    str(fer_used)[:16]),
            (t("sum_score"),            f"{score_agro}/100"),
            (t("sum_fao_src"),  str(fao_src)[:22]),
        ]
        for idx, (lbl_t, val_t) in enumerate(params_grid):
            fr_p = QFrame()
            fr_p.setStyleSheet(f"background:{c['surface2']};border-radius:{S().card_radius-2}px;")
            fp_lay = QVBoxLayout(fr_p); fp_lay.setContentsMargins(8,6,8,6); fp_lay.setSpacing(1)
            lbl_key = mk_lbl(lbl_t, S().font_size_body-2, False, c["text2"])
            lbl_key.setWordWrap(False)
            lbl_val = mk_lbl(str(val_t), S().font_size_body, True, c["text"])
            lbl_val.setWordWrap(False)
            fp_lay.addWidget(lbl_key)
            fp_lay.addWidget(lbl_val)
            ig.addWidget(fr_p, idx // 4, idx % 4)
        lay.addWidget(ic)

        # ── Carte principale ──
        mc = mk_card(accent=True); ml = QVBoxLayout(mc)
        ml.setContentsMargins(20,18,20,18); ml.setSpacing(14)

        tr = QHBoxLayout()
        tr.addWidget(mk_lbl(f"📈 {t('page_pred_title').upper()} — {cult}", S().font_size_section+2, True, c["highlight"]))
        tr.addStretch()
        # improvement_percentage v4 = (optimized - current) / potential × 100
        # Toujours dans [0, 100%] — représente la fraction du potentiel FAO récupérable
        if imp > 0:
            badge_lbl = (f"+{imp:.0f}% {t('pred_gap_fao')}")
            badge_col = (c["error"]   if imp >= 70 else
                         c["warning"] if imp >= 35 else
                         c["success"])
            tr.addWidget(mk_badge(badge_lbl, badge_col))
        ml.addLayout(tr)

        mg = QHBoxLayout(); mg.setSpacing(12)
        for title, val, col, sub in [
            (t("pred_current"),  f"{cur_y:.2f} T/ha",  c["warning"], f'{t("total_label")} : {cur_y*surf:.1f} T'),
            (t("pred_optimized"),f"{opt_y:.2f} T/ha",  c["success"], f'{t("total_label")} : {opt_y*surf:.1f} T'),
            (t("pred_base_fao"),          f"{base_y:.2f} T/ha", c["info"],    t("pred_regional_ref")),
        ]:
            fc = QFrame()
            fc.setStyleSheet(
                f"background:{c['surface2']};border-radius:{S().card_radius}px;"
                f"border:1px solid {col};"
            )
            fl = QVBoxLayout(fc); fl.setContentsMargins(10,10,10,10); fl.setAlignment(Qt.AlignCenter)
            fl.addWidget(mk_lbl(title, S().font_size_body-2, False, c["text2"]))
            v = mk_lbl(val, S().font_size_section+2, True, col); v.setAlignment(Qt.AlignCenter)
            fl.addWidget(v)
            fl.addWidget(mk_lbl(sub, S().font_size_body-3, False, c["text2"]))
            mg.addWidget(fc, 1)
        ml.addLayout(mg)

        if opt_y > 0:
            pct = min(int(cur_y / opt_y * 100), 100)
            ml.addWidget(mk_lbl((t("pred_progress")), S().font_size_body-1, True, c["text2"]))
            pb = QProgressBar(); pb.setRange(0,100); pb.setValue(pct)
            pb.setFixedHeight(22); pb.setFormat(f"{pct}%  — {cur_y:.1f}/{opt_y:.1f} T/ha")
            _pb_bg = "#C8D8C8" if S().is_light else c['surface2']
            pb.setStyleSheet(f"""
                QProgressBar{{background:{_pb_bg};border-radius:11px;
                text-align:center;color:{c['text']};font-weight:bold;
                border:{'1.5px solid ' + c['border'] if S().is_light else 'none'};}}
                QProgressBar::chunk{{
                    background:qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {c['accent']},stop:1 {c['success']});border-radius:11px;}}
            """)
            ml.addWidget(pb)

        lay.addWidget(mc)

        # ── Analyse des pertes ──
        lc = mk_card(); ll = QVBoxLayout(lc)
        ll.setContentsMargins(18,14,18,14); ll.setSpacing(10)
        ll.addWidget(mk_lbl((t("pred_losses_detail")),
                             S().font_size_section+1, True, c["highlight"]))
        ll.addWidget(mk_hline(c["surface2"]))

        losses = [
            (f"🦠 {t('pred_loss_disease')}",    float(yp.get("loss_due_to_disease",      0) or 0), c["error"]),
            (f"🪨 {t('pred_loss_soil')}",         float(yp.get("loss_due_to_soil",         0) or 0), c["warning"]),
            (f"🌦️ {t('pred_loss_weather')}",     float(yp.get("loss_due_to_weather",      0) or 0), c["info"]),
            (f"⚗️ {t('pred_loss_ph')}",          float(yp.get("loss_due_to_ph",           0) or 0), c["gold"]),
            (f"💧 {t('pred_loss_irr')}",         float(yp.get("loss_due_to_irrigation",   0) or 0), c["text2"]),
            (f"🌿 {t('pred_loss_fer')}",         float(yp.get("loss_due_to_fertilisation",0) or 0), c["text2"]),
        ]
        lg = QGridLayout(); lg.setSpacing(8)
        for i, (lbl, val, col) in enumerate(losses):
            pct = (val / base_y * 100) if base_y > 0 else 0
            fr = QFrame()
            fr.setStyleSheet(f"background:{c['surface2']};border-radius:{S().card_radius-2}px;")
            fl = QVBoxLayout(fr); fl.setContentsMargins(10,8,10,8)
            fl.addWidget(mk_lbl(lbl, S().font_size_body-1, True, c["text2"]))
            fl.addWidget(mk_lbl(f"{val:.2f} T/ha", S().font_size_body+1, True, col))
            fl.addWidget(mk_lbl(f"-{pct:.0f}%", S().font_size_body-2, True, col))
            lg.addWidget(fr, i//3, i%3)
        ll.addLayout(lg)

        ci = yp.get("confidence_interval", [cur_y, cur_y])
        unc_pct = int(yp.get("uncertainty_pct", 18) or 18)
        ci_txt = f"±{unc_pct}% : [{float(ci[0] or 0):.2f} — {float(ci[1] or 0):.2f}] T/ha"
        ll.addWidget(mk_lbl(
            f"📏 {t('ci_label')} {ci_txt}",
            S().font_size_body-1, False, c["text2"], wrap=True
        ))
        # Indicateur source FAO (online vs local)
        fao_src = yp.get("fao_source", "")
        if fao_src:
            src_col = c["success"] if "FAOSTAT" in fao_src else c["info"]
            ll.addWidget(mk_lbl(
                f"📡 {t('source_label')} : {fao_src}",
                S().font_size_body-2, False, src_col, wrap=True
            ))
        lay.addWidget(lc)

        # ── Graphique matplotlib ──
        if MATPLOTLIB_OK and base_y > 0:
            gc = mk_card(); gl = QVBoxLayout(gc)
            gl.setContentsMargins(16,14,16,14)
            gl.addWidget(mk_lbl((t("pred_scenarios")),
                                 S().font_size_section+1, True, c["highlight"]))
            fig = Figure(figsize=(7, 3.5), dpi=96, facecolor=c['card_bg'])
            ax  = fig.add_subplot(111)

            # Supprimer les emoji des labels — DejaVu Sans ne les supporte pas
            # et produit "Glyph NNNNN missing from font" pour chaque caractère
            import re as _re
            def _strip_emoji(text: str) -> str:
                # Supprimer tous les caractères hors BMP (emoji, symboles spéciaux)
                return _re.sub(
                    r'[\U00010000-\U0010FFFF'       # emoji hors BMP
                    r'\U0001F300-\U0001FFFF'         # symboles Misc + Transport + Medical
                    r'\U00002600-\U000027BF'         # Misc symbols (☀️ ⚠️ etc.)
                    r'\U0001F000-\U0001F9FF'         # plus d'emoji
                    r']', '', text
                ).strip()

            # Réduire les labels en supprimant emoji et en raccourcissant si besoin
            _base_lbl  = _strip_emoji(t("pred_base_fao"))  or "FAO Base"
            _cur_lbl   = _strip_emoji(t("pred_current"))   or "Current"
            _opt_lbl   = _strip_emoji(t("pred_optimized")) or "Optimized"
            _loss_word = _strip_emoji(
                t("pred_losses_detail").split()[0]
                if " " in t("pred_losses_detail")
                else t("pred_current")
            )
            _lever_word = _strip_emoji(
                t("pred_levers").split()[0]
                if " " in t("pred_levers")
                else t("pred_optimized")
            )

            cats = [
                f'{_base_lbl}\nFAO',
                f'{_cur_lbl}\n({_loss_word})',
                f'{_opt_lbl}\n({_lever_word})',
            ]
            vals = [base_y, cur_y, opt_y]
            cols_bar = [c['surface2'], c['warning'], c['success']]

            # Supprimer les warnings matplotlib de glyphe manquant
            import warnings as _warnings
            with _warnings.catch_warnings():
                _warnings.filterwarnings(
                    "ignore",
                    message=".*Glyph.*missing from font.*",
                    category=UserWarning
                )
                bars = ax.bar(cats, vals, color=cols_bar,
                              edgecolor=c['accent'], linewidth=1.5, width=0.5)
                ax.set_ylabel(t("unit_tons_per_ha"), color=c['text'], fontsize=9)
                ax.set_ylim(0, max(vals) * 1.25 if vals else 5)
                ax.set_facecolor(c['surface'])
                ax.tick_params(colors=c['text'], labelsize=8)
                ax.grid(True, alpha=0.2, color=c['text2'], axis='y')
                for sp in ['top','right']: ax.spines[sp].set_visible(False)
                for sp in ['bottom','left']: ax.spines[sp].set_color(c['surface2'])
                for bar, val in zip(bars, vals):
                    ax.text(bar.get_x() + bar.get_width()/2,
                            bar.get_height() + max(vals)*0.02,
                            f'{val:.1f}', ha='center', va='bottom',
                            color=c['text'], fontsize=9, fontweight='bold')

            canvas = FigureCanvas(fig)
            canvas.setMinimumHeight(220); canvas.setMaximumHeight(300)
            gl.addWidget(canvas)
            lay.addWidget(gc)

        # ── Facteurs clés (TOUS) ──
        kf = yp.get("key_factors",[])
        if kf:
            kc = mk_card(); kl = QVBoxLayout(kc)
            kl.setContentsMargins(16,12,16,12); kl.setSpacing(6)
            kl.addWidget(mk_lbl((t("pred_levers")), S().font_size_section, True, c["highlight"]))
            for f2 in kf:
                row = QHBoxLayout()
                row.addWidget(mk_lbl("  →", S().font_size_body, True, c["success"]))
                row.addWidget(mk_lbl(f2, S().font_size_body, False, c["text"]))
                row.addStretch()
                kl.addLayout(row)
            lay.addWidget(kc)

        # ── Recommandations rendement (TOUTES) ──
        recs = yp.get("recommendations", [])
        if not isinstance(recs, list): recs = []
        recs = [rec for rec in recs if isinstance(rec, dict)]
        if recs:
            lay.addWidget(mk_lbl((t("pred_recs_section")),
                                  S().font_size_section, True, c["highlight"]))
            for i, rec in enumerate(recs):
                lay.addWidget(self._mk_rec_card(rec, i))

        # ── Exports ──
        lay.addSpacing(10)
        ex = QHBoxLayout()
        b_pdf = QPushButton(t("suivi_export_pdf")); b_pdf.setObjectName("btn_secondary")
        b_pdf.clicked.connect(self._export_pdf); ex.addWidget(b_pdf)
        b_csv = QPushButton(t("suivi_export_csv")); b_csv.setObjectName("btn_secondary")
        b_csv.clicked.connect(self._export_csv); ex.addWidget(b_csv)
        ex.addStretch()
        b_new = QPushButton(t("btn_reset")); b_new.clicked.connect(self._reset_all)
        ex.addWidget(b_new)
        lay.addLayout(ex)
        lay.addStretch()
        return page

    #  Page 6 — Plan de suivi hebdomadaire RÉEL
    # ══════════════════════════════════════════════════════════
    def _pg_suivi(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("📅", t("page_suivi_title")))

        if not self._analysis:
            info = mk_card()
            il   = QVBoxLayout(info); il.setContentsMargins(24,24,24,24)
            il.addWidget(mk_lbl((t("suivi_run_first")),
                                 S().font_size_body+2, True, c["info"]))
            lay.addWidget(info); lay.addStretch(); return page

        r     = self._analysis
        plant = r.get("plant_analysis", {}) or {}
        soil  = r.get("soil_analysis",  {}) or {}
        cp    = r.get("crop_params",    {}) or {}
        yp    = r.get("yield_prediction",{}) or {}

        disease  = plant.get("primary_disease","")
        severity = plant.get("severity","medium")
        soil_type= soil.get("soil_type","")
        culture  = cp.get("culture","?")
        stade    = cp.get("stade", I18n.stage_list()[1])

        now = datetime.now()

        # ── Résumé exécutif ──────────────────────────────────────────────────
        sc = mk_card(accent=True); sl = QVBoxLayout(sc)
        sl.setContentsMargins(20,16,20,16); sl.setSpacing(8)
        sl.addWidget(mk_lbl((t("suivi_situation")), S().font_size_section+2, True, c["highlight"]))
        sl.addWidget(mk_hline(c["surface2"]))
        infos = [
            (t("suivi_lbl_culture"),      culture),
            (t("suivi_lbl_stade"),        stade),
            (t("suivi_lbl_diagnostic"),   f"{disease} ({severity})" if disease else "N/A"),
            (t("sum_soil"),          soil_type or "N/A"),
            (t("suivi_lbl_rendement"),    f"{float(yp.get('current_yield_tons_per_ha',0) or 0):.2f} T/ha"),
            (t("suivi_lbl_objectif"),     f"{float(yp.get('optimized_yield_tons_per_ha',0) or 0):.2f} T/ha"),
        ]
        sg = QGridLayout(); sg.setSpacing(8)
        for i, (label, val) in enumerate(infos):
            fr = QFrame()
            fr.setStyleSheet(f"background:{c['surface2']};border-radius:{S().card_radius-2}px;")
            frl = QVBoxLayout(fr); frl.setContentsMargins(10,6,10,6); frl.setSpacing(2)
            lk = mk_lbl(label, S().font_size_body-2, False, c["text2"])
            lv = mk_lbl(str(val)[:30], S().font_size_body, True, c["text"])
            lv.setWordWrap(True)
            frl.addWidget(lk); frl.addWidget(lv)
            sg.addWidget(fr, i//3, i%3)
        sl.addLayout(sg)
        lay.addWidget(sc)

        # ── Planning 8 semaines avec dates réelles ───────────────────────────
        lay.addWidget(mk_lbl((t("suivi_planning")),
                              S().font_size_section+2, True, c["highlight"]))

        weeks_plan = self._build_8week_plan(plant, soil, cp, yp, now)
        for wk in weeks_plan:
            lay.addWidget(self._mk_follow_week(wk, c))

        # ── Indicateurs de suivi ─────────────────────────────────────────────
        ic = mk_card(); il = QVBoxLayout(ic)
        il.setContentsMargins(18,14,18,14); il.setSpacing(10)
        il.addWidget(mk_lbl((t("suivi_indicators")),
                              S().font_size_section, True, c["highlight"]))
        il.addWidget(mk_hline(c["surface2"]))
        indicators = [
            ("🌡️", t("ind_temperature"),   (t("ind_temp_tip"))),
            ("💧", t("ind_soil_moisture"),  (t("ind_moisture_tip"))),
            ("🦠", t("ind_disease"), f'{t("ind_disease_assess")} {disease}' if disease else "N/A"),
            ("🌿", t("ind_leaf_color"), (t("ind_leaf_tip"))),
            ("📏", t("ind_growth"),    (t("ind_growth_tip"))),
            ("🐛", t("ind_pests"),     (t("ind_pests_tip"))),
        ]
        for icon, title, desc in indicators:
            row = QHBoxLayout()
            row.addWidget(mk_lbl(icon, S().font_size_body+4))
            dv = QVBoxLayout(); dv.setSpacing(1)
            dv.addWidget(mk_lbl(title, S().font_size_body, True, c["text"]))
            lbl_d = mk_lbl(desc, S().font_size_body-2, False, c["text2"]); lbl_d.setWordWrap(True)
            dv.addWidget(lbl_d)
            row.addLayout(dv, 1)
            il.addLayout(row)
        lay.addWidget(ic)

        # Exports
        lay.addSpacing(10)
        ex = QHBoxLayout()
        b_pdf = QPushButton((t("btn_export_pdf_plan"))); b_pdf.setObjectName("btn_secondary")
        b_pdf.clicked.connect(self._export_pdf); ex.addWidget(b_pdf)
        b_csv = QPushButton((t("btn_export_csv_suivi"))); b_csv.setObjectName("btn_secondary")
        b_csv.clicked.connect(self._export_csv); ex.addWidget(b_csv)
        ex.addStretch()
        lay.addLayout(ex)
        lay.addStretch()
        return page

    def _build_8week_plan(self, plant, soil, cp, yp, now) -> list:
        disease  = plant.get("primary_disease","")
        severity = plant.get("severity","medium")
        soil_type= soil.get("soil_type","")
        culture  = cp.get("culture","?")
        ph       = float(cp.get("ph", 6.5) or 6.5)
        treat    = plant.get("treatment",{}) or {}
        chem1    = (treat.get("chemical",[]) or [t("cal_imm_treat")])[0]
        bio1     = (treat.get("organic",[])  or [""])[0]
        cult1    = (treat.get("cultural",[]) or [""])[0]

        weeks = []

        # Semaine 1
        w1_tasks = []
        if severity in ("high","medium") and disease not in ("Healthy",""):
            w1_tasks.append(f"{t('wk_first_treat')} : {chem1}")
        if bio1: w1_tasks.append(f"{t('wk_bio_label')} : {bio1}")
        if ph < 5.8: w1_tasks.append(t("wk_lime"))
        if soil.get("organic_matter","") in ("FAIBLE", "LOW", t("organic_matter_low")):
            w1_tasks.append(t("wk_compost"))
        w1_tasks.append(t("suivi_photo_doc"))
        w1_tasks.append(t("suivi_growth_measure"))
        weeks.append({
            "num": 1,
            "date_start": now,
            "date_end": now + timedelta(days=6),
            "title": (t("wk1_title")),
            "priority": "urgent" if severity == "high" else "important",
            "tasks": w1_tasks
        })

        # Semaine 2
        w2_tasks = [
            f'{t("wk_treat_eval")} — {disease}' if disease not in ("Healthy","") else t("wk_health_monitor"),
            (t("wk_irr_adj")),
            t("wk_npk"),
        ]
        if cult1: w2_tasks.append(f"🪴 " + (t("wk_cultural")) + f" : {cult1}")
        weeks.append({
            "num": 2, "date_start": now + timedelta(weeks=1),
            "date_end": now + timedelta(weeks=1, days=6),
            "title": (t("wk2_title")),
            "priority": "important",
            "tasks": w2_tasks
        })

        # Semaine 3
        w3_tasks = [
            (t("wk_effectiveness")),
            (t("wk_2nd_app")),
            (t("wk_irr_weather")),
            (t("wk_pest_inspect")),
        ]
        weeks.append({
            "num": 3, "date_start": now + timedelta(weeks=2),
            "date_end": now + timedelta(weeks=2, days=6),
            "title": (t("wk3_title")),
            "priority": "important",
            "tasks": w3_tasks
        })

        # Semaine 4
        w4_tasks = [
            (t("wk_intermediate")),
            (t("wk_bio_prev")),
            (t("wk_growth_measure")),
            (t("wk_urea")),
        ]
        weeks.append({
            "num": 4, "date_start": now + timedelta(weeks=3),
            "date_end": now + timedelta(weeks=3, days=6),
            "title": (t("wk4_title")),
            "priority": "normale",
            "tasks": w4_tasks
        })

        # Semaine 5-6
        w5_tasks = [
            (t("wk_monitoring")),
            (t("wk_irr_opt")),
            (t("wk_soil_check")),
            (t("wk_doc")),
        ]
        if soil_type in ("Latérite","Sableux","Laterite","Sandy"):
            w5_tasks.append("🌿 " + (t("wk_mulch")))
        weeks.append({
            "num": "5-6", "date_start": now + timedelta(weeks=4),
            "date_end": now + timedelta(weeks=5, days=6),
            "title": (t("wk5_title")),
            "priority": "normale",
            "tasks": w5_tasks
        })

        # Semaine 7-8
        w7_tasks = [
            (t("wk_midseason")),
            (t("wk_dev_eval")),
            f"{t('wk_target')} : {float(yp.get('optimized_yield_tons_ha',0) or yp.get('optimized_yield_tons_per_ha',0) or 0):.2f} T/ha",
            (t("wk_correction")),
            (t("wk_harvest_plan")),
        ]
        weeks.append({
            "num": "7-8", "date_start": now + timedelta(weeks=6),
            "date_end": now + timedelta(weeks=7, days=6),
            "title": (t("wk6_title")),
            "priority": "normale",
            "tasks": w7_tasks
        })

        return weeks

    def _mk_follow_week(self, wk: dict, c: dict) -> QFrame:
        card = mk_card(); lay = QVBoxLayout(card)
        lay.setContentsMargins(16,12,16,12); lay.setSpacing(8)

        prio_colors = {
            "urgent":    c["error"],
            "important": c["warning"],
            "normale":   c["info"],
        }
        prio_color = prio_colors.get(wk.get("priority","normale"), c["accent"])

        hr = QHBoxLayout()
        # Préfixe "S" (fr) ou "W" (en) pour le badge de semaine
        num_lbl = QLabel(f"{t('wk_badge_prefix')}{wk['num']}")
        num_lbl.setFixedSize(36,36); num_lbl.setAlignment(Qt.AlignCenter)
        num_lbl.setFont(QFont(S().font_family, S().font_size_body, QFont.Bold))
        num_lbl.setStyleSheet(
            f"background:{prio_color};color:white;border-radius:18px;"
        )
        hr.addWidget(num_lbl)

        titv = QVBoxLayout(); titv.setSpacing(1)
        titv.addWidget(mk_lbl(wk.get("title",""), S().font_size_body+1, True, c["text"]))
        date_s = wk["date_start"].strftime("%d %b")
        date_e = wk["date_end"].strftime("%d %b %Y")
        titv.addWidget(mk_lbl(t("suivi_from") + date_s + t("suivi_to") + date_e,
                               S().font_size_body-2, False, c["text2"]))
        hr.addLayout(titv, 1)
        lay.addLayout(hr)
        lay.addWidget(mk_hline(c["surface2"]))

        for task in wk.get("tasks", []):
            t_fr = QFrame()
            t_fr.setStyleSheet(
                f"background:{c['surface2']};border-radius:{S().card_radius-3}px;margin:1px;"
            )
            tl = QHBoxLayout(t_fr); tl.setContentsMargins(10,6,10,6)
            lbl_t = mk_lbl(str(task), S().font_size_body-1, False, c["text"])
            lbl_t.setWordWrap(True)
            tl.addWidget(lbl_t)
            lay.addWidget(t_fr)
        return card

    #  Page 7 — Paramètres d'apparence
    # ══════════════════════════════════════════════════════════
    def _pg_settings(self) -> QWidget:
        c = C(); page, lay = mk_scroll_page()
        lay.addWidget(mk_section("⚙", t("settings_title")))
        lay.addWidget(mk_lbl(t("settings_realtime"),
                             S().font_size_body, False, c["text2"]))
        lay.addSpacing(10)

        # ── Langue de l'interface ─────────────────────────────────────────────
        blk_lang = self._settings_block("🌐  Langue / Language")
        bl_lang  = blk_lang.layout()

        lang_row = QHBoxLayout(); lang_row.setSpacing(12)
        for lang_code, lang_label, lang_flag in [
            ("fr", t("settings_lang_fr"), "🇫🇷"),
            ("en", "English",  "🇬🇧"),
        ]:
            lb = QPushButton(f"{lang_flag}  {lang_label}")
            lb.setMinimumHeight(44); lb.setMinimumWidth(140)
            is_active = (S().language == lang_code)
            lb.setStyleSheet(
                f"QPushButton{{background:{c['accent'] if is_active else c['surface2']};"
                f"color:{'white' if is_active else c['text']};"
                f"border-radius:{S().card_radius-2}px;border:none;"
                f"font-size:{S().font_size_body}px;font-weight:{'bold' if is_active else 'normal'};}}"
                f"QPushButton:hover{{background:{c['highlight']};color:{HT()};}}"
            )
            lb.clicked.connect(lambda _, lc=lang_code: self._set_language(lc))
            lang_row.addWidget(lb)
        lang_row.addStretch()
        bl_lang.addLayout(lang_row)
        bl_lang.addWidget(mk_lbl(
            t("settings_lang_hint"),
            S().font_size_body - 2, False, c["text2"]
        ))
        lay.addWidget(blk_lang)
        lay.addSpacing(6)
        blk1 = self._settings_block(t("settings_theme_block"))
        bl1  = blk1.layout()
        tr   = QHBoxLayout(); tr.setSpacing(10)
        for tid, tname in [("dark", "🌙 " + t("theme_dark")),
                           ("light", "☀️ " + t("theme_light"))]:
            tb = QPushButton(tname); tb.setMinimumHeight(40)
            is_act = tid == S().theme
            tb.setStyleSheet(
                f"QPushButton{{background:{''+c['accent'] if is_act else c['surface2']};"
                f"color:{'white' if is_act else c['text']};border-radius:{S().card_radius-2}px;"
                f"border:none;font-size:{S().font_size_body}px;}}"
                f"QPushButton:hover{{background:{c['highlight']};color:{HT()};}}"
            )
            tb.clicked.connect(lambda _, _tid=tid: self._set_theme(_tid)); tr.addWidget(tb)
        bl1.addLayout(tr); lay.addWidget(blk1)

        # ── Tailles de texte ──
        blk2 = self._settings_block(t("settings_text_block"))
        bl2  = blk2.layout()
        bl2.addWidget(mk_lbl("Texte de contenu", S().font_size_body-1, True, c["text2"]))
        row_b = QHBoxLayout()
        self._lbl_fs_body = mk_lbl(f"{S().font_size_body} px", S().font_size_body+2, True, c["highlight"])
        row_b.addWidget(self._lbl_fs_body); row_b.addStretch()
        for sz, lb in [(12,"A−"),(15,"A"),(18,"A+"),(22,"A++")]:
            qb = QPushButton(lb); qb.setFixedSize(44,36)
            qb.setFont(QFont(S().font_family, sz-1))
            is_a = sz == S().font_size_body
            qb.setStyleSheet(
                f"QPushButton{{background:{''+c['accent'] if is_a else c['surface2']};"
                f"color:{'white' if is_a else c['text']};border-radius:8px;border:none;}}"
                f"QPushButton:hover{{background:{c['accent']};color:{HT()};}}"
            )
            qb.clicked.connect(lambda _, s=sz: self._set_body_size(s)); row_b.addWidget(qb)
        bl2.addLayout(row_b)
        self._sl_fs_body = QSlider(Qt.Horizontal); self._sl_fs_body.setRange(11,22)
        self._sl_fs_body.setValue(S().font_size_body)
        self._sl_fs_body.valueChanged.connect(self._on_body_size); bl2.addWidget(self._sl_fs_body)
        lay.addWidget(blk2)

        # ── Largeur sidebar ──
        blk3 = self._settings_block(t("settings_sidebar_block"))
        bl3  = blk3.layout()
        wr   = QHBoxLayout()
        self._lbl_sw = mk_lbl(f"{S().sidebar_width} px", S().font_size_body+2, True, c["highlight"])
        wr.addWidget(self._lbl_sw); wr.addStretch()
        for w_val, w_lbl in [(160,"Compact"),(215,"Normal"),(260,"Large"),(300,"XLarge")]:
            wb = QPushButton(w_lbl); wb.setMinimumHeight(34)
            is_a = w_val == S().sidebar_width
            wb.setStyleSheet(
                f"QPushButton{{background:{''+c['accent'] if is_a else c['surface2']};"
                f"color:{'white' if is_a else c['text']};border-radius:8px;border:none;}}"
                f"QPushButton:hover{{background:{c['accent']};color:{HT()};}}"
            )
            wb.clicked.connect(lambda _, w=w_val: self._set_sidebar_w(w)); wr.addWidget(wb)
        bl3.addLayout(wr)
        self._sl_sw = QSlider(Qt.Horizontal); self._sl_sw.setRange(160,310)
        self._sl_sw.setValue(S().sidebar_width)
        self._sl_sw.valueChanged.connect(self._on_sw_change)
        bl3.addWidget(self._sl_sw); lay.addWidget(blk3)


        # ── Configuration IA ──
        # BUG FIX OFFLINE-DELAY : self._ai peut être None pendant _build_ui()
        # car l'initialisation se fait dans _init_ai_background() (thread daemon).
        # On crée des labels dynamiques mis à jour par _refresh_ai_settings_labels().
        blk5 = self._settings_block(t("settings_ai_block"))
        bl5  = blk5.layout()

        if self._ai is not None:
            prov         = self._ai.get_provider()
            model        = self._ai.get_model_name()
            ai_status    = t("settings_ai_available") if self._ai.is_available() else t("settings_ai_unavailable")
            cross_status = t("settings_ai_cross_active") if self._ai.is_cross_mode() else t("settings_ai_simple")
            lbl_prov_txt  = t("lbl_provider", prov=prov.upper(), model=model, status=ai_status)
            lbl_cross_col = c["success"] if self._ai.is_cross_mode() else c["info"]
        else:
            lbl_prov_txt  = t("lbl_loading")
            cross_status  = t("settings_loading")
            lbl_cross_col = c["warning"]

        self._lbl_ai_prov  = mk_lbl(lbl_prov_txt,  S().font_size_body,   False, c["text"])
        self._lbl_ai_cross = mk_lbl(cross_status,   S().font_size_body-1, True,  lbl_cross_col)
        bl5.addWidget(self._lbl_ai_prov)
        bl5.addWidget(self._lbl_ai_cross)
        bl5.addWidget(mk_lbl(
            t("settings_ai_cross_hint"),
            S().font_size_body-1, False, c["text2"]
        ))
        lay.addWidget(blk5)

        blk6 = self._settings_block(t("settings_csv_block"))
        bl6  = blk6.layout()
        bl6.addWidget(mk_lbl(
            t("settings_csv_desc"),
            S().font_size_body - 1, False, c["text2"]
        ))

        # CSV Plantes
        bl6.addWidget(mk_lbl(t("settings_csv_block").replace("💾  ", "📁 ") + " — " + t("label_crop"), S().font_size_body, True, c["text2"]))
        r_plant = QHBoxLayout()
        self._e_plant_csv = QLineEdit(getattr(self, '_plant_csv_path', '') or '')
        self._e_plant_csv.setPlaceholderText(t("btn_load_plant") + "…")
        self._e_plant_csv.setFont(QFont(S().font_family, S().font_size_body - 1))
        r_plant.addWidget(self._e_plant_csv, 1)
        btn_browse_plant = QPushButton("📂 " + t("btn_settings").replace("⚙", "").strip() if "Parc" not in t("btn_settings") else "📂 Browse")
        btn_browse_plant.setText("📂 " + t("btn_browse"))
        btn_browse_plant.setMinimumHeight(36)
        btn_browse_plant.clicked.connect(lambda: self._browse_csv('plant'))
        r_plant.addWidget(btn_browse_plant)
        bl6.addLayout(r_plant)

        # CSV Sol
        bl6.addWidget(mk_lbl(t("settings_csv_block").replace("💾  ", "📁 ") + " — " + t("img_soil_label"), S().font_size_body, True, c["text2"]))
        r_soil = QHBoxLayout()
        self._e_soil_csv = QLineEdit(getattr(self, '_soil_csv_path', '') or '')
        self._e_soil_csv.setPlaceholderText(t("btn_load_soil") + "…")
        self._e_soil_csv.setFont(QFont(S().font_family, S().font_size_body - 1))
        r_soil.addWidget(self._e_soil_csv, 1)
        btn_browse_soil = QPushButton("📂 " + t("btn_browse"))
        btn_browse_soil.setMinimumHeight(36)
        btn_browse_soil.clicked.connect(lambda: self._browse_csv('soil'))
        r_soil.addWidget(btn_browse_soil)
        bl6.addLayout(r_soil)

        # Dossier images (optionnel)
        bl6.addWidget(mk_lbl(t("csv_folder_lbl"), S().font_size_body, True, c["text2"]))
        r_imgdir = QHBoxLayout()
        self._e_img_dir = QLineEdit(getattr(self, '_img_dir_path', '') or '')
        self._e_img_dir.setPlaceholderText(t("csv_folder_lbl") + "…")
        self._e_img_dir.setFont(QFont(S().font_family, S().font_size_body - 1))
        r_imgdir.addWidget(self._e_img_dir, 1)
        btn_browse_imgdir = QPushButton("📂 " + t("btn_browse"))
        btn_browse_imgdir.setMinimumHeight(36)
        btn_browse_imgdir.clicked.connect(self._browse_img_dir)
        r_imgdir.addWidget(btn_browse_imgdir)
        bl6.addLayout(r_imgdir)

        btn_save_csv = QPushButton(t("settings_save_paths"))
        btn_save_csv.setMinimumHeight(38)
        btn_save_csv.clicked.connect(self._save_csv_paths)
        bl6.addWidget(btn_save_csv)

        # ── Bouton entraînement modèles locaux ────────────────────────────────
        self._btn_train = QPushButton(t("settings_train_offline"))
        self._btn_train.setMinimumHeight(44)
        self._btn_train.setEnabled(True)
        self._btn_train.setToolTip(
            t("settings_train_tooltip") + "\n" + t("settings_train_tooltip2")
        )
        self._btn_train.clicked.connect(self._train_local_models)
        bl6.addWidget(self._btn_train)

        # Barre de progression entraînement
        if not hasattr(self, "_progress_local"):
            self._progress_local = QProgressBar()
            self._progress_local.setVisible(False)
            self._progress_local.setRange(0, 100)
            self._progress_local.setValue(0)
            self._progress_local.setTextVisible(False)
            self._progress_local.setFixedHeight(16)
        bl6.addWidget(self._progress_local)

        if not hasattr(self, "_lbl_train_status"):
            self._lbl_train_status = QLabel("")
        self._lbl_train_status.setStyleSheet(f"color:{c['text2']};font-size:{S().font_size_body-2}px;")
        bl6.addWidget(self._lbl_train_status)

        # Statut modèles locaux
        plant_status = t("settings_model_loaded") if (self._local.plant_model and
                        (self._local.plant_model._nn or self._local.plant_model._clf)) else t("settings_model_heuristic")
        soil_status  = t("settings_model_loaded") if (self._local.soil_model and
                        self._local.soil_model._clf) else t("settings_model_heuristic")
        bl6.addWidget(mk_lbl(
            t("settings_model_status", plant=plant_status, soil=soil_status),
            S().font_size_body - 1, True,
            c["success"] if "✅" in plant_status else c["warning"]
        ))
        lay.addWidget(blk6)


        lay.addSpacing(10)
        reset_row = QHBoxLayout(); reset_row.addStretch()
        btn_r = QPushButton(t("settings_reset"))
        btn_r.setObjectName("btn_secondary"); btn_r.setMinimumHeight(42)
        btn_r.clicked.connect(self._reset_appearance); reset_row.addWidget(btn_r)
        lay.addLayout(reset_row); lay.addStretch()
        return page

    def _settings_block(self, title: str) -> QFrame:
        c = C(); frame = QFrame(); frame.setObjectName("settings_block")
        frame.setStyleSheet(
            f"QFrame#settings_block{{background:{c['surface']};border-radius:{S().card_radius}px;"
            f"border:1px solid {c['surface2']};}}"
        )
        lay = QVBoxLayout(frame); lay.setContentsMargins(20,14,20,18); lay.setSpacing(10)
        lay.addWidget(mk_lbl(title, S().font_size_body+2, True, c["highlight"]))
        lay.addWidget(mk_hline(c["surface2"]))
        return frame

    def _browse_csv(self, kind: str):
        """
        Ouvre un sélecteur de fichier puis, si le CSV a plus de 2 colonnes,
        propose un dialogue interactif pour sélectionner les colonnes label et image.
        """
        path, _ = QFileDialog.getOpenFileName(
            self, f"Choisir le dataset {kind}",
            getattr(self, f'_{kind}_csv_path', '') or '',
            t("csv_dialog_filter_all") +
            "CSV/TSV (*.csv *.tsv *.txt);;"
            "Excel (*.xlsx *.xls);;"
            "JSON / JSONL (*.json *.jsonl);;"
            "Parquet (*.parquet);;" +
            t("csv_dialog_filter_any")
        )
        if not path:
            return

        # ── Analyse du schéma CSV ─────────────────────────────────────────────
        try:
            from local_models import CSVModelTrainer
            schema = CSVModelTrainer.detect_csv_schema(path)

            if schema.get('error'):
                QMessageBox.warning(self, t("csv_error_title"),
                    f"Impossible d'analyser le fichier :\n{schema['error']}")
                return

            # Si CSV > 2 colonnes ou colonnes non standard → dialogue de sélection
            cols = schema.get('columns', [])
            n_cols = schema.get('n_cols', 0)
            label_cands = schema.get('label_candidates', [])
            img_cands   = schema.get('image_candidates', [])

            label_col = label_cands[0] if label_cands else None
            image_col = img_cands[0]   if img_cands   else None

            needs_dialog = (n_cols > 2) or (not label_col) or (not image_col and n_cols > 1)

            if needs_dialog and cols:
                dlg = self._csv_column_dialog(path, schema, kind)
                if dlg:
                    label_col = dlg.get('label_col')
                    image_col = dlg.get('image_col')
                    img_dir   = dlg.get('img_dir', '')
                    # Mémoriser les colonnes choisies
                    setattr(self, f'_{kind}_label_col', label_col)
                    setattr(self, f'_{kind}_image_col', image_col)
                    if img_dir:
                        self._img_dir_path = img_dir
                        if hasattr(self, '_e_img_dir'):
                            self._e_img_dir.setText(img_dir)
                else:
                    return  # Annulé par l'utilisateur

            # Mettre à jour les champs UI
            display_path = path
            if label_col or image_col:
                display_path = f"{path}  [label={label_col or 'auto'}, image={image_col or 'auto'}]"

            if kind == 'plant':
                self._plant_csv_path = path
                if hasattr(self, '_e_plant_csv'):
                    self._e_plant_csv.setText(display_path)
            else:
                self._soil_csv_path = path
                if hasattr(self, '_e_soil_csv'):
                    self._e_soil_csv.setText(display_path)

            # Aperçu rapide
            n_rows = schema.get('n_rows', 0)
            n_classes = 0
            try:
                from local_models import CSVModelTrainer as _C
                df, _ = _C.load_dataset(path)
                if df is not None and label_col and label_col in df.columns:
                    n_classes = df[label_col].nunique()
            except Exception:
                pass
            # Résumé traduit : "lignes" → "rows", "colonnes" → "columns", "classes" → "classes"
            _rows_lbl    = "rows"    if I18n.get_language() == "en" else "lignes"
            _cols_lbl    = "columns" if I18n.get_language() == "en" else "colonnes"
            _classes_lbl = "classes" if I18n.get_language() == "en" else "classes"
            self._status(
                f"✅ Dataset {kind} : {n_rows} {_rows_lbl}, {n_cols} {_cols_lbl}"
                + (f", {n_classes} {_classes_lbl}" if n_classes else "")
            )

        except Exception:
            # Fallback simple — stocker le chemin brut sans annotation
            if kind == 'plant':
                self._plant_csv_path = path
                if hasattr(self, '_e_plant_csv'):
                    self._e_plant_csv.setText(path)
            else:
                self._soil_csv_path = path
                if hasattr(self, '_e_soil_csv'):
                    self._e_soil_csv.setText(path)
            _loaded = "loaded" if I18n.get_language() == "en" else "chargé"
            self._status(f"✅ Dataset {kind} {_loaded} : {os.path.basename(path)}")

    def _csv_column_dialog(self, path: str, schema: dict, kind: str) -> Optional[dict]:
        """
        Dialogue interactif pour sélectionner les colonnes d'un CSV multi-colonnes.
        Retourne {'label_col': str, 'image_col': str, 'img_dir': str} ou None si annulé.
        """
        from PyQt5.QtWidgets import QDialog, QDialogButtonBox, QGroupBox, QRadioButton, QButtonGroup
        c = C()

        dlg = QDialog(self)
        dlg.setWindowTitle(f"🗂️  Configurer le dataset — {os.path.basename(path)}")
        dlg.setMinimumWidth(600)
        dlg.setStyleSheet(f"background:{c['bg']}; color:{c['text']};")
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(20, 16, 20, 16); lay.setSpacing(12)

        cols = schema.get('columns', [])
        label_cands = schema.get('label_candidates', [])
        img_cands   = schema.get('image_candidates', [])
        n_rows      = schema.get('n_rows', 0)
        n_cols      = schema.get('n_cols', 0)

        # Info
        info = mk_lbl(
            f"📊 Dataset : {os.path.basename(path)}\n"
            f"   {n_rows} lignes  •  {n_cols} colonnes : {', '.join(cols[:8])}{'...' if n_cols>8 else ''}",
            S().font_size_body-1, False, c['text2']
        )
        info.setWordWrap(True)
        lay.addWidget(info)

        # Aperçu des 3 premières lignes
        sample = schema.get('sample_rows', [])
        if sample:
            lay.addWidget(mk_lbl(t("lbl_preview"), S().font_size_body-1, True, c['highlight']))
            for row in sample[:3]:
                row_str = " | ".join(f"{k}: {str(v)[:30]}" for k,v in list(row.items())[:4])
                lay.addWidget(mk_lbl(f"  {row_str}", S().font_size_body-2, False, c['text2']))

        lay.addWidget(mk_hline(c['surface2']))

        # Sélection colonne label
        grp_lbl = QFrame(); grp_lbl.setObjectName("card")
        grp_lbl.setStyleSheet(f"QFrame#card{{background:{c['surface']};border:1px solid {c['surface2']};border-radius:8px;}}")
        grp_l = QVBoxLayout(grp_lbl); grp_l.setContentsMargins(14,10,14,14)
        grp_l.addWidget(mk_lbl("📌  Colonne LABEL (classes/maladies/types)", S().font_size_body, True, c['text']))
        label_combo = QComboBox()
        label_combo.setFont(QFont(S().font_family, S().font_size_body))
        label_combo.setStyleSheet(f"background:{c['surface2']};color:{c['text']};border-radius:6px;padding:6px;")
        label_combo.addItems(cols)
        if label_cands:
            idx = cols.index(label_cands[0]) if label_cands[0] in cols else 0
            label_combo.setCurrentIndex(idx)
        grp_l.addWidget(label_combo)
        lay.addWidget(grp_lbl)

        # Sélection colonne image
        grp_img = QFrame(); grp_img.setObjectName("card2")
        grp_img.setStyleSheet(f"QFrame#card2{{background:{c['surface']};border:1px solid {c['surface2']};border-radius:8px;}}")
        grp_i = QVBoxLayout(grp_img); grp_i.setContentsMargins(14,10,14,14)
        grp_i.addWidget(mk_lbl(t("csv_col_image_lbl"),
                               S().font_size_body, True, c['text']))
        img_combo = QComboBox()
        img_combo.setFont(QFont(S().font_family, S().font_size_body))
        img_combo.setStyleSheet(f"background:{c['surface2']};color:{c['text']};border-radius:6px;padding:6px;")
        img_combo.addItem(t("csv_col_none"))
        img_combo.addItems(cols)
        if img_cands:
            idx = cols.index(img_cands[0]) + 1 if img_cands[0] in cols else 0
            img_combo.setCurrentIndex(idx)
        grp_i.addWidget(img_combo)
        lay.addWidget(grp_img)

        # Dossier images (si chemin relatif dans CSV)
        grp_dir = QFrame(); grp_dir.setObjectName("card3")
        grp_dir.setStyleSheet(f"QFrame#card3{{background:{c['surface']};border:1px solid {c['surface2']};border-radius:8px;}}")
        grp_d = QVBoxLayout(grp_dir); grp_d.setContentsMargins(14,10,14,14)
        grp_d.addWidget(mk_lbl(t("csv_folder_lbl"),
                               S().font_size_body, True, c['text']))
        dir_row = QHBoxLayout()
        _cur_img_dir = getattr(self, '_img_dir_path', '') or ''
        dir_edit = QLineEdit(_cur_img_dir)
        dir_edit.setPlaceholderText("Ex: C:/MonProjet/images_dataset/  (optionnel)")
        dir_edit.setFont(QFont(S().font_family, S().font_size_body-1))
        dir_edit.setStyleSheet(f"background:{c['surface2']};color:{c['text']};border-radius:6px;padding:6px;")
        dir_row.addWidget(dir_edit, 1)
        btn_dir = QPushButton("📂")
        btn_dir.setFixedSize(38, 36)
        btn_dir.setStyleSheet(f"background:{c['surface2']};color:{c['text']};border-radius:6px;")
        def _pick_dir():
            d = QFileDialog.getExistingDirectory(dlg, t("csv_folder_dialog"), _cur_img_dir)
            if d: dir_edit.setText(d)
        btn_dir.clicked.connect(_pick_dir)
        dir_row.addWidget(btn_dir)
        grp_d.addLayout(dir_row)
        lay.addWidget(grp_dir)

        # Boutons OK / Annuler
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.setStyleSheet(f"QPushButton{{background:{c['accent']};color:white;border-radius:6px;padding:8px 20px;font-weight:bold;}} QPushButton:hover{{background:{c['highlight']};color:{HT()};}}")
        btn_box.accepted.connect(dlg.accept)
        btn_box.rejected.connect(dlg.reject)
        lay.addWidget(btn_box)

        if dlg.exec_() != QDialog.Accepted:
            return None

        chosen_label = label_combo.currentText() if label_combo.currentIndex() >= 0 else None
        chosen_img_idx = img_combo.currentIndex()
        chosen_img = cols[chosen_img_idx-1] if chosen_img_idx > 0 else None
        chosen_dir = dir_edit.text().strip()

        return {
            'label_col': chosen_label,
            'image_col': chosen_img,
            'img_dir':   chosen_dir,
        }

    def _browse_img_dir_or_folder_dataset(self, kind: str = None):
        """Permet de sélectionner un dossier ImageFolder ou un dossier d'images."""
        path = QFileDialog.getExistingDirectory(
            self, t("csv_folder_browse_tip"),
            getattr(self, '_img_dir_path', '') or ''
        )
        if path:
            # Si le dossier a une structure ImageFolder, on l'utilise comme dataset
            from pathlib import Path as _P
            subdirs = [d for d in _P(path).iterdir() if d.is_dir()]
            exts = {'.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp'}
            is_image_folder = subdirs and any(
                any(f.suffix.lower() in exts for f in d.iterdir() if f.is_file())
                for d in subdirs[:3]
            )
            if is_image_folder and kind:
                # Utiliser le dossier directement comme dataset ImageFolder
                if kind == 'plant':
                    self._plant_csv_path = path
                    if hasattr(self, '_e_plant_csv'):
                        self._e_plant_csv.setText(path + " [ImageFolder]")
                else:
                    self._soil_csv_path = path
                    if hasattr(self, '_e_soil_csv'):
                        self._e_soil_csv.setText(path + " [ImageFolder]")
            else:
                self._img_dir_path = path
                if hasattr(self, '_e_img_dir'):
                    self._e_img_dir.setText(path)

    def _browse_img_dir(self):
        path = QFileDialog.getExistingDirectory(
            self, t("csv_folder_dialog"),
            getattr(self, '_img_dir_path', '') or ''
        )
        if path:
            self._img_dir_path = path
            if hasattr(self, '_e_img_dir'):
                self._e_img_dir.setText(path)

    def _save_csv_paths(self):
        plant_csv = (self._e_plant_csv.text().strip()
                     if hasattr(self, '_e_plant_csv') else '')
        soil_csv  = (self._e_soil_csv.text().strip()
                     if hasattr(self, '_e_soil_csv') else '')
        img_dir   = (self._e_img_dir.text().strip()
                     if hasattr(self, '_e_img_dir') else '')

        # Nettoyer les suffixes de sélection de colonnes
        def _clean_path(p):
            if '  [' in p:
                return p.split('  [')[0].strip()
            return p

        plant_csv = _clean_path(plant_csv)
        soil_csv  = _clean_path(soil_csv)

        self._plant_csv_path = plant_csv
        self._soil_csv_path  = soil_csv
        self._img_dir_path   = img_dir

        self._local.set_csv_paths(
            plant_csv if plant_csv and os.path.exists(plant_csv) else None,
            soil_csv  if soil_csv  and os.path.exists(soil_csv)  else None,
            img_dir   if img_dir   and os.path.exists(img_dir)   else None,
        )

        # Mémoriser les colonnes sélectionnées dans le LocalModelManager
        plant_label_col = getattr(self, '_plant_label_col', None)
        plant_image_col = getattr(self, '_plant_image_col', None)
        soil_label_col  = getattr(self, '_soil_label_col', None)
        soil_image_col  = getattr(self, '_soil_image_col', None)
        if any([plant_label_col, plant_image_col, soil_label_col, soil_image_col]):
            self._local.set_column_overrides(
                plant_label_col=plant_label_col,
                plant_image_col=plant_image_col,
                soil_label_col=soil_label_col,
                soil_image_col=soil_image_col,
            )

        msg_parts = []
        _not_found = "❌ " + t("status_error").lower()
        if plant_csv:
            exists = "✅" if os.path.exists(plant_csv) else _not_found
            lbl = f" (label={plant_label_col})" if plant_label_col else ""
            msg_parts.append(f"{t('img_plant_label')} : {exists}{lbl}")
        if soil_csv:
            exists = "✅" if os.path.exists(soil_csv) else _not_found
            lbl = f" (label={soil_label_col})" if soil_label_col else ""
            msg_parts.append(f"{t('img_soil_label')} : {exists}{lbl}")
        if img_dir:
            exists = "✅" if os.path.exists(img_dir) else _not_found
            msg_parts.append(f"{t('csv_folder_lbl').split()[0]} : {exists}")

        QMessageBox.information(self, t("settings_paths_saved"),
            "\n".join(msg_parts) if msg_parts else t("training_no_data"))
        self._status(t("settings_paths_title"))

    # ── Handlers langue ─────────────────────────────────────────────────────────
    def _set_language(self, lang_code: str):
        """Change la langue (fr|en), reconstruit toutes les pages et sauvegarde le choix."""
        APP_SETTINGS.language = lang_code
        I18n.set_language(lang_code)
        # Mémoriser le choix pour le prochain démarrage
        try:
            import sys as _sys
            from pathlib import Path as _Path
            if getattr(_sys, "frozen", False):
                _lang_file = _Path(_sys.executable).parent / ".agrocam_lang"
            else:
                _lang_file = _Path(__file__).resolve().parent / ".agrocam_lang"
            _lang_file.write_text(lang_code, encoding="utf-8")
        except Exception:
            pass
        self._apply_language()

    def _apply_language(self):
        """
        Traduction complète de l'interface :
        1. Widgets persistants (sidebar, status, AI label)
        2. Reconstruction de toutes les pages
        """
        lang = I18n.get_language()

        # ── 1. Sidebar nav ─────────────────────────────────────────────────────
        nav_items_translated = [
            ("📷", t("nav_images"),      t("nav_tip_images")),
            ("🌱", t("nav_culture"),     t("nav_tip_culture")),
            ("🌦️", t("nav_meteo"),      t("nav_tip_meteo")),
            ("🔬", t("nav_diagnostic"),  t("nav_tip_diagnostic")),
            ("💊", t("nav_traitements"), t("nav_tip_traitements")),
            ("📊", t("nav_prediction"),  t("nav_tip_prediction")),
            ("📅", t("nav_suivi"),       t("nav_tip_suivi")),
            ("⚙",  t("nav_reglages"),   t("nav_tip_reglages")),
            # BUG FIX: AgroBot manquait → IndexError au 9e bouton lors du changement de langue
            ("🤖", "AgroBot",           t("chatbot_subtitle")),
        ]
        for i, btn in enumerate(self._nav_btns):
            if i < len(nav_items_translated):
                icon, name, tip = nav_items_translated[i]
                btn.setText(f"  {icon}   {name}")
                btn.setToolTip(tip)

        # ── 2. Status bar ──────────────────────────────────────────────────────
        if hasattr(self, "_lbl_status"):
            if self._lbl_status.text() in ("Prêt", "Ready"):
                self._lbl_status.setText(t("status_ready"))

        # ── 3. AI info label sidebar ───────────────────────────────────────────
        if hasattr(self, "_lbl_ai_info") and self._ai is not None:
            prov = self._ai.get_provider()
            if self._ai.is_cross_mode():
                self._lbl_ai_info.setText("🔀 Gemini × OpenAI")
            elif self._ai.is_available():
                self._lbl_ai_info.setText(
                    f"✅ {t('ai_online_label')} ({prov})"
                )
            else:
                self._lbl_ai_info.setText(
                    t("status_ai_offline")
                )
        elif hasattr(self, "_lbl_ai_info"):
            self._lbl_ai_info.setText(t("status_loading"))

        # ── 4. Reconstruction complète de toutes les pages ────────────────────
        _page_builders = [
            (self.PAGE_IMAGES,   self._pg_images),
            (self.PAGE_PARAMS,   self._pg_params),
            (self.PAGE_WEATHER,  self._pg_weather),
            (self.PAGE_DIAG,     self._pg_diag),
            (self.PAGE_TREAT,    self._pg_treat),
            (self.PAGE_PRED,     self._pg_pred),
            (self.PAGE_SUIVI,    self._pg_suivi),
            (self.PAGE_SETTINGS, self._pg_settings),
        ]
        for page_idx, builder in _page_builders:
            old_w = self._stack.widget(page_idx)
            if old_w:
                self._stack.removeWidget(old_w)
                old_w.deleteLater()
            new_page = builder()
            self._stack.insertWidget(page_idx, new_page)
            self._pages[page_idx] = new_page

        # Revenir sur la page Réglages (l'utilisateur vient d'y changer la langue)
        self._navigate(self.PAGE_SETTINGS)

    # ── Handlers apparence ────────────────────────────────────────────
    def _is_analysis_running(self) -> bool:
        """Retourne True si une analyse (rapide ou complète) est en cours."""
        for w in (self._a_worker, self._q_worker):
            if w is not None and w.isRunning():
                return True
        return False

    def _set_theme(self, tid: str):
        """
        Change le thème (dark/light) de façon ENTIÈREMENT NON-DESTRUCTIVE :

        • Les données d'analyse (_analysis, _plant_path, _soil_path,
          _weather_data) ne sont JAMAIS touchées.
        • Si une analyse ou une discussion AgroBot est en cours, le worker
          continue de tourner ; ses signaux sont reconnectés après le rebuild.
        • Le ChatbotWidget est mis à jour via refresh_style() — l'historique
          de discussion est préservé mot pour mot.
        • Le header passe en noir quand le thème clair est actif.
        """
        APP_SETTINGS.theme = tid
        c = C()

        # ── 1. Feuille de style Qt globale ───────────────────────────────────
        self._apply_style()

        # ── 2. Widgets persistants (header / sidebar / statusbar) ─────────────
        self._refresh_persistent_widgets()

        # ── 3. Page AgroBot — refresh_style() préserve tout l'historique ──────
        if (self._chatbot_widget is not None
                and hasattr(self._chatbot_widget, 'refresh_style')):
            try:
                self._chatbot_widget.refresh_style()
            except Exception:
                pass
            # Mise à jour de la référence dans le stack (widget inchangé)
            self._pages[self.PAGE_CHATBOT] = self._chatbot_widget

        # ── 4. Snapshot des workers actifs (pour reconnexion des signaux) ─────
        active_a = self._a_worker if (
            self._a_worker is not None and self._a_worker.isRunning()) else None
        active_q = self._q_worker if (
            self._q_worker is not None and self._q_worker.isRunning()) else None

        # ── 5. Reconstruire toutes les pages SAUF AgroBot ─────────────────────
        builders = [
            (self.PAGE_IMAGES,   self._pg_images),
            (self.PAGE_PARAMS,   self._pg_params),
            (self.PAGE_WEATHER,  self._pg_weather),
            (self.PAGE_DIAG,     self._pg_diag),
            (self.PAGE_TREAT,    self._pg_treat),
            (self.PAGE_PRED,     self._pg_pred),
            (self.PAGE_SUIVI,    self._pg_suivi),
            (self.PAGE_SETTINGS, self._pg_settings),
        ]
        for page_idx, builder in builders:
            old_w = self._stack.widget(page_idx)
            if old_w is not None:
                self._stack.removeWidget(old_w)
                old_w.deleteLater()
            try:
                new_page = builder()
            except Exception as e:
                new_page = QWidget()
                QVBoxLayout(new_page).addWidget(
                    QLabel(f"{t('status_error')} (page {page_idx}): {e}")
                )
            self._stack.insertWidget(page_idx, new_page)
            if page_idx < len(self._pages):
                self._pages[page_idx] = new_page
            else:
                self._pages.append(new_page)

        # ── 6. Si AgroBot n'existait pas encore, le créer maintenant ──────────
        if self._chatbot_widget is None:
            chatbot_w = self._stack.widget(self.PAGE_CHATBOT)
            if chatbot_w is None:
                try:
                    chatbot_w = self._pg_chatbot()
                    self._stack.insertWidget(self.PAGE_CHATBOT, chatbot_w)
                    if self.PAGE_CHATBOT < len(self._pages):
                        self._pages[self.PAGE_CHATBOT] = chatbot_w
                    else:
                        self._pages.append(chatbot_w)
                except Exception:
                    pass

        # ── 7. Reconnecter les signaux des workers encore actifs ──────────────
        if active_a is not None:
            try:
                active_a.done.disconnect()
                active_a.error.disconnect()
            except Exception:
                pass
            active_a.done.connect(self._on_done)
            active_a.error.connect(self._on_err)
            self._a_worker = active_a

        if active_q is not None:
            try:
                active_q.done.disconnect()
                active_q.error.disconnect()
            except Exception:
                pass
            active_q.done.connect(self._on_quick_done)
            active_q.error.connect(self._on_quick_err)
            self._q_worker = active_q

        # ── 8. Rester sur la page Réglages ────────────────────────────────────
        self._navigate(self.PAGE_SETTINGS)

    def _refresh_persistent_widgets(self):
        """
        Met à jour les couleurs de TOUS les widgets persistants
        (header, sidebar, statusbar) après un changement de thème.
        - En thème CLAIR  : texte de l'en-tête en noir (#1A2E1A).
        - En thème SOMBRE : texte de l'en-tête en blanc crème (#E8F5E9).
        Aucune donnée n'est effacée — uniquement les styles visuels.
        """
        c = C()

        # ── Fond racine ──────────────────────────────────────────────────────
        root = self.centralWidget()
        if root:
            root.setStyleSheet(f"background:{c['bg']};")

        # ── Stack principal ──────────────────────────────────────────────────
        if hasattr(self, '_stack'):
            self._stack.setStyleSheet(f"background:{c['bg']};")

        # ── Header — fond + règle descendante pour TOUS les labels ───────────
        # En thème clair, c['text'] = "#1A2E1A" (quasi-noir lisible sur blanc).
        # En thème sombre, c['text'] = "#E8F5E9" (clair sur fond sombre).
        # La règle QFrame#header QLabel force la couleur sur TOUS les enfants,
        # y compris ceux créés avec mk_lbl() sans couleur explicite.
        if root:
            for child in root.findChildren(QFrame):
                if child.objectName() == "header":
                    child.setStyleSheet(
                        f"QFrame#header{{"
                        f"  background:{c['surface']};"
                        f"  border-bottom:1px solid {c['border']};"
                        f"}}"
                        f"QFrame#header QLabel{{"
                        f"  background:transparent;"
                        f"  color:{c['text']};"
                        f"  border:none;"
                        f"}}"
                    )
                    break

        # Labels individuels du header (références directes stockées sur self)
        # Mettre à jour titre, sous-titre et version
        if hasattr(self, '_hdr_app_name'):
            self._hdr_app_name.setStyleSheet(
                f"background:transparent;border:none;color:{c['text']};"
            )
        if hasattr(self, '_hdr_subtitle'):
            self._hdr_subtitle.setStyleSheet(
                f"background:transparent;border:none;color:{c['text2']};"
            )
        if hasattr(self, '_hdr_version'):
            self._hdr_version.setStyleSheet(
                f"background:transparent;border:none;color:{c['accent']};"
            )

        if hasattr(self, '_lbl_back'):
            # Conserver la couleur fonctionnelle (success/warning/info selon état IA)
            # — seul le fond est réinitialisé pour éviter un fond sombre sur blanc
            st = self._lbl_back.styleSheet()
            # Retirer les anciens background: puis ré-ajouter transparent
            import re as _re
            st = _re.sub(r'background:[^;]+;', '', st)
            self._lbl_back.setStyleSheet(st + "background:transparent;")

        if hasattr(self, '_lbl_cross'):
            self._lbl_cross.setStyleSheet(
                f"color:{c['success']};background:transparent;border:none;"
            )

        if hasattr(self, '_lbl_gpu'):
            self._lbl_gpu.setStyleSheet(
                f"color:{c['text2']};background:transparent;border:none;"
            )

        if hasattr(self, '_lbl_conn'):
            # Préserver la couleur vert (online) / rouge (offline) / gris (check)
            # Seul le fond est forcé à transparent
            st = self._lbl_conn.styleSheet()
            import re as _re2
            st = _re2.sub(r'background:[^;]+;', '', st)
            self._lbl_conn.setStyleSheet(st + "background:transparent;")

        # ── Sidebar ──────────────────────────────────────────────────────────
        if hasattr(self, '_sidebar'):
            self._sidebar.setStyleSheet(
                f"QFrame#sidebar{{"
                f"  background:{c['surface']};"
                f"  border-right:1px solid {c['border']};"
                f"}}"
            )
            for btn in getattr(self, '_nav_btns', []):
                _active_fg = "#FFFFFF" if S().is_light else "#CCFF90"
                _hover_txt = c['accent'] if S().is_light else c['text']
                if btn.objectName() == "btn_nav_active":
                    btn.setStyleSheet(
                        f"QPushButton{{"
                        f"  background:{c['accent']};color:{_active_fg};"
                        f"  border:none;border-left:4px solid {c['highlight']};"
                        f"  border-radius:0px;text-align:left;padding:10px 12px;"
                        f"  font-size:{S().font_size_sidebar}px;font-weight:bold;"
                        f"}}"
                        f"QPushButton:hover{{"
                        f"  background:{c['highlight']};color:{_active_fg};"
                        f"  border-left:4px solid {c['btn_hover']};"
                        f"}}"
                    )
                else:
                    btn.setStyleSheet(
                        f"QPushButton{{"
                        f"  background:transparent;"
                        f"  color:{c['text2']};"
                        f"  border:none;border-radius:8px;"
                        f"  text-align:left;padding:10px 16px;"
                        f"  font-size:{S().font_size_sidebar}px;"
                        f"}}"
                        f"QPushButton:hover{{"
                        f"  background:transparent;"
                        f"  color:{_hover_txt};"
                        f"  font-weight:bold;"
                        f"}}"
                    )

        # ── Bouton ⚙ header ──────────────────────────────────────────────────
        if hasattr(self, '_hdr_btn_set'):
            _ht = "#FFFFFF" if S().is_light else "#CCFF90"
            self._hdr_btn_set.setStyleSheet(f"""
                QPushButton {{
                    background: {c['surface2']};
                    color: {c['text']};
                    border: 1.5px solid {c['border']};
                    border-radius: 8px;
                    font-size: 18px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    background: {c['accent']};
                    color: {_ht};
                    border: 2px solid {c['highlight']};
                }}
                QPushButton:pressed {{
                    background: {c['btn_hover']};
                    color: {_ht};
                }}
            """)

            if hasattr(self, '_lbl_ai_info'):
                self._lbl_ai_info.setStyleSheet(
                    f"color:{c['text2']};background:transparent;"
                    f"border:none;padding:4px 8px;"
                )

        # ── Statusbar ────────────────────────────────────────────────────────
        if hasattr(self, '_lbl_status'):
            self._lbl_status.setStyleSheet(
                f"color:{c['text2']};background:transparent;border:none;"
            )
        if hasattr(self, '_lbl_progress'):
            self._lbl_progress.setStyleSheet(
                f"color:{c['info']};background:transparent;border:none;"
            )

    def _on_body_size(self, v):
        APP_SETTINGS.font_size_body = v
        self._lbl_fs_body.setText(f"{v} px"); self._apply_style()

    def _set_body_size(self, v):
        APP_SETTINGS.font_size_body = v; self._sl_fs_body.setValue(v)
        self._lbl_fs_body.setText(f"{v} px"); self._apply_style()

    def _on_sw_change(self, v):
        APP_SETTINGS.sidebar_width = v
        self._lbl_sw.setText(f"{v} px"); self._sidebar.setFixedWidth(v)

    def _set_sidebar_w(self, v):
        APP_SETTINGS.sidebar_width = v; self._sl_sw.setValue(v)
        self._lbl_sw.setText(f"{v} px"); self._sidebar.setFixedWidth(v)

    def _set_accent(self, col):
        APP_SETTINGS.accent_override = col
        for ac, sw in self._swatches.items(): sw.set_selected(ac == col)
        self._apply_style()

    def _reset_accent(self):
        APP_SETTINGS.accent_override = ""
        for sw in self._swatches.values(): sw.set_selected(False)
        self._apply_style()

    def _reset_appearance(self):
        APP_SETTINGS.theme           = "dark"
        APP_SETTINGS.font_family     = "Segoe UI"
        APP_SETTINGS.font_size_body  = 16
        APP_SETTINGS.font_size_sidebar = 25
        APP_SETTINGS.sidebar_width   = 240
        APP_SETTINGS.card_radius     = 10
        APP_SETTINGS.accent_override = ""
        # _set_theme reconstruit toutes les pages sans effacer les données
        self._set_theme("dark")

    #  Export PDF
    # ══════════════════════════════════════════════════════════
    def _export_pdf(self):
        if not self._analysis:
            QMessageBox.warning(self, t("export_no_analysis_title"), t("export_no_analysis")); return
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
        except ImportError:
            QMessageBox.warning(self, "Module manquant", t("export_missing_lib")); return

        fname, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer PDF",
            f"agrocam_ia_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            "PDF (*.pdf)"
        )
        if not fname: return
        try:
            r  = self._analysis
            pl = r.get("plant_analysis", {}) or {}
            sl = r.get("soil_analysis",  {}) or {}
            yp = r.get("yield_prediction",{}) or {}
            cp = r.get("crop_params",    {}) or {}
            cross = r.get("cross_validated", False)

            doc    = SimpleDocTemplate(fname, pagesize=A4)
            styles = getSampleStyleSheet()
            story  = []

            def add(text, style="Normal", space_after=6):
                story.append(Paragraph(text, styles[style]))
                story.append(Spacer(1, space_after))

            def hline():
                story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
                story.append(Spacer(1, 6))

            add("🌿 " + t("app_title") + " — " + t("app_subtitle"), "Title", 12)
            add(t("report_ref", ref=r.get("report_id","N/A")))
            add(f"Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}")
            add(t("report_culture_area", crop=cp.get("culture","?"), area=cp.get("superficie","?")))
            add(f"Localisation : {cp.get('localisation','?')}")
            if cross:
                coh = r.get("cross_coherence", 0)
                add(t("report_cross_coherence", pct=f"{coh*100:.0f}"))
            hline()

            add(t("nav_diagnostic").upper(), "Heading2", 10)
            add(t("report_disease", d=pl.get("primary_disease","N/A")))
            add(t("report_severity", s=pl.get("severity","N/A")))
            add(t("report_confidence", c=f"{float(pl.get("confidence",0) or 0)*100:.0f}%"))
            add(t("report_crop_detected", c=pl.get("crop_type","N/A")))
            add(t("report_growth_stage", s=pl.get("growth_stage","N/A")))
            add(f'{t("diag_yield_impact")} {pl.get("estimated_yield_impact","N/A")}')

            symptoms = pl.get("symptoms", [])
            if symptoms:
                add(t("report_symptoms"), "Heading3")
                for s in symptoms:
                    add(f"• {s}")
            hline()

            add(t("diag_soil_section").replace("🪨 ","").upper(), "Heading2", 10)
            add(f"Type : {sl.get('soil_type','N/A')}")
            add(f"Texture : {sl.get('texture','N/A')}")
            add(f"pH : {sl.get('ph_estimate','N/A')} (valeur : {sl.get('ph_value','N/A')})")
            add(t("report_organic_matter", v=sl.get("organic_matter","N/A")))
            add(f"Drainage : {sl.get('drainage','N/A')}")
            hline()

            add(t("page_treat_title").upper(), "Heading2", 10)
            treat = pl.get("treatment",{}) or {}
            for cat_key, cat_name in [("chemical",t("pest_treatment_chem").replace("🧪 ","")+":"),("organic",t("pest_treatment_org").replace("🌿 ","")+":"),("cultural",t("pest_treatment_cult").replace("🪴 ","")+":")]:
                items = treat.get(cat_key, [])
                if items:
                    add(f"{cat_name} :", "Heading3")
                    for item in items: add(f"• {item}")
            hline()

            add(t("page_pred_title").upper(), "Heading2", 10)
            add(t("report_yield_current",  v=f"{float(yp.get('current_yield_tons_per_ha',0) or 0):.2f}"))
            add(t("report_yield_opt",      v=f"{float(yp.get('optimized_yield_tons_per_ha',0) or 0):.2f}"))
            add(f"Base FAO : {float(yp.get('base_yield',0) or 0):.2f} T/ha")
            gain_pct = float(yp.get('improvement_percentage', 0) or 0)
            gap_pct  = float(yp.get('gap_to_fao_pct', 0) or 0)
            # improvement_percentage v4 = (optimized-current)/potential ∈ [0,100%]
            lbl_gain = t("pred_gain_label")
            add(f"{lbl_gain} : {gain_pct:.1f}%")
            add(t("report_yield_potential", v=f"{gap_pct:.0f}"))
            add(f'{t("pred_score_label")}: {yp.get("score_agro",0)}/100')
            ci = yp.get("confidence_interval",[0,0])
            add(f"Intervalle de confiance : [{float(ci[0] or 0):.2f} — {float(ci[1] or 0):.2f}] T/ha")
            hline()

            add(t("page_suivi_title").upper(), "Heading2", 10)
            now = datetime.now()
            weeks = self._build_8week_plan(pl, sl, cp, yp, now)
            for wk in weeks:
                ds = wk["date_start"].strftime("%d/%m")
                de = wk["date_end"].strftime("%d/%m/%Y")
                add(t("suivi_week_range", n=wk["num"], start=ds, end=de, title=wk["title"]), "Heading3")
                for task in wk.get("tasks", []):
                    add(f"  {task}")

            doc.build(story)
            QMessageBox.information(self, t("status_success"), t("export_pdf_success", path=fname))
        except Exception as e:
            QMessageBox.critical(self, t("export_error_title"), str(e))

    def _export_csv(self):
        if not self._analysis:
            QMessageBox.warning(self, t("export_no_analysis_title"), t("export_no_analysis2")); return
        fname, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer CSV",
            f"agrocam_ia_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV (*.csv)"
        )
        if not fname: return
        try:
            r  = self._analysis
            pl = r.get("plant_analysis", {}) or {}
            sl = r.get("soil_analysis",  {}) or {}
            yp = r.get("yield_prediction",{}) or {}
            cp = r.get("crop_params",    {}) or {}
            with open(fname,"w",newline="",encoding="utf-8-sig") as f:
                w = csv.writer(f)
                w.writerow([f"AgroCam IA v{Config.APP_VERSION}"])
                w.writerow(["Référence", r.get("report_id","")]); w.writerow(["Date", datetime.now().strftime("%d/%m/%Y %H:%M")])
                w.writerow(["Croisement Gemini×OpenAI", "OUI" if r.get("cross_validated") else "NON"])
                w.writerow([t("export_coherence"), f"{r.get('cross_coherence',0)*100:.0f}%"])
                w.writerow([])
                w.writerow([t("page_crop_title").upper(),""])
                for k,v in cp.items(): w.writerow([k,v])
                w.writerow([])
                w.writerow([t("diag_plant_section").replace("🌿 ","").upper(),""])
                w.writerow([t("diag_crop_detected"), pl.get("crop_type","")]); w.writerow([t("result_disease"), pl.get("primary_disease","")]); w.writerow([t("result_severity"), pl.get("severity","")]); w.writerow([t("result_confidence"), f"{float(pl.get('confidence',0) or 0)*100:.0f}%"])
                w.writerow([t("diag_yield_impact").replace("📉 ","").rstrip(" :"), pl.get("estimated_yield_impact","")])
                w.writerow([])
                w.writerow([t("diag_soil_section").replace("🪨 ","").upper(),""])
                for k,v in sl.items():
                    if k not in ("success","backend","model_type","recommendations","heuristic_warning","analysis_details"): w.writerow([k,v])
                w.writerow([])
                w.writerow([t("section_yield").upper(),""])
                w.writerow([t("pred_current"), yp.get("current_yield_tons_per_ha",0)]); w.writerow([t("pred_optimized"), yp.get("optimized_yield_tons_per_ha",0)]); w.writerow([t("pred_fao_base"), yp.get("base_yield",0)]); w.writerow([(t("pred_gain_achievable")), yp.get("improvement_percentage",0)]); w.writerow([t("pred_improvement"), yp.get("gap_to_fao_pct",0)]); w.writerow([t("result_score"), yp.get("score_agro",0)])
            QMessageBox.information(self, t("status_success"), t("export_csv_success", path=fname))
        except Exception as e:
            QMessageBox.critical(self, t("export_error_title"), str(e))


    #  Aide d'utilisation
    # ══════════════════════════════════════════════════════════
    def _show_help(self):
        dlg = QMessageBox(self)
        dlg.setWindowTitle(f"❓ {t('help_title')} — AgroCam IA v{Config.APP_VERSION}")
        dlg.setTextFormat(Qt.RichText)
        dlg.setText(
            f"<h2>🌿 AgroCam IA — {t('help_title')}</h2>"
            f"<h3>{t('help_step1_title')}</h3><p>{t('help_step1_body')}</p>"
            f"<h3>{t('help_step2_title')}</h3><p>{t('help_step2_body')}</p>"
            f"<h3>{t('help_step3_title')}</h3><p>{t('help_step3_body')}</p>"
            f"<h3>🔬 {t('section_results')}</h3><p>{t('help_results_body')}</p>"
            f"<h3>{t('help_offline_title')}</h3><p>{t('help_offline_body')}</p>"
        )
        dlg.setStandardButtons(QMessageBox.Ok)
        dlg.setMinimumWidth(600)
        dlg.exec_()


    # ══════════════════════════════════════════════════════════
    #  Reset
    # ══════════════════════════════════════════════════════════
    def _reset_all(self):
        self._plant_path=""; self._soil_path=""
        self._weather_data={}; self._analysis={}
        if hasattr(self,'_drop_plant'): self._drop_plant.clear()
        if hasattr(self,'_drop_soil'):  self._drop_soil.clear()
        if hasattr(self,'_lbl_plant'):  self._lbl_plant.setText("")
        if hasattr(self,'_lbl_soil'):   self._lbl_soil.setText("")
        if hasattr(self,'_weath_lay'):  self._show_w_placeholder()
        if hasattr(self,'_btn_recalc'): self._btn_recalc.setVisible(False)
        if hasattr(self,'_lbl_train_status'): self._lbl_train_status.setText("")
        if hasattr(self,'_progress_local'):   self._progress_local.setVisible(False)
        if hasattr(self,'_btn_quick'):
            self._btn_quick.setEnabled(True)
            self._btn_quick.setText("🔍  " + t("btn_quick_analyze"))
        self._rebuild_results()
        self._navigate(self.PAGE_IMAGES)
        self._status(t("new_analysis_ready"))

    def _current_breakpoint(self) -> str:
        """Retourne le palier responsif courant selon la largeur de la fenêtre."""
        w = self.width()
        if   w < 800:  return "xs"
        elif w < 1100: return "sm"
        elif w < 1400: return "md"
        elif w < 1700: return "lg"
        else:          return "xl"

    def resizeEvent(self, e):
        super().resizeEvent(e)
        w = self.width()

        # ── Sidebar adaptative sans rebuild ─────────────────────────────────
        if hasattr(self, '_sidebar'):
            if   w < 800:  self._sidebar.setFixedWidth(max(140, S().sidebar_width - 70))
            elif w < 1100: self._sidebar.setFixedWidth(max(170, S().sidebar_width - 40))
            elif w < 1400: self._sidebar.setFixedWidth(max(195, S().sidebar_width - 15))
            else:          self._sidebar.setFixedWidth(S().sidebar_width)

        # ── Rebuild complet si on change de palier ───────────────────────────
        bp = self._current_breakpoint()
        if hasattr(self, '_last_breakpoint') and bp != self._last_breakpoint:
            self._last_breakpoint = bp
            apply_responsive(w, self.height())
            self._rebuild_ui_responsive()

    def _rebuild_ui_responsive(self):
        """Reconstruit la feuille de style et la page courante après un changement de palier."""
        try:
            # Reconstruire le stylesheet global (inclut toutes les couleurs du thème actif)
            self.setStyleSheet(build_stylesheet())
            c = C()
            root = self.centralWidget()
            if root:
                root.setStyleSheet(f"background:{c['bg']};")
            if hasattr(self, '_stack'):
                self._stack.setStyleSheet(f"background:{c['bg']};")

            # Reconstruire la page actuellement affichée
            current_idx = self._stack.currentIndex()
            builders = [
                self._pg_images, self._pg_params, self._pg_weather,
                self._pg_diag,   self._pg_treat,  self._pg_pred,
                self._pg_suivi,  self._pg_settings, self._pg_chatbot,
            ]
            if 0 <= current_idx < len(builders):
                # Ne pas reconstruire la page chatbot — elle gère son propre style
                if current_idx == self.PAGE_CHATBOT and self._chatbot_widget is not None:
                    try:
                        self._chatbot_widget.refresh_style()
                    except Exception:
                        pass
                else:
                    old_w = self._stack.widget(current_idx)
                    new_w = builders[current_idx]()
                    self._stack.removeWidget(old_w)
                    old_w.deleteLater()
                    self._stack.insertWidget(current_idx, new_w)
                    self._stack.setCurrentIndex(current_idx)

            # Ajuster la sidebar
            if hasattr(self, '_sidebar'):
                self._sidebar.setFixedWidth(S().sidebar_width)
        except Exception:
            pass

    #  Page 8 — AgroBot Chatbot
    # ══════════════════════════════════════════════════════════
    def _pg_chatbot(self) -> QWidget:
        """Page chatbot agronomique — disponible en ligne et hors-ligne."""
        if not _CHATBOT_OK or self._chatbot is None:
            # Fallback si le module chatbot n'est pas disponible
            page, lay = mk_scroll_page()
            c = C()
            lay.addWidget(mk_section("🤖", "AgroBot"))
            lay.addWidget(mk_lbl(
                t("chatbot_unavailable"),
                S().font_size_body, False, c["warning"], wrap=True
            ))
            lay.addStretch()
            return page

        # Mettre à jour la langue du chatbot
        self._chatbot.set_language(I18n.get_language())

        # Créer ou recréer le widget chatbot
        try:
            page = ChatbotWidget(self._chatbot)
            self._chatbot_widget = page
            # Si une analyse est déjà disponible, en informer le chatbot
            if self._analysis:
                self._chatbot.set_analysis_context(self._analysis)
        except Exception as e:
            page = QWidget()
            lbl = QLabel(f"AgroBot {t("status_error")} : {e}")
            lbl.setWordWrap(True)
            QVBoxLayout(page).addWidget(lbl)
        return page


#  Entry point
# ══════════════════════════════════════════════════════════════════════════════
    def _pg_history(self) -> QWidget:
        """Page historique des consultations."""
        from auth_dialog import AuthSession, G as _G, QSS_AUTH
        from PyQt5.QtWidgets import (QTableWidget, QTableWidgetItem,
            QHeaderView, QAbstractItemView)
        from PyQt5.QtCore import QTimer
        import threading as _thr

        c = C()
        w = QWidget()
        w.setStyleSheet(f"background:{c['bg']};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(16)

        # Header
        hdr = QHBoxLayout()
        ttl = QLabel("🕘  Historique des consultations")
        ttl.setFont(QFont(S().font_family, S().font_size_body + 2, QFont.Bold))
        ttl.setStyleSheet(f"color:{c['text']};background:transparent;border:none;")
        hdr.addWidget(ttl); hdr.addStretch()

        ref_btn = QPushButton("🔄  Actualiser")
        ref_btn.setStyleSheet(f"""
            QPushButton {{
                background:{c['accent']};color:white;border:none;
                border-radius:8px;padding:8px 18px;font-size:13px;font-weight:bold;
            }}
            QPushButton:hover {{ background:{c['btn_hover']}; }}
        """)
        ref_btn.setCursor(Qt.PointingHandCursor)
        hdr.addWidget(ref_btn)
        lay.addLayout(hdr)

        # Subtitle
        sub = QLabel("Toutes vos analyses IA enregistrées dans le cloud")
        sub.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;"
                          f"font-size:13px;")
        lay.addWidget(sub)

        # Table
        table = QTableWidget(0, 6)
        table.setHorizontalHeaderLabels(
            ["📅 Date", "🔬 Type", "🌱 Culture",
             "📍 Localisation", "⭐ Score", "💰 Gain (FCFA)"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.setShowGrid(True)
        table.setStyleSheet(f"""
            QTableWidget {{
                background:{c['bg']};color:{c['text']};
                border:1px solid {c['border']};border-radius:10px;
                gridline-color:{c['surface2']};font-size:13px;
            }}
            QTableWidget::item {{ padding:8px 12px;border:none; }}
            QTableWidget::item:selected {{
                background:{c['accent']};color:white;
            }}
            QTableWidget::item:alternate {{ background:{c['surface2']}; }}
            QHeaderView::section {{
                background:{c['surface2']};color:{c['text2']};border:none;
                border-right:1px solid {c['border']};
                border-bottom:1px solid {c['border']};
                padding:9px 12px;font-weight:bold;font-size:12px;
            }}
        """)
        lay.addWidget(table)

        # Status label
        status = QLabel("Cliquez sur Actualiser pour charger votre historique.")
        status.setStyleSheet(f"color:{c['text2']};background:transparent;border:none;"
                             f"font-size:12px;")
        lay.addWidget(status)

        def _load():
            status.setText("⏳  Chargement en cours…")
            table.setRowCount(0)
            def _fetch():
                data = AuthSession.get().fetch_history()
                QTimer.singleShot(0, lambda: _populate(data))
            _thr.Thread(target=_fetch, daemon=True).start()

        def _populate(analyses):
            table.setRowCount(0)
            if not analyses:
                status.setText("Aucune consultation enregistrée pour ce compte.")
                return
            type_map = {"yield": "📈 Rendement", "disease": "🔬 Maladie", "pest": "🐛 Ravageur"}
            for a in analyses:
                row = table.rowCount(); table.insertRow(row)
                dt = a.get("created_at", "")
                try:
                    from datetime import datetime as _dt
                    dt = _dt.fromisoformat(dt).strftime("%d/%m/%Y %H:%M")
                except Exception: pass
                score = a.get("score_agro", 0)
                gain  = a.get("gain_fcfa",  0)
                vals  = [
                    dt,
                    type_map.get(a.get("type",""), a.get("type","—")),
                    a.get("crop","—"),
                    a.get("location","—"),
                    f"{score:.1f}/10" if score else "—",
                    f"{gain:,.0f} FCFA" if gain else "—",
                ]
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(str(val))
                    item.setTextAlignment(Qt.AlignCenter)
                    table.setItem(row, col, item)
            table.resizeRowsToContents()
            status.setText(f"✅  {len(analyses)} consultation(s) affichée(s)")

        ref_btn.clicked.connect(_load)
        # Auto-load when page is shown
        QTimer.singleShot(300, _load)
        return w


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(Config.APP_NAME)
    try:
        app.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        app.setAttribute(Qt.AA_UseHighDpiPixmaps,    True)
    except Exception:
        pass

    # Responsive sizing
    screen = app.primaryScreen()
    if screen:
        geom = screen.availableGeometry()
        apply_responsive(geom.width(), geom.height())

    if _HAS_AUTH:
        from auth_dialog import AppOrchestrator
        orch = AppOrchestrator(app)

        def _make_main():
            win = AgroIAApp()
            # Connecter le badge de déconnexion à l'orchestrateur
            if hasattr(win, '_user_badge') and hasattr(win._user_badge, 'logout_requested'):
                win._user_badge.logout_requested.connect(orch._on_logout)
            if hasattr(win, 'logout_signal'):
                win.logout_signal.connect(orch._on_logout)
            return win

        orch.set_main_factory(_make_main)
        orch.start()
        sys.exit(app.exec_())
    else:
        win = AgroIAApp()
        win.show()
        sys.exit(app.exec_())

if __name__ == "__main__":
    main()