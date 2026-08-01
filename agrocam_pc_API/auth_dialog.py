"""
auth_dialog.py — AgroCam IA v4.0 · Authentification centrale moderne

"""

import json, threading, smtplib, os, urllib.request, urllib.error, base64
from datetime import datetime
from typing   import Optional
from email.mime.multipart import MIMEMultipart
from email.mime.text      import MIMEText
from pathlib import Path

from PyQt5.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QStackedWidget, QApplication, QFrame, QSizePolicy,
    QGraphicsDropShadowEffect, QScrollArea, QComboBox, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QCheckBox,
)
from PyQt5.QtCore  import Qt, QThread, pyqtSignal, QSettings, QTimer, QSize, QEventLoop
from PyQt5.QtGui   import (QFont, QColor, QIcon, QPixmap, QPainter, QPainterPath,
                            QBrush, QLinearGradient)

try:
    import requests as _req
    _HAS_REQ = True
except ImportError:
    _HAS_REQ = False

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

API_BASE_URL   = os.getenv("API_BASE_URL",  "http://localhost:5000/api/v1")
FEEDBACK_TO    = "babgaiv95@gmail.com"
FEEDBACK_EVERY = 10

# IMAGE DE FOND
def _load_bg_pixmap() -> Optional[QPixmap]:
    """Charge l'image de fond depuis le dossier de l'application."""
    for candidate in [
        Path(__file__).resolve().parent / "agrocam_bg.png",
        Path(__file__).resolve().parent / "1774698651789_image.png",
    ]:
        if candidate.exists():
            px = QPixmap(str(candidate))
            if not px.isNull():
                return px
    return None

# COULEURS
G = {
    "white":  "#FFFFFF",
    "card":   "#FFFFFF",
    "inp":    "#F4F7F4",
    "inp2":   "#E8F5E9",
    "g1":     "#1B5E20",
    "g2":     "#2E7D32",
    "g3":     "#388E3C",
    "g4":     "#4CAF50",
    "g5":     "#66BB6A",
    "g6":     "#81C784",
    "g7":     "#A5D6A7",
    "tw":     "#1A2E1A",
    "tm":     "#2E5E2E",
    "ts":     "#388E3C",
    "tb":     "#4CAF50",
    "err":    "#E53935",
    "errb":   "#FFEBEE",
    "brd":    "#C8E6C9",
    "brd2":   "#A5D6A7",
    "placeholder": "#90A490",
}

QSS_AUTH = f"""
/* ─── Root ─── */
QWidget#authRoot {{
    background: transparent;
}}

/* ─── Card ─── */
QFrame#card {{
    background: #FFFFFF;
    border: none;
    border-radius: 8px;
}}

/* ─── Inputs ─── */
QLineEdit {{
    background: #FFFFFF;
    color: #333333;
    border: 1.5px solid #D8D8D8;
    border-radius: 5px;
    padding: 4px 14px 4px 42px;
    font-size: 16px;
    font-family: 'Segoe UI', Arial, sans-serif;
    selection-background-color: #1ABC9C;
}}
QLineEdit:focus {{
    border: 1.5px solid #1ABC9C;
    background: #F7FFFE;
}}
QLineEdit:hover:!focus {{
    border: 1.5px solid #AAAAAA;
}}

/* ─── Bouton principal ─── */
QPushButton#btnPrimary {{
    background: #1ABC9C;
    color: white;
    border: none;
    border-radius: 5px;
    padding: 14px;
    font-size: 14px;
    font-weight: bold;
    font-family: 'Segoe UI', Arial, sans-serif;
    letter-spacing: 1.5px;
}}
QPushButton#btnPrimary:hover {{ background: #17A589; }}
QPushButton#btnPrimary:pressed {{ background: #148A72; }}
QPushButton#btnPrimary:disabled {{ background: #A0D8CC; color: #E0F5F1; }}

/* ─── Liens ─── */
QPushButton#btnLink {{
    background: transparent;
    color: #1ABC9C;
    border: none;
    font-size: 13px;
    padding: 4px 2px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}
QPushButton#btnLink:hover {{ color: #17A589; text-decoration: underline; }}

/* ─── Erreur ─── */
QLabel#lblErr {{
    color: #E74C3C;
    background: #FDEDEC;
    border: 1px solid #F1948A;
    border-radius: 5px;
    padding: 8px 12px;
    font-size: 13px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}

/* ─── Succès ─── */
QLabel#lblSuccess {{
    color: #1ABC9C;
    background: #EAFAF1;
    border: 1px solid #A9DFBF;
    border-radius: 5px;
    padding: 8px 12px;
    font-size: 13px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}

/* ─── ComboBox ─── */
QComboBox {{
    background: #FFFFFF; color: #333333;
    border: 1.5px solid #D8D8D8; border-radius: 5px;
    padding: 10px 12px; font-size: 13px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}
QComboBox:focus {{ border: 1.5px solid #1ABC9C; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox QAbstractItemView {{
    background: white; color: #333333;
    selection-background-color: #1ABC9C;
    border: 1px solid #D8D8D8; border-radius: 4px;
}}

/* ─── Checkbox ─── */
QCheckBox {{
    color: #555555;
    font-size: 13px;
    font-family: 'Segoe UI', Arial, sans-serif;
    background: transparent;
    spacing: 6px;
}}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1.5px solid #AAAAAA;
    border-radius: 3px;
    background: white;
}}
QCheckBox::indicator:checked {{
    background: #1ABC9C;
    border-color: #1ABC9C;
}}

/* ─── Scrollbar ─── */
QScrollBar:vertical {{
    background: #F5F5F5; width: 5px; border-radius: 3px;
}}
QScrollBar::handle:vertical {{
    background: #1ABC9C; border-radius: 3px; min-height: 24px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

/* ─── Badge user ─── */
QWidget#userBadge {{
    background: rgba(255,255,255,0.95);
    border: 1px solid #D0EEE8;
    border-radius: 10px;
}}
QPushButton#btnLogout {{
    background: transparent; color: #E74C3C;
    border: 1px solid #F1948A; border-radius: 8px;
    padding: 4px 14px; font-size: 12px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}
QPushButton#btnLogout:hover {{ background: #FDEDEC; }}

/* ─── Table historique ─── */
QTableWidget {{
    background: white; color: #333333;
    border: 1px solid #D8D8D8; border-radius: 6px;
    gridline-color: #F0F0F0; font-size: 12px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}
QTableWidget::item {{ padding: 6px 10px; border: none; }}
QTableWidget::item:selected {{ background: #1ABC9C; color: white; }}
QHeaderView::section {{
    background: #F8F8F8; color: #555555;
    border: none;
    border-right: 1px solid #E8E8E8;
    border-bottom: 1px solid #E8E8E8;
    padding: 8px 12px;
    font-weight: bold; font-size: 12px;
    font-family: 'Segoe UI', Arial, sans-serif;
}}
"""


