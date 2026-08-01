"""
chatbot_widget.py — Widget PyQt5 du Chatbot agronomique AgroCam IA v5.4
========================================================================
refresh_style() dynamique : toutes les couleurs mises a jour SANS perdre l historique.
"""
from __future__ import annotations
import os
from datetime import datetime
from typing import Optional

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QScrollArea, QFrame, QSizePolicy, QFileDialog,
    QApplication,
)
from PyQt5.QtCore  import Qt, QThread, pyqtSignal, QTimer, QSize
from PyQt5.QtGui   import QFont, QKeyEvent, QPalette, QColor

from styles   import APP_SETTINGS as S_OBJ, build_stylesheet
from i18n     import I18n

def _S():  return S_OBJ
def _C():  return S_OBJ.colors

class _ChatWorker(QThread):
    answer  = pyqtSignal(str)
    error   = pyqtSignal(str)
    def __init__(self, chatbot, question: str):
        super().__init__()
        self._bot = chatbot
        self._q   = question
    def run(self):
        try:
            self.answer.emit(self._bot.ask(self._q))
        except Exception as e:
            self.error.emit(str(e))


def _render_md(text: str, fg: str, fs: int) -> str:
    """Rendu markdown minimal -> HTML pour QLabel RichText."""
    import html as _html, re
    safe = _html.escape(text)
    safe = re.sub(r"\*\*(.+?)\*\*",  lambda m: f"<b>{m.group(1)}</b>",       safe)
    safe = re.sub(r"\*(.+?)\*",         lambda m: f"<i>{m.group(1)}</i>",       safe)
    safe = re.sub(r"^## (.+)$",           lambda m: f"<h3>{m.group(1)}</h3>",     safe, flags=re.M)
    safe = re.sub(r"^# (.+)$",            lambda m: f"<h2>{m.group(1)}</h2>",     safe, flags=re.M)
    safe = re.sub(r"^[•\-] (.+)$",       lambda m: f"&nbsp;&nbsp;• {m.group(1)}", safe, flags=re.M)
    safe = safe.replace("\n", "<br>").replace("---", "<hr>")
    return f'<span style="color:{fg};font-size:{fs}px;">{safe}</span>'


def _re_replace(text, pattern, repl, flags=0):
    import re
    return re.sub(pattern, repl, text, flags=flags)


class _MsgBubble(QFrame):
    """Bulle de message — apply_theme() met a jour les couleurs sans changer le texte."""

    def __init__(self, text: str, is_user: bool, ts: str = "", parent=None):
        super().__init__(parent)
        self._is_user  = is_user
        self._raw_text = text
        c = _C(); s = _S()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._outer = QHBoxLayout(self)
        self._outer.setContentsMargins(0, 2, 0, 2); self._outer.setSpacing(0)
        self._bubble = QFrame()
        self._bubble.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        b_lay = QVBoxLayout(self._bubble)
        b_lay.setContentsMargins(12, 8, 12, 8); b_lay.setSpacing(3)
        bg, txt, bdr = self._colors(c)
        if is_user:
            self._outer.addStretch(1)
        self._bubble.setStyleSheet(
            f"QFrame{{background:{bg};border:1px solid {bdr};border-radius:{s.card_radius}px;}}"
        )
        self._lbl = QLabel(_render_md(text, txt, s.font_size_body))
        self._lbl.setTextFormat(Qt.RichText)
        self._lbl.setWordWrap(True)
        self._lbl.setFont(QFont(s.font_family, s.font_size_body))
        self._lbl.setStyleSheet(f"QLabel{{background:transparent;color:{txt};border:none;}}")
        self._lbl.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self._lbl.setMaximumWidth(560)
        b_lay.addWidget(self._lbl)
        self._lbl_ts = None
        if ts:
            self._lbl_ts = QLabel(ts)
            self._lbl_ts.setFont(QFont(s.font_family, max(9, s.font_size_body - 4)))
            self._lbl_ts.setStyleSheet(
                f"QLabel{{background:transparent;color:{c['text2']};border:none;}}"
            )
            self._lbl_ts.setAlignment(Qt.AlignRight if is_user else Qt.AlignLeft)
            b_lay.addWidget(self._lbl_ts)
        self._outer.addWidget(self._bubble)
        if not is_user:
            self._outer.addStretch(1)

    def _colors(self, c):
        if self._is_user:
            return c["btn_primary"], c["btn_text"], c["btn_hover"]
        return c["surface2"], c["text"], c["accent"]

    def apply_theme(self):
        """Met a jour les couleurs selon le theme courant — texte PRESERVE."""
        c = _C(); s = _S()
        bg, txt, bdr = self._colors(c)
        self._bubble.setStyleSheet(
            f"QFrame{{background:{bg};border:1px solid {bdr};border-radius:{s.card_radius}px;}}"
        )
        self._lbl.setText(_render_md(self._raw_text, txt, s.font_size_body))
        self._lbl.setStyleSheet(f"QLabel{{background:transparent;color:{txt};border:none;}}")
        if self._lbl_ts:
            self._lbl_ts.setStyleSheet(
                f"QLabel{{background:transparent;color:{c['text2']};border:none;}}"
            )


