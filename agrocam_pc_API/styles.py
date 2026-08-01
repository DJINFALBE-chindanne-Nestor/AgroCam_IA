"""
styles.py — AgroCam IA v5.2
Deux thèmes uniquement : "dark" (sombre) et "light" (clair).
En mode clair, TOUTE l'interface (toutes les pages, widgets, dialogues)
utilise des fonds blancs/clairs avec des textes noirs/foncés lisibles.
"""
from dataclasses import dataclass, field
from typing import Dict


# ══════════════════════════════════════════════════════════════════════════════
#  Palettes de couleurs — 2 thèmes uniquement
# ══════════════════════════════════════════════════════════════════════════════

PALETTES: Dict[str, Dict[str, str]] = {

    # ── THÈME SOMBRE ────────────────────────────────────────────────────────
    "dark": {
        "bg":          "#0F1A12",   # fond principal
        "surface":     "#182318",   # panneaux / sidebar
        "surface2":    "#1E2E1E",   # éléments secondaires
        "card_bg":     "#1A271A",   # cartes
        "text":        "#E8F5E9",   # texte principal (clair sur fond sombre)
        "text2":       "#A5D6A7",   # texte secondaire / sous-titres
        "accent":      "#4CAF50",   # couleur d'accentuation verte
        "highlight":   "#66BB6A",   # survol / mise en évidence
        "success":     "#69F0AE",   # messages de succès
        "warning":     "#FFD54F",   # avertissements
        "error":       "#EF5350",   # erreurs
        "info":        "#42A5F5",   # informations
        "gold":        "#FFD700",   # médailles / scores élevés
        "btn_primary": "#388E3C",   # boutons principaux
        "btn_hover":   "#43A047",   # survol boutons
        "btn_text":    "#FFFFFF",   # texte des boutons
        "progress":    "#4CAF50",   # barres de progression
        "border":      "#2E4A2E",   # bordures
        "input_bg":    "#182318",   # fond des champs de saisie
        "placeholder": "#5A8A5A",   # texte placeholder
        "scrollbar":   "#2E4A2E",   # fond scrollbar
        "dialog_bg":   "#0F1A12",   # fond des dialogues/popups
        "menu_bg":     "#182318",   # fond des menus déroulants
        "selection_bg":"#388E3C",   # sélection dans les listes
        "selection_fg":"#FFFFFF",   # texte sélectionné
    },

    # ── THÈME CLAIR MODERNE ──────────────────────────────────────────────────
    # Design système : Material Design 3 / Linear / Vercel.
    # Fond gris très doux (pas blanc pur), accents vert forêt profond,
    # séparateurs fins, ombres subtiles — lisibilité maximale.
    "light": {
        "bg":          "#F5F7F5",   # fond global — gris-vert très doux (pas blanc pur)
        "surface":     "#FFFFFF",   # sidebar, header — blanc pur (contraste avec bg)
        "surface2":    "#E8EDE8",   # cellules imbriquées, tags — gris-vert léger
        "card_bg":     "#FFFFFF",   # cartes — blanc pur
        "text":        "#111811",   # texte principal — quasi-noir naturel
        "text2":       "#4A5E4A",   # texte secondaire — gris-vert foncé lisible
        "accent":      "#1E6B3A",   # accentuation — vert forêt profond WCAG AA
        "highlight":   "#27854A",   # hover accent — vert un peu plus vif
        "success":     "#145C2E",   # succès — vert très foncé
        "warning":     "#9C4000",   # avertissement — orange brûlé foncé
        "error":       "#B0181C",   # erreur — rouge foncé WCAG AA
        "info":        "#0F4C8A",   # info — bleu marine
        "gold":        "#8A5000",   # or/score élevé — ambre foncé
        "btn_primary": "#1E6B3A",   # bouton principal — vert forêt
        "btn_hover":   "#155228",   # hover bouton — vert encore plus foncé
        "btn_text":    "#FFFFFF",   # texte bouton — blanc
        "progress":    "#1E6B3A",   # barres de progression
        "border":      "#C8D6C8",   # bordures — gris-vert doux bien visible
        "input_bg":    "#FFFFFF",   # fond champs — blanc pur
        "placeholder": "#7A9280",   # placeholder — gris-vert neutre
        "scrollbar":   "#C8D6C8",   # fond scrollbar
        "dialog_bg":   "#FFFFFF",   # dialogues
        "menu_bg":     "#FFFFFF",   # menus déroulants
        "selection_bg":"#1E6B3A",   # sélection
        "selection_fg":"#FFFFFF",   # texte sélectionné
    },
}