# WORKER HTTP
class _Worker(QThread):
    done = pyqtSignal(bool, str, dict)

    def __init__(self, endpoint: str, payload: dict, method: str = "POST"):
        super().__init__()
        self.endpoint = endpoint
        self.payload  = payload
        self.method   = method

    def run(self):
        try:
            url  = f"{API_BASE_URL}{self.endpoint}"
            body = json.dumps(self.payload).encode("utf-8")
            req  = urllib.request.Request(url, data=body, method=self.method)
            req.add_header("Content-Type", "application/json")
            req.add_header("Accept",       "application/json")
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
                # Accept success or message for forgot-password
                if r.getcode() in (200, 201):
                    if data.get("success") or data.get("status") == "success":
                        self.done.emit(True, data.get("message", "OK"), data.get("data", {}))
                    else:
                        msg = data.get("message") or (data.get("error") or {}).get("message", f"Erreur {r.getcode()}")
                        self.done.emit(False, msg, {})
                else:
                    msg = data.get("message") or (data.get("error") or {}).get("message", f"Erreur {r.getcode()}")
                    self.done.emit(False, msg, {})
        except urllib.error.URLError:
            self.done.emit(False,
                f"Serveur inaccessible\n({API_BASE_URL})\nVérifiez que api.py est lancé.", {})
        except Exception as e:
            self.done.emit(False, str(e), {})


# SESSION JWT
class AuthSession:
    _inst: Optional["AuthSession"] = None

    @classmethod
    def get(cls) -> "AuthSession":
        if cls._inst is None:
            cls._inst = cls()
        return cls._inst

    def __init__(self):
        self._s = QSettings("AgroCam", "AgroCamIA")
        self._user: Optional[dict] = None
        self._access: Optional[str] = None
        self._refresh: Optional[str] = None
        self._load()

    def _load(self):
        t = self._s.value("auth/access_token")
        u = self._s.value("auth/user")
        if t and u:
            try:
                self._access  = t
                self._refresh = self._s.value("auth/refresh_token")
                self._user    = json.loads(u)
            except Exception:
                self.clear()

    def save(self, data: dict):
        self._access  = data.get("access_token")
        self._refresh = data.get("refresh_token")
        self._user    = data.get("user", {})
        self._s.setValue("auth/access_token",  self._access  or "")
        self._s.setValue("auth/refresh_token", self._refresh or "")
        self._s.setValue("auth/user", json.dumps(self._user))

    def clear(self):
        self._access = self._refresh = self._user = None
        for k in ("auth/access_token","auth/refresh_token","auth/user"):
            self._s.remove(k)

    @property
    def is_logged_in(self) -> bool:
        return bool(self._access and self._user)

    @property
    def user(self) -> Optional[dict]:
        return self._user

    @property
    def user_lang(self) -> str:
        """Langue configurée par l'utilisateur lors de son inscription."""
        if self._user:
            return self._user.get("lang", "fr")
        return "fr"

    @property
    def access_token(self) -> Optional[str]:
        return self._access

    def auth_headers(self) -> dict:
        return {"Content-Type": "application/json",
                "Authorization": f"Bearer {self._access}"}

    def verify(self) -> bool:
        if not _HAS_REQ or not self._access:
            return False
        try:
            r = _req.get(f"{API_BASE_URL}/user/profile",
                         headers=self.auth_headers(), timeout=8)
            if r.status_code == 200 and r.json().get("success"):
                self._user = r.json().get("data", self._user)
                self._s.setValue("auth/user", json.dumps(self._user))
                return True
            if r.status_code == 401 and self._refresh:
                return self._try_refresh()
        except Exception:
            pass
        return False

    def _try_refresh(self) -> bool:
        try:
            r = _req.post(f"{API_BASE_URL}/auth/refresh",
                          json={"refresh_token": self._refresh}, timeout=10)
            if r.status_code == 200 and r.json().get("success"):
                self._access = r.json()["data"]["access_token"]
                self._s.setValue("auth/access_token", self._access)
                return True
        except Exception:
            pass
        self.clear()
        return False

    def save_analysis(self, ana_type: str, crop: str, location: str,
                      score_agro: float, gain_fcfa: float, result: dict) -> bool:
        """Enregistre une analyse sur le backend API (arrière-plan)."""
        if not _HAS_REQ or not self._access:
            return False
        def _post():
            try:
                _req.post(
                    f"{API_BASE_URL}/history",
                    headers=self.auth_headers(),
                    json={
                        "type": ana_type,
                        "crop": crop,
                        "location": location,
                        "score_agro": score_agro,
                        "gain_fcfa": gain_fcfa,
                        "result": result,
                    },
                    timeout=8,
                )
            except Exception:
                pass
        import threading as _t
        _t.Thread(target=_post, daemon=True).start()
        return True

    def fetch_history(self, page: int = 1) -> list:
        if not _HAS_REQ or not self._access:
            return []
        try:
            r = _req.get(f"{API_BASE_URL}/history?page={page}&per_page=50",
                         headers=self.auth_headers(), timeout=10)
            if r.status_code == 200:
                data = r.json()
                if data.get("success") or data.get("status") == "success":
                    d = data.get("data", {})
                    return d.get("analyses", []) if isinstance(d, dict) else []
            elif r.status_code == 401:
                # Token expiré — essayer de rafraîchir
                self._try_refresh()
        except Exception:
            pass
        return []