class ChatbotWidget(QWidget):
    """Widget chatbot complet — refresh_style() met a jour tout sans perdre l historique."""

    def __init__(self, chatbot, parent=None):
        super().__init__(parent)
        self._bot       = chatbot
        self._worker: Optional[_ChatWorker] = None
        self._dots      = 0
        self._dot_timer = QTimer(self)
        self._dot_timer.timeout.connect(self._animate_dots)
        self._build_ui()

    def _build_ui(self):
        c = _C(); s = _S(); lang = I18n.get_language()
        self.setAutoFillBackground(True)
        self._set_palette(c)
        main_lay = QVBoxLayout(self)
        main_lay.setContentsMargins(16, 16, 16, 12); main_lay.setSpacing(10)
        # En-tete
        hdr = QHBoxLayout()
        icon_lbl = QLabel("🤖")
        icon_lbl.setFont(QFont(s.font_family, s.font_size_title + 8))
        icon_lbl.setStyleSheet("QLabel{background:transparent;border:none;}")
        hdr.addWidget(icon_lbl)
        title_lay = QVBoxLayout(); title_lay.setSpacing(0)
        self._hdr_t1 = QLabel("AgroBot")
        self._hdr_t1.setFont(QFont(s.font_family, s.font_size_title + 2, QFont.Bold))
        self._hdr_t1.setStyleSheet(
            f"QLabel{{background:transparent;border:none;color:{c['accent']};}}"
        )
        title_lay.addWidget(self._hdr_t1)
        subtitle = ("Expert agronomist — ask anything about your analysis"
                    if lang == "en" else
                    "Agronome expert — posez vos questions sur votre analyse")
        self._hdr_t2 = QLabel(subtitle)
        self._hdr_t2.setFont(QFont(s.font_family, s.font_size_body - 2))
        self._hdr_t2.setStyleSheet(
            f"QLabel{{background:transparent;border:none;color:{c['text2']};}}"
        )
        title_lay.addWidget(self._hdr_t2)
        hdr.addLayout(title_lay, 1)
        self._lbl_mode = QLabel("")
        self._lbl_mode.setFont(QFont(s.font_family, s.font_size_body - 2))
        self._lbl_mode.setStyleSheet("QLabel{background:transparent;border:none;}")
        hdr.addWidget(self._lbl_mode)
        btn_clear = QPushButton("🗑️"); btn_clear.setFixedSize(34, 34)
        btn_clear.setToolTip("Effacer l'historique" if lang == "fr" else "Clear history")
        btn_clear.setObjectName("btn_secondary"); btn_clear.clicked.connect(self._clear_chat)
        hdr.addWidget(btn_clear)
        btn_exp = QPushButton("💾"); btn_exp.setFixedSize(34, 34)
        btn_exp.setToolTip("Exporter la conversation" if lang == "fr" else "Export conversation")
        btn_exp.setObjectName("btn_secondary"); btn_exp.clicked.connect(self._export_chat)
        hdr.addWidget(btn_exp)
        main_lay.addLayout(hdr)
        # Zone messages
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True); self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._apply_scroll_style(c, s)
        self._msg_container = QWidget()
        self._msg_container.setStyleSheet(
            f"QWidget{{background:{c['bg']};color:{c['text']};}}"
        )
        self._msg_lay = QVBoxLayout(self._msg_container)
        self._msg_lay.setContentsMargins(12, 12, 12, 12); self._msg_lay.setSpacing(6)
        self._msg_lay.addStretch()
        self._scroll.setWidget(self._msg_container)
        main_lay.addWidget(self._scroll, 1)
        # Chargement
        self._lbl_loading = QLabel("")
        self._lbl_loading.setFont(QFont(s.font_family, s.font_size_body - 1))
        self._lbl_loading.setStyleSheet(
            f"QLabel{{background:transparent;border:none;color:{c['info']};}}"
        )
        self._lbl_loading.setVisible(False)
        main_lay.addWidget(self._lbl_loading)
        # Suggestions
        self._sug_scroll = QScrollArea(); self._sug_scroll.setFrameShape(QFrame.NoFrame)
        self._sug_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._sug_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._sug_scroll.setWidgetResizable(True); self._sug_scroll.setFixedHeight(44)
        self._apply_sug_style(c)
        self._sug_inner = QWidget()
        self._sug_inner.setStyleSheet("QWidget{background:transparent;}")
        self._suggestions_lay = QHBoxLayout(self._sug_inner)
        self._suggestions_lay.setContentsMargins(0,0,0,0); self._suggestions_lay.setSpacing(6)
        self._sug_scroll.setWidget(self._sug_inner)
        main_lay.addWidget(self._sug_scroll)
        self._rebuild_suggestions()
        # Saisie
        input_row = QHBoxLayout(); input_row.setSpacing(8)
        self._input = _ChatInput(self)
        self._input.setPlaceholderText(
            "Type your question..." if lang == "en" else "Posez votre question agronomique..."
        )
        self._input.setFont(QFont(s.font_family, s.font_size_body))
        self._input.setMinimumHeight(40)
        self._apply_input_style(c, s)
        self._input.returnPressed.connect(self._send)
        input_row.addWidget(self._input, 1)
        self._btn_send = QPushButton("▶" if lang == "en" else "Envoyer ▶")
        self._btn_send.setMinimumHeight(40)
        self._btn_send.setFont(QFont(s.font_family, s.font_size_body, QFont.Bold))
        self._apply_btn_style(c, s)
        self._btn_send.clicked.connect(self._send)
        input_row.addWidget(self._btn_send)
        main_lay.addLayout(input_row)
        self._add_welcome()
        self._refresh_mode_indicator()

    # ── Helpers style ────────────────────────────────────────────────────
    def _set_palette(self, c):
        pal = self.palette()
        pal.setColor(QPalette.Window,     QColor(c["bg"]))
        pal.setColor(QPalette.WindowText, QColor(c["text"]))
        pal.setColor(QPalette.Base,       QColor(c["bg"]))
        pal.setColor(QPalette.Text,       QColor(c["text"]))
        self.setPalette(pal)

    def _apply_scroll_style(self, c, s):
        self._scroll.setStyleSheet(
            f"QScrollArea{{background:{c['bg']};border:1px solid {c['surface2']};"
            f"border-radius:{s.card_radius}px;}}"
            f"QScrollArea>QWidget>QWidget{{background:{c['bg']};color:{c['text']};}}"
        )

    def _apply_sug_style(self, c):
        self._sug_scroll.setStyleSheet(
            f"QScrollArea{{background:transparent;border:none;}}"
            f"QScrollBar:horizontal{{height:5px;background:{c['surface2']};border-radius:2px;}}"
            f"QScrollBar::handle:horizontal{{background:{c['accent']};border-radius:2px;}}"
        )

    def _apply_input_style(self, c, s):
        self._input.setStyleSheet(
            f"QLineEdit{{background:{c['surface']};color:{c['text']};"
            f"border:1px solid {c['accent']};border-radius:{s.btn_radius}px;"
            f"padding:6px 12px;font-size:{s.font_size_body}px;}}"
            f"QLineEdit:focus{{border:2px solid {c['highlight']};}}"
        )

    def _apply_btn_style(self, c, s):
        self._btn_send.setStyleSheet(
            f"QPushButton{{background:{c['accent']};color:white;"
            f"border-radius:{s.btn_radius}px;padding:6px 18px;border:none;font-weight:bold;}}"
            f"QPushButton:hover{{background:{c['highlight']};}}"
            f"QPushButton:disabled{{background:{c['surface2']};color:{c['text2']};}}"
        )

    def _add_welcome(self):
        lang = I18n.get_language()
        if lang == "en":
            msg = ("👋 **Welcome to AgroBot!**\n\nI'm your post-analysis agronomic assistant. "
                   "I can answer questions about diseases, treatments, fertilization, "
                   "irrigation, pests, and soil management.\n\n"
                   "Click a suggestion below or type your question.")
        else:
            msg = ("👋 **Bienvenue dans AgroBot !**\n\nJe suis votre assistant agronomique "
                   "post-analyse. Je peux repondre a vos questions sur les maladies, traitements, "
                   "fertilisation, irrigation, ravageurs et gestion du sol.\n\n"
                   "Cliquez sur une suggestion ci-dessous ou tapez votre question.")
        self._append_msg(msg, is_user=False)

    def update_context(self, analysis: dict):
        self._bot.set_analysis_context(analysis)
        self._rebuild_suggestions(); self._refresh_mode_indicator()
        lang = I18n.get_language(); ctx = self._bot.context
        disease = ctx.get("disease", ""); culture = ctx.get("culture", "")
        if disease and disease.lower() not in ("healthy", "sain", ""):
            notif = (f"✅ **Analysis loaded** — {culture}, disease: **{disease}** (severity: {ctx.get('severity','')}). Ready!"
                     if lang == "en" else
                     f"✅ **Analyse chargee** — {culture}, maladie : **{disease}** (severite : {ctx.get('severity','')}). Pret !")
        else:
            notif = (f"✅ **Analysis loaded** — {culture}. Plant appears healthy."
                     if lang == "en" else
                     f"✅ **Analyse chargee** — {culture}. Plante apparemment saine.")
        self._append_msg(notif, is_user=False)

    def _refresh_mode_indicator(self):
        c = _C()
        try:
            if self._bot._ai and self._bot._ai.is_available():
                txt = f"🟢 {self._bot._ai.get_provider().upper()}"; col = c["success"]
            else:
                txt = "🟡 Offline"; col = c["warning"]
        except Exception:
            txt = "⚪"; col = c["text2"]
        self._lbl_mode.setText(txt)
        self._lbl_mode.setStyleSheet(
            f"QLabel{{background:transparent;border:none;color:{col};font-weight:bold;}}"
        )

    def _rebuild_suggestions(self):
        while self._suggestions_lay.count():
            item = self._suggestions_lay.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        c = _C(); s = _S()
        for sug in self._bot.get_quick_suggestions()[:6]:
            chip = QPushButton(sug)
            chip.setFont(QFont(s.font_family, max(10, s.font_size_body - 3)))
            chip.setStyleSheet(
                f"QPushButton{{background:{c['surface2']};color:{c['text']};"
                f"border:1px solid {c['border']};border-radius:12px;padding:4px 12px;}}"
                f"QPushButton:hover{{background:{c['accent']};color:white;border-color:{c['accent']};}}"
            )
            chip.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            chip.setFixedHeight(32)
            chip.clicked.connect(lambda _, q=sug: self._ask_suggestion(q))
            self._suggestions_lay.addWidget(chip)
        sp = QWidget(); sp.setFixedWidth(8); self._suggestions_lay.addWidget(sp)

    def _ask_suggestion(self, q): self._input.setText(q); self._send()

    def _send(self):
        q = self._input.text().strip()
        if not q or (self._worker and self._worker.isRunning()): return
        self._input.clear(); self._append_msg(q, is_user=True); self._set_loading(True)
        self._worker = _ChatWorker(self._bot, q)
        self._worker.answer.connect(self._on_answer)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_answer(self, resp): self._set_loading(False); self._append_msg(resp, is_user=False)
    def _on_error(self, err):
        self._set_loading(False)
        lang = I18n.get_language()
        self._append_msg(f"⚠️ Error: {err}" if lang=="en" else f"⚠️ Erreur : {err}", is_user=False)

    def _append_msg(self, text: str, is_user: bool):
        ts = datetime.now().strftime("%H:%M")
        bubble = _MsgBubble(text, is_user=is_user, ts=ts, parent=self._msg_container)
        self._msg_lay.insertWidget(self._msg_lay.count() - 1, bubble)
        QTimer.singleShot(50, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        sb = self._scroll.verticalScrollBar(); sb.setValue(sb.maximum())

    def _set_loading(self, loading: bool):
        self._btn_send.setEnabled(not loading)
        if loading:
            self._lbl_loading.setVisible(True); self._dots = 0; self._dot_timer.start(500)
        else:
            self._dot_timer.stop(); self._lbl_loading.setVisible(False)

    def _animate_dots(self):
        self._dots = (self._dots + 1) % 4
        lang = I18n.get_language()
        self._lbl_loading.setText(
            f"🤖 Thinking{'.' * self._dots}" if lang=="en" else f"🤖 Reflexion{'.' * self._dots}"
        )

    def _clear_chat(self):
        while self._msg_lay.count() > 1:
            item = self._msg_lay.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        self._bot.clear_history(); self._add_welcome()

    def _export_chat(self):
        lang = I18n.get_language()
        fname, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter la conversation" if lang=="fr" else "Export conversation",
            f"agrobot_chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "JSON (*.json)"
        )
        if fname:
            ok = self._bot.export_history(fname)
            from PyQt5.QtWidgets import QMessageBox
            if ok: QMessageBox.information(self, "✅", f"{'Conversation exportee' if lang=='fr' else 'Conversation exported'}:\n{fname}")
            else:  QMessageBox.warning(self, "⚠️", "Echec export." if lang=="fr" else "Export failed.")

    # ══════════════════════════════════════════════════════════════════════
    #  refresh_style — CŒUR DU THEME DYNAMIQUE
    # ══════════════════════════════════════════════════════════════════════

    def refresh_style(self):
        """Met a jour toutes les couleurs selon le theme actif.
        Chaque widget est mis a jour individuellement. L historique est preserve."""
        try:
            c = _C(); s = _S()

            # 1. QSS global cascade
            self.setStyleSheet(build_stylesheet())

            # 2. Palette Qt du widget racine (fond + texte systeme)
            self._set_palette(c)

            # 3. En-tete
            if hasattr(self, '_hdr_t1') and self._hdr_t1:
                self._hdr_t1.setStyleSheet(
                    f"QLabel{{background:transparent;border:none;color:{c['accent']};}}"
                )
            if hasattr(self, '_hdr_t2') and self._hdr_t2:
                self._hdr_t2.setStyleSheet(
                    f"QLabel{{background:transparent;border:none;color:{c['text2']};}}"
                )

            # 4. ScrollArea + conteneur messages
            if hasattr(self, '_scroll') and self._scroll:
                self._apply_scroll_style(c, s)
            if hasattr(self, '_msg_container') and self._msg_container:
                self._msg_container.setStyleSheet(
                    f"QWidget{{background:{c['bg']};color:{c['text']};}}"
                )

            # 5. TOUTES les bulles — apply_theme() met a jour couleurs + re-render texte
            if hasattr(self, '_msg_lay') and self._msg_lay:
                for i in range(self._msg_lay.count()):
                    item = self._msg_lay.itemAt(i)
                    if item and item.widget() and isinstance(item.widget(), _MsgBubble):
                        item.widget().apply_theme()

            # 6. Indicateur chargement
            if hasattr(self, '_lbl_loading') and self._lbl_loading:
                self._lbl_loading.setStyleSheet(
                    f"QLabel{{background:transparent;border:none;color:{c['info']};}}"
                )

            # 7. Scroll + chips suggestions
            if hasattr(self, '_sug_scroll') and self._sug_scroll:
                self._apply_sug_style(c)
            self._rebuild_suggestions()

            # 8. Champ saisie + bouton envoyer
            if hasattr(self, '_input') and self._input:
                self._apply_input_style(c, s)
            if hasattr(self, '_btn_send') and self._btn_send:
                self._apply_btn_style(c, s)

            # 9. Indicateur mode
            self._refresh_mode_indicator()

        except Exception:
            pass


class _ChatInput(QLineEdit):
    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.returnPressed.emit()
        else:
            super().keyPressEvent(event)