# Alias de rétrocompatibilité : anciens noms de thèmes → nouveau mapping
_THEME_ALIASES: Dict[str, str] = {
    "dark_green":  "dark",
    "light_earth": "light",
    "ocean_blue":  "dark",
    "savana":      "dark",
}


def resolve_theme(name: str) -> str:
    """Retourne le nom de thème canonique ('dark' ou 'light') depuis un alias ou nom direct."""
    if name in PALETTES:
        return name
    return _THEME_ALIASES.get(name, "dark")


# ══════════════════════════════════════════════════════════════════════════════
#  Paramètres globaux de l'application
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class AppSettings:
    theme: str             = "dark"         # "dark" | "light"
    font_family: str       = "Segoe UI"
    font_size_body: int    = 18
    font_size_h1: int      = 20
    font_size_sidebar: int = 25
    font_size_section: int = 18
    font_size_title: int   = 18
    card_radius: int       = 10
    btn_radius: int        = 8
    sidebar_width: int     = 260
    header_height: int     = 56
    accent_override: str   = ""
    language: str          = "fr"           # "fr" | "en"

    @property
    def colors(self) -> Dict[str, str]:
        canonical = resolve_theme(self.theme)
        return PALETTES.get(canonical, PALETTES["dark"])

    @property
    def is_light(self) -> bool:
        """Retourne True si le thème actif est clair."""
        return resolve_theme(self.theme) == "light"


# Singleton global
APP_SETTINGS = AppSettings()


# ══════════════════════════════════════════════════════════════════════════════
#  Adaptation responsive — recalcule les tailles selon la résolution
# ══════════════════════════════════════════════════════════════════════════════

def apply_responsive(screen_w: int, screen_h: int, settings: AppSettings = None) -> None:
    """
    Adapte toutes les tailles de l'AppSettings singleton (ou settings)
    en fonction de la résolution disponible.

    Paliers :
      xs  < 800 px  : tablette/netbook
      sm  < 1100 px : laptop 11-13 pouces
      md  < 1400 px : laptop 14-15 pouces / FullHD
      lg  < 1700 px : 1440p / grand écran
      xl  >= 1700px : 4K / bureau large
    """
    s = settings or APP_SETTINGS

    if screen_w < 800:
        s.font_size_body    = 12
        s.font_size_sidebar = 14
        s.font_size_section = 13
        s.font_size_title   = 14
        s.card_radius       = 8
        s.btn_radius        = 6
        s.sidebar_width     = 175
        s.header_height     = 42
    elif screen_w < 1100:
        s.font_size_body    = 13
        s.font_size_sidebar = 15
        s.font_size_section = 14
        s.font_size_title   = 15
        s.card_radius       = 9
        s.btn_radius        = 7
        s.sidebar_width     = 200
        s.header_height     = 48
    elif screen_w < 1400:
        s.font_size_body    = 14
        s.font_size_sidebar = 16
        s.font_size_section = 15
        s.font_size_title   = 16
        s.card_radius       = 10
        s.btn_radius        = 8
        s.sidebar_width     = 220
        s.header_height     = 52
    elif screen_w < 1700:
        s.font_size_body    = 15
        s.font_size_sidebar = 18
        s.font_size_section = 16
        s.font_size_title   = 17
        s.card_radius       = 11
        s.btn_radius        = 9
        s.sidebar_width     = 250
        s.header_height     = 58
    else:
        s.font_size_body    = 17
        s.font_size_sidebar = 21
        s.font_size_section = 19
        s.font_size_title   = 21
        s.card_radius       = 14
        s.btn_radius        = 10
        s.sidebar_width     = 290
        s.header_height     = 66