#FEEDBACK EMAIL
def _try_send_feedback(user_count: int, new_user: dict):
    def _send():
        now      = datetime.now().strftime("%d/%m/%Y à %H:%M")
        username = new_user.get("username", "—")
        email    = new_user.get("email",    "—")
        region   = new_user.get("region",   "—")
        lang     = new_user.get("lang",     "fr").upper()
        subject = f"[AgroCam IA] 🎉 {user_count} utilisateurs inscrits !"
        try:
            with open("feedback_log.txt", "a", encoding="utf-8") as f:
                f.write(f"[{now}] #{user_count} — {username} <{email}> "
                        f"| {region} | {lang}\n")
        except Exception:
            pass
    threading.Thread(target=_send, daemon=True).start()


def check_feedback_trigger(new_user: dict):
    def _check():
        try:
            url = f"{API_BASE_URL}/admin/user-count"
            req = urllib.request.Request(url)
            req.add_header("Accept", "application/json")
            with urllib.request.urlopen(req, timeout=5) as r:
                data  = json.loads(r.read().decode("utf-8"))
                count = data.get("count", data.get("data", {}).get("count", 0))
                if count > 0 and count % FEEDBACK_EVERY == 0:
                    _try_send_feedback(count, new_user)
        except Exception:
            pass
    threading.Thread(target=_check, daemon=True).start()


# WIDGET CHAMP AVEC ICÔNE
class _Field(QWidget):
    submitted = pyqtSignal()

    def __init__(self, icon: str, placeholder: str, pwd: bool = False):
        super().__init__()
        self.setStyleSheet("background:transparent;")
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        # Container principal avec bordure (style référence image)
        outer = QFrame()
        outer.setFixedHeight(50)
        outer.setStyleSheet(
            "QFrame{background:#FFFFFF;border:1.5px solid #D8D8D8;"
            "border-radius:5px;}"
            "QFrame:focus-within{border:1.5px solid #1ABC9C;}"
        )
        ol = QHBoxLayout(outer)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.setSpacing(0)

        self._icon = QLabel(icon)
        self._icon.setFixedWidth(42)
        self._icon.setAlignment(Qt.AlignCenter)
        self._icon.setStyleSheet("color:#BBBBBB;font-size:14px;background:transparent;border:none;")

        self._edit = QLineEdit()
        self._edit.setPlaceholderText(placeholder)
        self._edit.setStyleSheet(
            "QLineEdit{background:transparent;border:none;color:#333333;"
            "font-size:14px;font-family:'Segoe UI',Arial,sans-serif;"
            "padding:4px 8px 4px 0;}"
            "QLineEdit:focus{border:none;background:transparent;}"
        )
        if pwd:
            self._edit.setEchoMode(QLineEdit.Password)
        self._edit.returnPressed.connect(self.submitted)

        ol.addWidget(self._icon)
        ol.addWidget(self._edit)
        # outer is always added to row
        row.addWidget(outer)

        if pwd:
            self._eye = QPushButton("👁")
            self._eye.setFixedSize(38, 38)
            self._eye.setStyleSheet(
                "background:transparent;border:none;"
                "color:#BBBBBB;font-size:14px;")
            self._eye.setCursor(Qt.PointingHandCursor)
            self._eye.clicked.connect(self._toggle)
            ol.addWidget(self._eye)
            self._shown = False

    def _toggle(self):
        self._shown = not self._shown
        self._edit.setEchoMode(
            QLineEdit.Normal if self._shown else QLineEdit.Password)
        self._eye.setText("x" if self._shown else "👁")

    def text(self) -> str:
        return self._edit.text()

    def clear(self):
        self._edit.clear()

    def set_err(self, on: bool):
        border_color = "#E74C3C" if on else "#D8D8D8"
        bg_color     = "#FFF5F5" if on else "#FFFFFF"
        # Change the outer frame border (parent is the QFrame)
        parent = self._edit.parent()
        if parent:
            parent.setStyleSheet(
                f"QFrame{{background:{bg_color};border:1.5px solid {border_color};"
                f"border-radius:5px;}}"
                f"QFrame:focus-within{{border:1.5px solid #1ABC9C;}}"
            )