# ══════════════════════════════════════════════════════════════════════════════
#  Construction de la feuille de style Qt
#  IMPORTANT — thème clair : on force explicitement les fonds clairs sur TOUS
#  les widgets Qt afin d'éviter que le style système Windows/Linux ne remplace
#  certains fonds par du gris foncé ou du noir.
# ══════════════════════════════════════════════════════════════════════════════

def build_stylesheet(settings: AppSettings = None) -> str:
    s = settings or APP_SETTINGS
    c = s.colors
    ff = s.font_family
    fs = s.font_size_body

    # Couleur de fond explicite pour les popups/dialogues système
    dialog_bg  = c.get("dialog_bg",  c["bg"])
    menu_bg    = c.get("menu_bg",    c["surface"])
    input_bg   = c.get("input_bg",   c["surface"])
    placeholder= c.get("placeholder",c["text2"])
    sel_bg     = c.get("selection_bg",c["accent"])
    sel_fg     = c.get("selection_fg","#FFFFFF")
    scrollbar  = c.get("scrollbar",   c["surface"])

    # En thème clair : bordures visibles et effets modernes
    input_border_w = "1.5px" if s.is_light else "1px"
    input_border   = c["border"]

    # Ombre portée légère pour les cartes (thème clair uniquement)
    card_shadow    = ("1px 2px 8px rgba(0,0,0,0.08)" if s.is_light
                      else "none")
    # Fond global : thème clair légèrement warm, sombre = vert très foncé
    body_bg_extra  = "background-image: none;" if s.is_light else ""

    # Couleur texte au hover : noir en thème clair, blanc en thème sombre
    hover_text     = "#000000" if s.is_light else "#FFFFFF"
    # Hover texte navigation :
    #   sombre → vert lime très lumineux (contraste élevé sur fond vert foncé)
    #   clair  → noir
    nav_hover_text = "#000000" if s.is_light else "#CCFF90"

    return f"""
/* ════════════════════════════════════════════════════════
   RESET GLOBAL — appliqué à TOUS les widgets sans exception
   En thème clair, force les fonds blancs et textes noirs.
   ════════════════════════════════════════════════════════ */
* {{
    color: {c['text']};
    background-color: {c['bg']};
    font-family: "{ff}";
    font-size: {fs}px;
}}

/* ── Fenêtre principale ─────────────────────────────── */
QMainWindow, QDialog, QWidget {{
    background-color: {c['bg']};
    color: {c['text']};
    font-family: "{ff}";
    font-size: {fs}px;
}}

/* ── Force explicite thème clair sur tous les conteneurs ─ */
QWidget > QWidget {{
    background-color: {c['bg']};
    color: {c['text']};
}}

/* ── Tous les QFrame (pages, conteneurs, etc.) ──────── */
QFrame {{
    background-color: {c['bg']};
    color: {c['text']};
}}

/* ── ScrollArea ─────────────────────────────────────── */
QScrollArea {{
    border: none;
    background-color: {c['bg']};
    color: {c['text']};
}}
QScrollArea > QWidget > QWidget {{
    background-color: {c['bg']};
}}
QScrollBar:vertical {{
    background: transparent;
    width: {7 if s.is_light else 8}px;
    border-radius: 4px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {c['border']};
    border-radius: 3px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: {c['accent']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: {7 if s.is_light else 8}px;
    border-radius: 4px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {c['border']};
    border-radius: 3px;
    min-width: 28px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {c['accent']};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ── Boutons ────────────────────────────────────────── */
QPushButton {{
    background-color: {c['btn_primary']};
    color: {c['btn_text']};
    border: none;
    border-radius: {s.btn_radius}px;
    padding: 8px 18px;
    font-weight: bold;
    font-size: {fs}px;
}}
QPushButton:hover {{
    background-color: {c['btn_hover']};
    color: {hover_text};
    border: none;
}}
QPushButton:pressed {{
    background-color: {c['accent']};
    color: {hover_text};
}}
QPushButton:disabled {{
    background-color: {c['surface2']};
    color: {c['text2']};
}}
QPushButton#btn_secondary {{
    background-color: {c['surface2']};
    color: {c['text']};
    border: 1px solid {c['border']};
}}
QPushButton#btn_secondary:hover {{
    background-color: {c['accent']};
    color: {hover_text};
    border-color: {c['accent']};
}}

/* ── Champs de saisie — bordure visible en thème clair ── */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    border: {input_border_w} solid {input_border};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 2px solid {c['accent']};
}}
QPushButton#btn_danger {{
    background-color: {c['error']};
    color: #FFFFFF;
}}
QPushButton#btn_danger:hover {{
    background-color: {c['error']};
    color: #FFFFFF;
    opacity: 0.85;
}}

/* ── QComboBox ──────────────────────────────────────── */
QComboBox {{
    background-color: {input_bg};
    color: {c['text']};
    border: {input_border_w} solid {input_border};
    border-radius: {s.btn_radius}px;
    padding: 6px 12px;
    font-size: {fs}px;
    min-height: 32px;
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}
QComboBox:hover {{
    border-color: {c['accent']};
    border-width: 2px;
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {c['text2']};
    margin-right: 6px;
}}
QComboBox QAbstractItemView {{
    background-color: {menu_bg};
    color: {c['text']};
    border: 1px solid {c['border']};
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
    outline: none;
}}

/* ── QLineEdit ──────────────────────────────────────── */
QLineEdit {{
    background-color: {input_bg};
    color: {c['text']};
    border: {input_border_w} solid {input_border};
    border-radius: {s.btn_radius}px;
    padding: 6px 12px;
    font-size: {fs}px;
    min-height: 30px;
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}
QLineEdit:focus {{
    border: 2px solid {c['accent']};
    background-color: {c['surface2']};
    color: {c['text']};
}}
QLineEdit::placeholder {{
    color: {placeholder};
}}

/* ── QTextEdit / QPlainTextEdit ─────────────────────── */
QTextEdit, QPlainTextEdit {{
    background-color: {input_bg};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: {s.card_radius}px;
    padding: 8px;
    font-size: {fs}px;
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}
QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {c['accent']};
    color: {c['text']};
}}

/* ── QSlider ────────────────────────────────────────── */
QSlider::groove:horizontal {{
    background: {c['surface2']};
    height: 6px;
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {c['accent']};
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
}}
QSlider::sub-page:horizontal {{
    background: {c['accent']};
    border-radius: 3px;
}}

/* ── QProgressBar — visible dans les deux thèmes ──── */
QProgressBar {{
    background-color: {'#D0DDD0' if s.is_light else c['surface2']};
    border: {'1.5px solid ' + c['border'] if s.is_light else 'none'};
    border-radius: 6px;
    text-align: center;
    color: {c['text']};
    min-height: 13px;
    font-size: {fs - 2}px;
    font-weight: bold;
}}
QProgressBar::chunk {{
    background-color: {c['accent']};
    border-radius: 6px;
}}

/* ── QLabel ─────────────────────────────────────────── */
QLabel {{
    background: transparent;
    color: {c['text']};
}}

/* ── QFrame cartes ──────────────────────────────────── */
QFrame#card {{
    background-color: {c['card_bg']};
    color: {c['text']};
    border: 1px solid {c['surface2']};
    border-radius: {s.card_radius}px;
}}
QFrame#card_accent {{
    background-color: {c['card_bg']};
    color: {c['text']};
    border: 1px solid {c['accent']};
    border-radius: {s.card_radius}px;
}}

/* ── Sidebar navigation ─────────────────────────────── */
QPushButton#btn_nav {{
    background: transparent;
    color: {c['text2']};
    border: none;
    border-radius: 8px;
    text-align: left;
    padding: 10px 16px;
    font-size: {s.font_size_sidebar}px;
    font-weight: normal;
}}
QPushButton#btn_nav:hover {{
    background: {'rgba(30,107,58,0.08)' if s.is_light else 'transparent'};
    color: {c['accent'] if s.is_light else c['text']};
    font-weight: bold;
    border-radius: 6px;
}}
QPushButton#btn_nav_active {{
    background: {c['accent']};
    color: {'#FFFFFF' if s.is_light else '#CCFF90'};
    border: none;
    border-left: 4px solid {c['highlight']};
    border-radius: 0px;
    text-align: left;
    padding: 10px 12px;
    font-size: {s.font_size_sidebar}px;
    font-weight: bold;
}}
QPushButton#btn_nav_active:hover {{
    background: {c['highlight']};
    color: {'#FFFFFF' if s.is_light else '#CCFF90'};
    border-left: 4px solid {c['btn_hover']};
    font-weight: bold;
}}

/* ── QMessageBox ────────────────────────────────────── */
QMessageBox {{
    background-color: {dialog_bg};
    color: {c['text']};
}}
QMessageBox QLabel {{
    background-color: {dialog_bg};
    color: {c['text']};
    font-size: {fs}px;
}}
QMessageBox QPushButton {{
    min-width: 80px;
    min-height: 32px;
    background-color: {c['btn_primary']};
    color: {c['btn_text']};
}}
QMessageBox QPushButton:hover {{
    background-color: {c['btn_hover']};
    color: {hover_text};
}}

/* ── QFileDialog ─────────────────────────────────────── */
QFileDialog {{
    background-color: {dialog_bg};
    color: {c['text']};
}}
QFileDialog QWidget {{
    background-color: {dialog_bg};
    color: {c['text']};
}}
QFileDialog QLabel {{
    background-color: transparent;
    color: {c['text']};
}}
QFileDialog QLineEdit {{
    background-color: {input_bg};
    color: {c['text']};
    border: 1px solid {c['border']};
}}
QFileDialog QListView, QFileDialog QTreeView {{
    background-color: {menu_bg};
    color: {c['text']};
    border: 1px solid {c['border']};
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}
QFileDialog QPushButton {{
    background-color: {c['btn_primary']};
    color: {c['btn_text']};
}}

/* ── QListView / QTreeView / QTableView ─────────────── */
QListView, QTreeView, QTableView {{
    background-color: {menu_bg};
    color: {c['text']};
    border: 1px solid {c['border']};
    alternate-background-color: {c['surface2']};
    gridline-color: {c['border']};
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}
QListView::item:hover, QTreeView::item:hover {{
    background-color: {c['surface2']};
    color: {c['text']};
}}
QHeaderView::section {{
    background-color: {c['surface']};
    color: {c['text']};
    border: 1px solid {c['border']};
    padding: 4px 8px;
    font-weight: bold;
}}

/* ── QToolTip — fond/texte adapté au thème, sans carte ─ */
QToolTip {{
    background-color: {'#FFFFFF' if s.is_light else '#1A2B1A'};
    color: {'#111811' if s.is_light else '#EDFAED'};
    border: {'1.5px solid #4A7A4A' if s.is_light else '1px solid #3A5A3A'};
    padding: 6px 12px;
    font-size: {fs - 1}px;
    font-family: "{ff}";
    border-radius: 5px;
}}

/* ── QTabWidget ─────────────────────────────────────── */
QTabWidget::pane {{
    border: 1px solid {c['border']};
    background: {c['surface']};
    border-radius: {s.card_radius}px;
}}
QTabBar::tab {{
    background: {c['surface']};
    color: {c['text2']};
    border: 1px solid {c['border']};
    padding: 8px 18px;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
}}
QTabBar::tab:selected {{
    background: {c['card_bg']};
    color: {c['accent']};
    border-bottom: 2px solid {c['accent']};
}}
QTabBar::tab:hover {{
    background: {c['surface2']};
    color: {c['text']};
}}

/* ── QCheckBox ──────────────────────────────────────── */
QCheckBox {{
    color: {c['text']};
    spacing: 8px;
    background: transparent;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border: 2px solid {c['border']};
    border-radius: 4px;
    background: {input_bg};
}}
QCheckBox::indicator:checked {{
    background: {c['accent']};
    border-color: {c['accent']};
}}

/* ── QRadioButton ───────────────────────────────────── */
QRadioButton {{
    color: {c['text']};
    spacing: 8px;
    background: transparent;
}}
QRadioButton::indicator {{
    width: 16px;
    height: 16px;
    border: 2px solid {c['border']};
    border-radius: 8px;
    background: {input_bg};
}}
QRadioButton::indicator:checked {{
    background: {c['accent']};
    border-color: {c['accent']};
}}

/* ── QSpinBox / QDoubleSpinBox ──────────────────────── */
QSpinBox, QDoubleSpinBox {{
    background-color: {input_bg};
    color: {c['text']};
    border: {input_border_w} solid {input_border};
    border-radius: {s.btn_radius}px;
    padding: 4px 8px;
    font-size: {fs}px;
    min-height: 30px;
    selection-background-color: {sel_bg};
    selection-color: {sel_fg};
}}
QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 2px solid {c['accent']};
}}
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    background-color: {c['surface2']};
    border: none;
    width: 20px;
}}

/* ── QGroupBox ──────────────────────────────────────── */
QGroupBox {{
    background-color: {c['surface']};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: {s.card_radius}px;
    margin-top: 12px;
    font-weight: bold;
    font-size: {fs}px;
    padding: 8px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 8px;
    color: {c['accent']};
    background-color: {c['bg']};
}}

/* ── Settings block ─────────────────────────────────── */
QFrame#settings_block {{
    background: {c['surface']};
    color: {c['text']};
    border-radius: {s.card_radius}px;
    border: 1px solid {c['surface2']};
}}

/* ── Sidebar (fond distinct du contenu) ─────────────── */
QFrame#sidebar {{
    background-color: {c['surface']};
    color: {c['text']};
    border-right: 1px solid {c['border']};
}}

/* ── Header ─────────────────────────────────────────── */
QFrame#header {{
    background-color: {c['surface']};
    color: {c['text']};
    border-bottom: 1px solid {c['border']};
}}

/* ── StatusBar ──────────────────────────────────────── */
QFrame#statusbar {{
    background-color: {c['surface']};
    color: {c['text']};
    border-top: 1px solid {c['border']};
}}

/* ── QStatusBar natif ───────────────────────────────── */
QStatusBar {{
    background-color: {c['surface']};
    color: {c['text']};
    border-top: 1px solid {c['border']};
}}

/* ── QMenuBar / QMenu ───────────────────────────────── */
QMenuBar {{
    background-color: {c['surface']};
    color: {c['text']};
    border-bottom: 1px solid {c['border']};
}}
QMenuBar::item:selected {{
    background-color: {c['surface2']};
    color: {c['text']};
}}
QMenu {{
    background-color: {menu_bg};
    color: {c['text']};
    border: 1px solid {c['border']};
}}
QMenu::item:selected {{
    background-color: {sel_bg};
    color: {sel_fg};
}}
QMenu::separator {{
    height: 1px;
    background: {c['border']};
    margin: 4px 0;
}}

/* ── QSplitter ──────────────────────────────────────── */
QSplitter::handle {{
    background-color: {c['border']};
}}

/* ── Cartes (mk_card) — fond + texte dynamiques ────── */
QFrame#card {{
    background-color: {c['card_bg']};
    color: {c['text']};
    border: 1px solid {c['surface2']};
    border-radius: {s.card_radius}px;
}}
QFrame#card QLabel {{
    background: transparent;
    color: {c['text']};
}}
QFrame#card_accent {{
    background-color: {c['card_bg']};
    color: {c['text']};
    border: 1px solid {c['accent']};
    border-radius: {s.card_radius}px;
}}
QFrame#card_accent QLabel {{
    background: transparent;
    color: {c['text']};
}}

/* ── Séparateur horizontal (mk_hline sans color) ───── */
QFrame#hline_separator {{
    background: {c['surface2']};
    border: none;
    max-height: 1px;
}}

/* ── Scroll pages (mk_scroll_page) ─────────────────── */
QWidget#scroll_page_outer, QWidget#scroll_page_inner {{
    background-color: {c['bg']};
    color: {c['text']};
}}

/* ── Root widget principal ──────────────────────────── */
QWidget#root_widget {{
    background-color: {c['bg']};
    color: {c['text']};
}}

/* ── Stack principal ────────────────────────────────── */
QStackedWidget#main_stack {{
    background-color: {c['bg']};
    color: {c['text']};
}}
QStackedWidget#main_stack > QWidget {{
    background-color: {c['bg']};
    color: {c['text']};
}}

/* ── Overrides modernes — séparateurs, surfaces, cartes ── */
QFrame#hline_separator {{
    background: {c['border']};
    max-height: 1px;
    border: none;
}}

/* Sidebar — surface blanche avec séparateur fin */
QFrame#sidebar {{
    background-color: {c['surface']};
    border-right: 1px solid {c['border']};
}}

/* Header — surface blanche avec séparateur */
QFrame#header {{
    background-color: {c['surface']};
    border-bottom: 1.5px solid {c['border']};
}}

/* Statusbar */
QFrame#statusbar {{
    background-color: {c['surface']};
    border-top: 1px solid {c['border']};
}}

/* Cartes — fond blanc, bordure fine, radius moderne */
QFrame#card {{
    background-color: {c['card_bg']};
    border: 1px solid {c['border']};
    border-radius: {s.card_radius}px;
    color: {c['text']};
}}
QFrame#card QLabel {{
    background: transparent;
    color: {c['text']};
    border: none;
}}
QFrame#card_accent {{
    background-color: {c['card_bg']};
    border: 2px solid {c['accent']};
    border-radius: {s.card_radius}px;
    color: {c['text']};
}}
QFrame#card_accent QLabel {{
    background: transparent;
    color: {c['text']};
    border: none;
}}

/* Settings block */
QFrame#settings_block {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: {s.card_radius}px;
}}

/* Scrollbar fine et moderne */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    border-radius: 3px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {c['border']};
    border-radius: 3px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {c['accent']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 6px;
    border-radius: 3px;
}}
QScrollBar::handle:horizontal {{
    background: {c['border']};
    border-radius: 3px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {c['accent']};
}}

/* Progress bars — override moderne (supprime la règle dupliquée) */
QProgressBar {{
    background-color: {'#D0DDD0' if s.is_light else c['surface2']};
    border: {'1.5px solid ' + c['border'] if s.is_light else 'none'};
    border-radius: 6px;
    text-align: center;
    color: {c['text']};
    min-height: 13px;
    font-size: {fs - 2}px;
    font-weight: bold;
}}
QProgressBar::chunk {{
    background-color: {c['accent']};
    border-radius: 6px;
}}

/* QToolTip — voir règle principale ci-dessus */

/* Tabs modernes */
QTabWidget::pane {{
    border: 1px solid {c['border']};
    background: {c['surface']};
    border-radius: {s.card_radius}px;
}}
QTabBar::tab {{
    background: {c['surface2']};
    color: {c['text2']};
    border: 1px solid {c['border']};
    padding: 8px 18px;
    border-radius: 6px 6px 0 0;
    margin-right: 2px;
    font-size: {fs - 1}px;
}}
QTabBar::tab:selected {{
    background: {c['surface']};
    color: {c['accent']};
    border-bottom: 2px solid {c['accent']};
    font-weight: bold;
}}
QTabBar::tab:hover {{
    background: {c['card_bg']};
    color: {c['text']};
}}

/* GroupBox moderne */
QGroupBox {{
    background-color: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: {s.card_radius}px;
    margin-top: 14px;
    font-weight: bold;
    font-size: {fs}px;
    padding: 10px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 2px 10px;
    color: {c['accent']};
    background-color: {c['bg']};
    border-radius: 4px;
}}
"""


# ══════════════════════════════════════════════════════════════════════════════
#  Rétrocompatibilité : helper is_dark_theme()
# ══════════════════════════════════════════════════════════════════════════════

def is_dark_theme(settings: AppSettings = None) -> bool:
    """Retourne True si le thème actif est sombre."""
    s = settings or APP_SETTINGS
    return not s.is_light


def get_theme_display_name(settings: AppSettings = None) -> str:
    """Retourne le nom d'affichage du thème actif (pour l'UI)."""
    s = settings or APP_SETTINGS
    if s.is_light:
        return "☀️ Clair" if (s.language == "fr") else "☀️ Light"
    return "🌙 Sombre" if (s.language == "fr") else "🌙 Dark"