#  FOND AVEC IMAGE TRANSPARENTE
class _BgWidget(QWidget):
    """Widget racine qui affiche l'image de fond en plein écran ."""

    def __init__(self, opacity: float = 1.0):
        super().__init__()
        self._bg_px = _load_bg_pixmap()
        self._opacity = opacity  # kept for API compat but unused

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        if self._bg_px and not self._bg_px.isNull():
            # Image plein écran, couvre tout le widget
            scaled = self._bg_px.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation)
            x = (self.width()  - scaled.width())  // 2
            y = (self.height() - scaled.height()) // 2
            painter.setOpacity(1.0)
            painter.drawPixmap(x, y, scaled)
            painter.setOpacity(1.0)
        painter.end()


# FENÊTRE D'AUTH
class AuthWindow(QDialog):
    """
    Fenêtre d'authentification : badge centré sur fond blanc .
    """
    auth_success    = pyqtSignal()
    close_requested = pyqtSignal()

    # Pour compatibilité avec exec_() pattern
    Accepted = QDialog.Accepted

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("authRoot")
        self.setWindowTitle("AgroCam IA — Authentification")
        self.setWindowFlags(Qt.Window)
        try:
            self.setWindowIcon(QIcon("agro.ico"))
        except Exception:
            pass
        self.setStyleSheet(QSS_AUTH)
        self._worker: Optional[_Worker] = None
        self._mode = "login"
        self._build_ui()
        scr = QApplication.primaryScreen()
        if scr:
            self.setGeometry(scr.availableGeometry())
        self.showMaximized()

    def _build_ui(self):
        # Fond plein écran avec image
        self._bg = _BgWidget(opacity=1.0)
        outer_lay = QVBoxLayout(self)
        outer_lay.setContentsMargins(0, 0, 0, 0)
        outer_lay.addWidget(self._bg)

        #Layout sur le fond
        main_lay = QVBoxLayout(self._bg)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # Logo discret en haut à gauche
        top_bar = self._build_top_banner()
        main_lay.addWidget(top_bar)

        main_lay.addStretch(1)

        #  Badge centré
        badge_row = QHBoxLayout()
        badge_row.addStretch(1)
        self._card_frame = self._build_card()
        badge_row.addWidget(self._card_frame)
        badge_row.addStretch(1)
        main_lay.addLayout(badge_row)

        main_lay.addStretch(1)

        # Footer
        footer = QLabel("AgroCam IA  ·  Agriculture Intelligente  ·  Cameroun")
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet(
            "color:rgba(255,255,255,0.7);font-size:12px;background:transparent;"
            "padding:10px;")
        main_lay.addWidget(footer)


    def _build_top_banner(self) -> QWidget:
        """Logo AgroCam en haut à gauche — fond transparent sur image."""
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        w.setFixedHeight(70)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(32, 16, 32, 8)

        em = QLabel("🌿")
        em.setStyleSheet("font-size:28px;background:transparent;")

        name = QLabel("AgroCam IA")
        name.setStyleSheet(
            "color:white;font-size:22px;font-weight:bold;"
            "background:transparent;font-family:'Segoe UI',Arial,sans-serif;"
            "text-shadow: 1px 1px 4px rgba(0,0,0,0.5);")

        lay.addWidget(em)
        lay.addSpacing(8)
        lay.addWidget(name)
        lay.addStretch()
        return w

    def _build_card(self) -> QWidget:
        """Badge blanc central """
        card = QFrame()
        card.setObjectName("card")
        card.setFixedWidth(600)
        # La hauteur sera ajustée dynamiquement selon le mode
        self._card_frame = card
        self._update_card_height()

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(40)
        shadow.setColor(QColor(0, 0, 0, 60))
        shadow.setOffset(0, 4)
        card.setGraphicsEffect(shadow)

        cl = QVBoxLayout(card)
        #cl.setContentsMargins(40, 36, 40, 36)
        # Marges adaptées selon le mode
        if self._mode == "login":
            cl.setContentsMargins(40, 20, 40, 20)
        else:
            cl.setContentsMargins(40, 36, 40, 36)
        cl.setSpacing(0)

        #Titre dynamique
        self._ttl = QLabel("Login")
        self._ttl.setAlignment(Qt.AlignCenter)
        self._ttl.setStyleSheet(
            "color:#222222;font-size:28px;font-weight:bold;"
            "background:transparent;font-family:'Segoe UI',Arial,sans-serif;")
        self._sub = QLabel("")
        self._sub.setWordWrap(True)
        self._sub.setAlignment(Qt.AlignCenter)
        self._sub.setStyleSheet(
            "color:#888888;font-size:12px;background:transparent;"
            "font-family:'Segoe UI',Arial,sans-serif;")
        cl.addWidget(self._ttl)
        cl.addWidget(self._sub)
        cl.addSpacing(28)

        #Messages (erreur / succès)
        self._err = QLabel("")
        self._err.setObjectName("lblErr")
        self._err.setWordWrap(True)
        self._err.hide()
        cl.addWidget(self._err)
        self._msg_ok = QLabel("")
        self._msg_ok.setObjectName("lblSuccess")
        self._msg_ok.setWordWrap(True)
        self._msg_ok.hide()
        cl.addWidget(self._msg_ok)

        #Stack des formulaires
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background:transparent;")
        self._stack.addWidget(self._form_login())
        self._stack.addWidget(self._form_register())
        self._stack.addWidget(self._form_forgot())
        cl.addWidget(self._stack)
        cl.addSpacing(20)

        #Bouton principal
        self._btn = QPushButton("LOGIN")
        self._btn.setObjectName("btnPrimary")
        self._btn.setMinimumHeight(50)
        self._btn.setCursor(Qt.PointingHandCursor)
        self._btn.setStyleSheet("""
            QPushButton#btnPrimary {
                background: #1ABC9C;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                font-family: 'Segoe UI', Arial, sans-serif;
                letter-spacing: 1.5px;
            }
            QPushButton#btnPrimary:hover { background: #17A589; }
            QPushButton#btnPrimary:pressed { background: #148A72; }
            QPushButton#btnPrimary:disabled { background: #A0D8CC; color: #E0F5F1; }
        """)
        self._btn.clicked.connect(self._submit)
        cl.addWidget(self._btn)
        cl.addSpacing(14)

        #Remember me + Forgotten password (login only)
        row_rem = QHBoxLayout()
        row_rem.setSpacing(0)
        self._chk_remember = QCheckBox("Remember me")
        self._chk_remember.setStyleSheet(
            "color:#555555;font-size:13px;background:transparent;"
            "font-family:'Segoe UI',Arial,sans-serif;")
        row_rem.addWidget(self._chk_remember)
        row_rem.addStretch()
        self._lnk_forgot = QPushButton("Forgotten password")
        self._lnk_forgot.setObjectName("btnLink")
        self._lnk_forgot.setCursor(Qt.PointingHandCursor)
        self._lnk_forgot.setStyleSheet(
            "QPushButton#btnLink{background:transparent;color:#1ABC9C;border:none;"
            "font-size:13px;font-family:'Segoe UI',Arial,sans-serif;padding:0;}"
            "QPushButton#btnLink:hover{color:#17A589;text-decoration:underline;}")
        self._lnk_forgot.clicked.connect(lambda: self._switch("forgot"))
        row_rem.addWidget(self._lnk_forgot)
        self._row_rem_widget = QWidget()
        self._row_rem_widget.setStyleSheet("background:transparent;")
        self._row_rem_widget.setLayout(row_rem)
        cl.addWidget(self._row_rem_widget)
        cl.addSpacing(20)

        #  Séparateur
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("color:#E8E8E8;")
        cl.addWidget(sep)
        cl.addSpacing(16)

        #Lien alternatif (Sign up / Sign in)
        self._lnk = QPushButton("Don't have an account? Sign up")
        self._lnk.setObjectName("btnLink")
        self._lnk.setCursor(Qt.PointingHandCursor)
        self._lnk.setStyleSheet(
            "QPushButton#btnLink{background:transparent;color:#555555;border:none;"
            "font-size:13px;font-family:'Segoe UI',Arial,sans-serif;padding:0;}"
            "QPushButton#btnLink:hover{color:#1ABC9C;}"
            "QPushButton#btnLink > span{color:#1ABC9C;}")
        self._lnk.clicked.connect(lambda: self._switch("register"))
        cl.addWidget(self._lnk, alignment=Qt.AlignCenter)

        # Tabs (hidden, used internally for state)
        self._tab0 = QPushButton()
        self._tab0.setCheckable(True)
        self._tab0.setChecked(True)
        self._tab0.hide()
        self._tab1 = QPushButton()
        self._tab1.setCheckable(True)
        self._tab1.hide()

        return card

    def _update_card_height(self):
        """Ajuste la hauteur du badge selon le mode (login=480, register=580)"""
        if hasattr(self, '_card_frame'):
            if self._mode == "login":
                self._card_frame.setFixedHeight(480)
            else:
                self._card_frame.setFixedHeight(580)

    # FORMULAIRES
    def _lbl(self, t: str) -> QLabel:
        l = QLabel(t)
        l.setStyleSheet(
            f"color:{G['ts']};font-size:13px;font-weight:bold;"
            "background:transparent;font-family:'Segoe UI',Arial,sans-serif;")
        return l

    def _form_login(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        # Champs sans label au-dessus — style référence image
        self._l_email = _Field("✉", "Email or Username")
        self._l_email.submitted.connect(self._submit)
        self._l_pass  = _Field("🔒", "Password", pwd=True)
        self._l_pass.submitted.connect(self._submit)
        lay.addWidget(self._l_email)
        lay.addWidget(self._l_pass)
        return w

    def _form_register(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        scroll = QScrollArea()
        scroll.setWidget(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background:transparent;border:none;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(2, 0, 10, 0)
        lay.setSpacing(8)
        self._r_email  = _Field("", "Votre email")
        self._r_user   = _Field("", "Nom utilisateur")
        self._r_pass   = _Field("", "Min. 6 caractères", pwd=True)
        self._r_pass2  = _Field("", "Confirmer le mot de passe", pwd=True)
        self._r_region = _Field("", "Ex: Adamaoua, Centre (optionnel)")
        for f in (self._r_email, self._r_user, self._r_pass,
                  self._r_pass2, self._r_region):
            f.submitted.connect(self._submit)
        self._r_lang = QComboBox()
        self._r_lang.addItems(["🇫🇷  Français (fr)", "🇬🇧  English (en)"])
        note = QLabel("ℹ️  La langue sera utilisée dans toute l'application")
        note.setStyleSheet(
            f"color:{G['placeholder']};font-size:10px;background:transparent;")
        note.setWordWrap(True)
        for lab, wid in [
            ("Email *",              self._r_email),
            ("Nom d'utilisateur *",  self._r_user),
            ("Mot de passe *",       self._r_pass),
            ("Confirmer *",          self._r_pass2),
            ("Région",               self._r_region),
            ("Langue de l'interface", self._r_lang),
        ]:
            lay.addWidget(self._lbl(lab))
            lay.addWidget(wid)
        lay.addWidget(note)
        return scroll

    def _form_forgot(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        info = QLabel("Entrez votre email pour recevoir un lien de réinitialisation.")
        info.setWordWrap(True)
        info.setStyleSheet(
            f"color:{G['ts']};font-size:12px;background:transparent;"
            "font-family:'Segoe UI',Arial,sans-serif;")
        self._f_email = _Field("📧", "votre@email.com")
        self._f_email.submitted.connect(self._submit)
        lay.addWidget(info)
        lay.addWidget(self._lbl("Email"))
        lay.addWidget(self._f_email)
        lay.addStretch()
        return w

    # SWITCH MODE
    def _switch(self, mode: str):
        self._mode = mode
        self._err.hide()
        self._msg_ok.hide()
        self._tab0.setChecked(mode == "login")
        self._tab1.setChecked(mode == "register")
        self._update_card_height()

        if mode == "login":
            self._stack.setCurrentIndex(0)
            self._btn.setText("LOGIN")
            self._ttl.setText("Login")
            self._sub.setText("")
            self._lnk.setText("Don't have an account? Sign up")
            self._lnk.show()
            self._lnk_forgot.show()
            self._row_rem_widget.show()
            try: self._lnk.clicked.disconnect()
            except Exception: pass
            self._lnk.clicked.connect(lambda: self._switch("register"))

        elif mode == "register":
            self._stack.setCurrentIndex(1)
            self._btn.setText("Sign up")
            self._ttl.setText("Create Account")
            self._sub.setText("Join AgroCam IA — free and without commitment")
            self._lnk.setText("Already have an account? Sign in")
            self._lnk.show()
            self._lnk_forgot.hide()
            self._row_rem_widget.hide()
            try: self._lnk.clicked.disconnect()
            except Exception: pass
            self._lnk.clicked.connect(lambda: self._switch("login"))

        elif mode == "forgot":
            self._stack.setCurrentIndex(2)
            self._btn.setText("Send Reset Link")
            self._ttl.setText("Forgotten Password")
            self._sub.setText("Enter your email to receive a reset link")
            self._lnk.setText("← Back to Login")
            self._lnk.show()
            self._lnk_forgot.hide()
            self._row_rem_widget.hide()
            try: self._lnk.clicked.disconnect()
            except Exception: pass
            self._lnk.clicked.connect(lambda: self._switch("login"))


    #SUBMIT
    def _submit(self):
        self._err.hide()
        self._msg_ok.hide()
        if self._mode == "login":
            self._do_login()
        elif self._mode == "register":
            self._do_register()
        elif self._mode == "forgot":
            self._do_forgot()

    def _do_login(self):
        email = self._l_email.text().strip()
        pw    = self._l_pass.text()
        self._l_email.set_err(not email or "@" not in email)
        self._l_pass.set_err(len(pw) < 6)
        if not email or "@" not in email:
            self._show_err("Adresse email invalide"); return
        if len(pw) < 6:
            self._show_err("Mot de passe trop court (min. 6 caractères)"); return
        self._set_loading(True)
        self._worker = _Worker("/auth/login",
                               {"email": email.lower(), "password": pw})
        self._worker.done.connect(self._on_done)
        self._worker.start()

    def _do_register(self):
        email  = self._r_email.text().strip()
        user   = self._r_user.text().strip()
        pw     = self._r_pass.text()
        pw2    = self._r_pass2.text()
        region = self._r_region.text().strip()
        lang   = "en" if self._r_lang.currentIndex() == 1 else "fr"
        ok = True
        if not email or "@" not in email:
            self._r_email.set_err(True); ok = False
        if len(user) < 2:
            self._r_user.set_err(True); ok = False
        if len(pw) < 6:
            self._r_pass.set_err(True); ok = False
        if pw != pw2:
            self._r_pass2.set_err(True); ok = False
        if not ok:
            self._show_err("Corrigez les champs en rouge"); return
        self._set_loading(True)
        self._worker = _Worker("/auth/register", {
            "email": email.lower(), "username": user,
            "password": pw, "lang": lang, "region": region,
        })
        self._worker.done.connect(self._on_done)
        self._worker.start()

    def _do_forgot(self):
        email = self._f_email.text().strip()
        self._f_email.set_err(not email or "@" not in email)
        if not email or "@" not in email:
            self._show_err("Adresse email invalide"); return
        self._set_loading(True)
        self._worker = _Worker("/auth/forgot-password", {"email": email.lower()})
        self._worker.done.connect(self._on_forgot_done)
        self._worker.start()

    def _on_forgot_done(self, success: bool, message: str, data: dict):
        self._set_loading(False)
        if success:
            self._show_success(
                "✅  Si cet email est enregistré, un lien de réinitialisation "
                "vous a été envoyé. Vérifiez votre boîte mail.")
        else:
            # On affiche toujours un succès pour ne pas divulguer les emails
            self._show_success(
                "✅  Si cet email est enregistré, un lien de réinitialisation "
                "vous a été envoyé. Vérifiez votre boîte mail.")

    def _on_done(self, success: bool, message: str, data: dict):
        self._set_loading(False)
        if success:
            if self._mode == "register":
                # ── Inscription réussie → rediriger vers login (pas fermer) ──
                check_feedback_trigger(data.get("user", {}))
                # Sauvegarder la langue choisie mais PAS connecter l'utilisateur
                try:
                    user_lang = data.get("user", {}).get("lang", "fr")
                    from i18n import I18n
                    I18n.set_language(user_lang)
                except Exception:
                    pass
                self._show_success(
                    "✅  Account created successfully! Please sign in with your credentials.")
                self._switch("login")
                # Pré-remplir l'email si disponible
                try:
                    email = data.get("user", {}).get("email", "")
                    if email and hasattr(self, '_l_email'):
                        self._l_email._edit.setText(email)
                except Exception:
                    pass
            else:
                # ── Connexion réussie → sauvegarder session et ouvrir l'app ──
                AuthSession.get().save(data)
                # Appliquer la langue du profil utilisateur
                try:
                    from i18n import I18n
                    I18n.set_language(AuthSession.get().user_lang)
                except Exception:
                    pass
                self.auth_success.emit()
                self.accept()   # Ferme le dialog avec QDialog.Accepted
        else:
            self._show_err(message)

    def _show_err(self, msg: str):
        self._msg_ok.hide()
        self._err.setText(f"⚠️  {msg}")
        self._err.show()

    def _show_success(self, msg: str):
        self._err.hide()
        self._msg_ok.setText(msg)
        self._msg_ok.show()

    def _set_loading(self, on: bool):
        self._btn.setEnabled(not on)
        labels = {
            "login":    ("Connexion…",      "Se connecter"),
            "register": ("Création…",       "Créer mon compte"),
            "forgot":   ("Envoi en cours…", "Envoyer le lien"),
        }
        lbl = labels.get(self._mode, ("Chargement…", "OK"))
        self._btn.setText(lbl[0] if on else lbl[1])

    def closeEvent(self, event):
        self.close_requested.emit()
        event.accept()

    def keyPressEvent(self, event):
        # Empêcher Escape de fermer
        if event.key() == Qt.Key_Escape:
            return
        super().keyPressEvent(event)


# WIDGET BADGE UTILISATEUR (sidebar)
class UserBadgeWidget(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("userBadge")
        self.setStyleSheet(QSS_AUTH)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 4, 12, 4)
        lay.setSpacing(8)

        session = AuthSession.get()
        user    = session.user or {}
        name    = user.get("username", "Utilisateur")
        region  = user.get("region", "") or user.get("email", "")

        icon = QLabel("👤")
        icon.setStyleSheet("font-size:16px;background:transparent;")
        lay.addWidget(icon)

        info = QVBoxLayout()
        info.setSpacing(0)
        nm = QLabel(name)
        nm.setStyleSheet(
            f"color:{G['g4']};font-weight:bold;font-size:14px;background:transparent;"
            "font-family:'Segoe UI',Arial,sans-serif;"
        )
        sb = QLabel(region)
        sb.setStyleSheet(
            f"color:{G['ts']};font-size:11px;background:transparent;"
            "font-family:'Segoe UI',Arial,sans-serif;"
        )
        info.addWidget(nm)
        info.addWidget(sb)
        lay.addLayout(info)

        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet(f"color:{G['brd2']};")
        sep.setFixedWidth(1)
        lay.addWidget(sep)

        btn = QPushButton("⏻  Déconnexion")
        btn.setObjectName("btnLogout")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedHeight(28)                    # Hauteur fixe réduite
        btn.setStyleSheet(f"""
            QPushButton#btnLogout {{
                background: transparent;
                color: #E53935;
                border: 1px solid #FFCDD2;
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 12px;
                font-weight: bold;
                font-family: 'Segoe UI', Arial, sans-serif;
            }}
            QPushButton#btnLogout:hover {{
                background: #FFEBEE;
            }}
        """)
        btn.clicked.connect(self._on_logout)
        lay.addWidget(btn)

    def _on_logout(self):
        rep = QMessageBox.question(
            self, "Déconnexion",
            "Voulez-vous vraiment vous déconnecter ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if rep == QMessageBox.Yes:
            if _HAS_REQ:
                sess = AuthSession.get()
                threading.Thread(
                    target=lambda: _req.post(
                        f"{API_BASE_URL}/auth/logout",
                        headers=sess.auth_headers(), timeout=5),
                    daemon=True).start()
            AuthSession.get().clear()
            self.logout_requested.emit()


#FENÊTRE HISTORIQUE
class HistoryWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.Window)
        self.setWindowTitle("AgroCam IA — Historique des consultations")
        try:
            self.setWindowIcon(QIcon("agro.ico"))
        except Exception:
            pass
        self.setStyleSheet(QSS_AUTH + f"QWidget {{ background:white; color:{G['tw']}; }}")
        self.resize(900, 600)
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(16)
        hdr = QHBoxLayout()
        ttl = QLabel("📊  Historique des consultations")
        ttl.setStyleSheet(
            f"color:{G['tw']};font-size:20px;font-weight:bold;background:transparent;"
            "font-family:'Segoe UI',Arial,sans-serif;")
        hdr.addWidget(ttl)
        hdr.addStretch()
        refresh_btn = QPushButton("🔄  Actualiser")
        refresh_btn.setStyleSheet(f"""
            QPushButton {{ background:{G['g2']};color:white;border:none;border-radius:8px;
                padding:8px 18px;font-size:13px;font-weight:bold; }}
            QPushButton:hover {{ background:{G['g3']}; }}
        """)
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.clicked.connect(self._load_data)
        hdr.addWidget(refresh_btn)
        lay.addLayout(hdr)
        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels([
            "Date", "Type", "Culture", "Localisation", "Score", "Gain (FCFA)"])
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        lay.addWidget(self._table)
        self._status = QLabel("Chargement…")
        self._status.setStyleSheet(
            f"color:{G['ts']};font-size:12px;background:transparent;")
        lay.addWidget(self._status)

    def _load_data(self):
        self._status.setText("Chargement en cours…")
        self._table.setRowCount(0)
        def _fetch():
            data = AuthSession.get().fetch_history()
            QTimer.singleShot(0, lambda: self._populate(data))
        threading.Thread(target=_fetch, daemon=True).start()

    def _populate(self, analyses: list):
        self._table.setRowCount(0)
        if not analyses:
            self._status.setText("Aucune consultation enregistrée pour ce compte.")
            return
        type_labels = {"yield": "📈 Rendement", "disease": "🔬 Maladie", "pest": "🐛 Ravageur"}
        for a in analyses:
            row = self._table.rowCount()
            self._table.insertRow(row)
            dt = a.get("created_at", "")
            try: dt = datetime.fromisoformat(dt).strftime("%d/%m/%Y %H:%M")
            except Exception: pass
            t_label = type_labels.get(a.get("type", ""), a.get("type", "—"))
            score   = a.get("score_agro", 0)
            gain    = a.get("gain_fcfa", 0)
            vals = [dt, t_label, a.get("crop", "—"), a.get("location", "—"),
                    f"{score:.1f}/10" if score else "—",
                    f"{gain:,.0f}" if gain else "—"]
            for col, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                item.setForeground(QColor(G["tw"]))
                item.setTextAlignment(Qt.AlignCenter)
                self._table.setItem(row, col, item)
        self._table.resizeRowsToContents()
        self._status.setText(f"✅  {len(analyses)} consultation(s) chargée(s)")


# ORCHESTRATEUR PRINCIPAL
class AppOrchestrator:
    def __init__(self, qt_app):
        self._app      = qt_app
        self._auth_win: Optional[AuthWindow] = None
        self._main_win = None
        self._factory  = None

    def set_main_factory(self, factory):
        self._factory = factory

    def start(self):
        sess = AuthSession.get()
        if sess.is_logged_in:
            threading.Thread(target=sess.verify, daemon=True).start()
            self._open_main()
        else:
            self._open_auth()

    def _open_auth(self):
        if self._main_win:
            self._main_win.hide()
        self._auth_win = AuthWindow()
        self._auth_win.auth_success.connect(self._on_auth_success)
        self._auth_win.close_requested.connect(self._app.quit)
        self._auth_win.show()

    def _on_auth_success(self):
        if self._auth_win:
            self._auth_win.hide()
            self._auth_win.deleteLater()
            self._auth_win = None
        self._open_main()

    def _open_main(self):
        if self._factory and self._main_win is None:
            self._main_win = self._factory()
            # Connecter le signal de déconnexion
            if hasattr(self._main_win, "logout_signal"):
                try:
                    self._main_win.logout_signal.disconnect()
                except Exception:
                    pass
                self._main_win.logout_signal.connect(self._on_logout)
            # Aussi connecter via le badge utilisateur dans la statusbar
            if hasattr(self._main_win, "_user_badge"):
                badge = self._main_win._user_badge
                if hasattr(badge, "logout_requested"):
                    try:
                        badge.logout_requested.disconnect()
                    except Exception:
                        pass
                    badge.logout_requested.connect(self._on_logout)
        if self._main_win:
            self._main_win.showMaximized()

    def _on_logout(self):
        """Déconnexion : ferme la fenêtre principale, efface session, rouvre auth."""
        # Effacer la session JWT
        try:
            AuthSession.get().clear()
        except Exception:
            pass
        # Fermer proprement la fenêtre principale
        if self._main_win is not None:
            try:
                self._main_win.hide()
                self._main_win.close()
                self._main_win.deleteLater()
            except Exception:
                pass
            self._main_win = None
        # Réouvrir l'écran d'authentification
        self._open_auth()


# COMPATIBILITÉ
class AuthDialog(AuthWindow):
    """Alias pour compatibilité avec l'ancien code — supporte exec_()."""
    pass


def ensure_authenticated(parent=None) -> bool:
    sess = AuthSession.get()
    if sess.is_logged_in:
        threading.Thread(target=sess.verify, daemon=True).start()
        return True
    win = AuthWindow()
    result = {"ok": False}

    def _on_ok():
        result["ok"] = True

    win.auth_success.connect(_on_ok)
    win.show()
    loop = QEventLoop()
    win.auth_success.connect(loop.quit)
    win.close_requested.connect(loop.quit)
    loop.exec_()
    return result["ok"]
