import os
import sys
import tempfile
from PyQt5.QtWidgets import (
    QApplication,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QWidget,
    QHBoxLayout,
    QLabel,
    QFrame,
    QProxyStyle,
    QStyle,
    QStyleFactory,
    QComboBox,
    QStyledItemDelegate,
)
from PyQt5.QtGui import (
    QColor,
    QPalette,
    QFont,
    QFontDatabase,
    QPixmap,
    QPainter,
    QPen,
    QPainterPath,
)
from PyQt5.QtCore import Qt, QEvent
from model.enums import PrioritaTicket, StatoLuogo, StatoTicket

# Stato corrente del tema
_tema_scuro_attivo = False
_nome_font_inter = "Inter"
_font_caricato = False
_icone_cache = {}

# Palette tabelle: (sfondo_riga_pari, sfondo_riga_dispari, colore_testo, bordo_legenda)
# Righe pari (0, 2, 4...) = colori ufficiali; righe dispari (1, 3, 5...) = variante più scura calibrata per zebra striping
_PALETTE_LIGHT = {
    "urgente":    ("#f8d7da", "#edb7bd", "#111111", "#c97a82"),
    "alta":       ("#fff3cd", "#f3d884", "#111111", "#cfb563"),
    "normale":    ("#d4edda", "#add9b8", "#111111", "#78b888"),
    "sospeso":    ("#e2d9f3", "#ccbde8", "#111111", "#9c84c9"),
    "completato": ("#e2e3e5", "#c9ccd1", "#3d434a", "#999da0"),
    "libero":     ("#d4edda", "#add9b8", "#111111", "#78b888"),
    "occupato":   ("#f8d7da", "#edb7bd", "#111111", "#c97a82"),
    "lavori":     ("#fff3cd", "#f3d884", "#111111", "#cfb563"),
    "neutro":     ("#ffffff", "#e5e9f0", "#111111", "#9ca4b0"),
}

_PALETTE_DARK = {
    "urgente":    ("#6e2028", "#56171e", "#ffffff", "#a53844"),
    "alta":       ("#664d03", "#4d3902", "#ffffff", "#997404"),
    "normale":    ("#1b4d2e", "#123921", "#ffffff", "#2b7a48"),
    "sospeso":    ("#3b2854", "#2b1c3f", "#ffffff", "#664691"),
    "completato": ("#2d2d30", "#222226", "#b0b0b0", "#666666"),
    "libero":     ("#1b4d2e", "#123921", "#ffffff", "#2b7a48"),
    "occupato":   ("#6e2028", "#56171e", "#ffffff", "#a53844"),
    "lavori":     ("#664d03", "#4d3902", "#ffffff", "#997404"),
    "neutro":     ("#28282d", "#1e1e22", "#ffffff", "#5a5a63"),
}


class _AppProxyStyle(QProxyStyle):
    """
    Stile basato su Fusion che:
    1. Rimuove il rettangolo di focus blu disegnato dentro pulsanti e tab.
    2. Disattiva il popup menu legacy sui QComboBox (usa la tendina moderna sotto al campo).
    3. Applica QStyledItemDelegate ai QComboBox così il QSS sugli elementi della tendina funziona su Qt5.
    """

    def drawPrimitive(self, element, option, painter, widget=None):
        if element == QStyle.PE_FrameFocusRect:
            return
        super().drawPrimitive(element, option, painter, widget)

    def styleHint(self, hint, option=None, widget=None, returnData=None):
        if hint == QStyle.SH_ComboBox_Popup:
            return 0
        return super().styleHint(hint, option, widget, returnData)

    def polish(self, arg):
        risultato = super().polish(arg)
        if isinstance(arg, QComboBox):
            if not isinstance(arg.itemDelegate(), QStyledItemDelegate):
                arg.setItemDelegate(QStyledItemDelegate(arg))
        return risultato


def _ottieni_icona_vettoriale(tipo, nome_file, colore_hex):
    """Genera una piccola icona PNG 24x24 antialiased nella cartella temporanea di sistema."""
    chiave = (tipo, nome_file, colore_hex)
    percorso_cache = _icone_cache.get(chiave)
    if percorso_cache and os.path.exists(percorso_cache):
        return percorso_cache.replace("\\", "/")

    cartella = os.path.join(tempfile.gettempdir(), "numanablu_ui_icons")
    os.makedirs(cartella, exist_ok=True)
    percorso = os.path.join(cartella, nome_file)

    pixmap = QPixmap(24, 24)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)

    path = QPainterPath()
    if tipo == "arrow":
        pen = QPen(QColor(colore_hex), 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        path.moveTo(5.5, 9.0)
        path.lineTo(12.0, 15.5)
        path.lineTo(18.5, 9.0)
    else:
        pen = QPen(QColor(colore_hex), 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        path.moveTo(5.0, 12.5)
        path.lineTo(10.0, 17.5)
        path.lineTo(19.0, 6.5)

    painter.setPen(pen)
    painter.drawPath(path)
    painter.end()

    pixmap.save(percorso, "PNG")
    _icone_cache[chiave] = percorso
    return percorso.replace("\\", "/")


def rileva_tema_scuro_sistema():
    """
    Rileva automaticamente se il sistema operativo (Windows, macOS o Linux)
    è impostato in Dark Mode all'avvio dell'applicazione.
    """
    if sys.platform.startswith("win"):
        try:
            import winreg
            chiave = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            valore, _ = winreg.QueryValueEx(chiave, "AppsUseLightTheme")
            winreg.CloseKey(chiave)
            return valore == 0
        except Exception:
            pass

    app = QApplication.instance()
    if app is not None:
        colore_finestra = app.palette().color(QPalette.Window)
        return colore_finestra.lightness() < 128

    return False


class BarraLegenda(QWidget):
    """
    Barra legenda sobria con quadratini colorati (14x14px) che riproducono
    esattamente i colori ufficiali delle righe della tabella nel tema attivo.
    """

    def __init__(self, tipo="ticket", testo_destra="(Doppio click su una riga per i dettagli)", parent=None):
        super().__init__(parent)
        self.tipo = tipo
        self.quadratini = []

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 2, 0, 4)
        layout.setSpacing(6)

        lbl_titolo = QLabel("Legenda:")
        lbl_titolo.setStyleSheet("font-weight: bold; font-size: 12px; margin-right: 4px;")
        layout.addWidget(lbl_titolo)

        if self.tipo == "ticket":
            voci = [
                ("Urgente", "urgente"),
                ("Alta", "alta"),
                ("Normale", "normale"),
                ("Sospeso", "sospeso"),
                ("Completato", "completato"),
            ]
        else:
            voci = [
                ("Libero", "libero"),
                ("Occupato", "occupato"),
                ("In Pulizia / Manutenzione", "lavori"),
            ]

        for etichetta, chiave in voci:
            box = QFrame()
            box.setFixedSize(14, 14)
            layout.addWidget(box)
            self.quadratini.append((box, chiave))

            lbl_testo = QLabel(etichetta)
            lbl_testo.setStyleSheet("font-size: 12px; margin-right: 12px;")
            layout.addWidget(lbl_testo)

        layout.addStretch()

        if testo_destra:
            lbl_info = QLabel(testo_destra)
            lbl_info.setStyleSheet("font-size: 12px;")
            layout.addWidget(lbl_info)

        self.setLayout(layout)
        self.aggiorna_colori()

    def changeEvent(self, event):
        if event.type() in (QEvent.PaletteChange, QEvent.StyleChange):
            self.aggiorna_colori()
        super().changeEvent(event)

    def aggiorna_colori(self):
        palette = _PALETTE_DARK if _tema_scuro_attivo else _PALETTE_LIGHT
        for box, chiave in self.quadratini:
            bg, _, _, bordo = palette[chiave]
            box.setStyleSheet(
                f"background-color: {bg}; border: 1px solid {bordo}; border-radius: 2px;"
            )


class TabellaDeselezionabile(QTableWidget):
    """
    Tabella che:
    1. Deseleziona la riga se si clicca in un punto vuoto.
    2. Permette il ridimensionamento manuale delle colonne o col doppio click
       sul bordo dell'intestazione (come su Excel).
    3. Mantiene l'intestazione verticale (numeri riga) allineata al pixel con le righe.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setShowGrid(True)
        self.setAlternatingRowColors(False)

        h_header = self.horizontalHeader()
        h_header.setSectionResizeMode(QHeaderView.Interactive)
        h_header.setStretchLastSection(True)
        h_header.setMinimumSectionSize(90)
        h_header.setDefaultAlignment(Qt.AlignCenter)
        h_header.setHighlightSections(False)

        v_header = self.verticalHeader()
        v_header.setDefaultSectionSize(34)
        v_header.setSectionResizeMode(QHeaderView.Fixed)
        v_header.setDefaultAlignment(Qt.AlignCenter)
        v_header.setMinimumWidth(36)
        v_header.setHighlightSections(False)

    def mousePressEvent(self, event):
        indice = self.indexAt(event.pos())
        if not indice.isValid():
            self.clearSelection()
            self.setCurrentItem(None)
        super().mousePressEvent(event)

    def adatta_colonne(self):
        """Adatta inizialmente la larghezza delle colonne al contenuto lasciando spazio."""
        self.resizeColumnsToContents()
        for col in range(self.columnCount() - 1):
            larghezza = self.columnWidth(col)
            if larghezza < 120:
                self.setColumnWidth(col, 120)
            elif larghezza > 300:
                self.setColumnWidth(col, 300)


def is_tema_scuro():
    """Restituisce True se è attivo il Tema Scuro, False se è attivo il Tema Chiaro."""
    return _tema_scuro_attivo


def crea_cella(testo, centrato=True):
    """Crea una cella con tooltip automatico."""
    item = QTableWidgetItem(testo)
    item.setToolTip(testo)
    if centrato:
        item.setTextAlignment(Qt.AlignCenter)
    else:
        item.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
    return item


def _applica_stile_cella(item, chiave, riga=0):
    """Applica lo sfondo (alternando pari/dispari) e il colore testo dalla palette del tema attivo."""
    palette = _PALETTE_DARK if _tema_scuro_attivo else _PALETTE_LIGHT
    sfondo_pari, sfondo_dispari, colore_testo, _ = palette[chiave]
    sfondo = sfondo_dispari if (riga % 2 == 1) else sfondo_pari
    item.setBackground(QColor(sfondo))
    item.setForeground(QColor(colore_testo))


def applica_colore_priorita(item, priorita, stato=None, riga=0):
    """
    RNF-1.2: Applica colore di sfondo (con alternanza zebra pari/dispari) e testo:
    - COMPLETATO -> Grigio neutro
    - SOSPESO    -> Viola
    - Attivi     -> Rosso (URGENTE), Giallo (ALTA), Verde (NORMALE)
    """
    if stato == StatoTicket.COMPLETATO:
        chiave = "completato"
    elif stato == StatoTicket.SOSPESO:
        chiave = "sospeso"
    elif priorita == PrioritaTicket.URGENTE:
        chiave = "urgente"
    elif priorita == PrioritaTicket.ALTA:
        chiave = "alta"
    else:
        chiave = "normale"
    _applica_stile_cella(item, chiave, riga)


def applica_colore_stato_luogo(item, stato, riga=0):
    """RNF-1.2: Applica colore di sfondo (con alternanza zebra pari/dispari) e testo in base allo stato del luogo."""
    if stato == StatoLuogo.OCCUPATO:
        chiave = "occupato"
    elif stato == StatoLuogo.LIBERO:
        chiave = "libero"
    else:
        chiave = "lavori"
    _applica_stile_cella(item, chiave, riga)


def applica_colore_neutro(item, riga=0):
    """Applica lo zebra striping neutro per tabelle non colorate (bianco/grigio chiaro in Light, grigi scuri in Dark)."""
    _applica_stile_cella(item, "neutro", riga)


def formatta_data(valore_data):
    """RNF-3.3: Formatta un oggetto datetime in stringa leggibile gg/mm/aaaa HH:MM."""
    if valore_data is None:
        return "-"
    return valore_data.strftime("%d/%m/%Y %H:%M")


def _carica_font_inter(app):
    """Carica i file .ttf/.otf dalla cartella 'fonts/' e rileva automaticamente il nome della famiglia."""
    global _font_caricato, _nome_font_inter
    if not _font_caricato:
        cartella_fonts = os.path.join(os.path.dirname(os.path.dirname(__file__)), "fonts")
        if os.path.isdir(cartella_fonts):
            for nome_file in os.listdir(cartella_fonts):
                if nome_file.lower().endswith((".ttf", ".otf")):
                    percorso = os.path.join(cartella_fonts, nome_file)
                    font_id = QFontDatabase.addApplicationFont(percorso)
                    if font_id != -1:
                        famiglie = QFontDatabase.applicationFontFamilies(font_id)
                        if famiglie:
                            _nome_font_inter = famiglie[0]
        _font_caricato = True

    font = QFont(_nome_font_inter, 10)
    font.setStyleStrategy(QFont.PreferAntialias)
    app.setFont(font)


def applica_tema(scuro):
    """Applica il Tema Chiaro (scuro=False) o il Tema Scuro (scuro=True)."""
    global _tema_scuro_attivo
    _tema_scuro_attivo = scuro

    app = QApplication.instance()
    if app is None:
        return

    app.setStyle(_AppProxyStyle(QStyleFactory.create("Fusion")))
    _carica_font_inter(app)
    font_stack = f'"{_nome_font_inter}", "Inter 18pt", "Inter", "-apple-system", "SF Pro Text", "Segoe UI", sans-serif'
    icona_check = _ottieni_icona_vettoriale("check", "check_white.png", "#ffffff")
    palette = QPalette()

    if scuro:
        icona_freccia = _ottieni_icona_vettoriale("arrow", "arrow_dark.png", "#d4d4dc")
        icona_freccia_dis = _ottieni_icona_vettoriale("arrow", "arrow_dark_dis.png", "#707078")

        palette.setColor(QPalette.Window, QColor("#252526"))
        palette.setColor(QPalette.WindowText, QColor("#ffffff"))
        palette.setColor(QPalette.Base, QColor("#1b1b1e"))
        palette.setColor(QPalette.AlternateBase, QColor("#28282d"))
        palette.setColor(QPalette.Text, QColor("#ffffff"))
        palette.setColor(QPalette.Button, QColor("#3c3c3c"))
        palette.setColor(QPalette.ButtonText, QColor("#ffffff"))
        palette.setColor(QPalette.BrightText, QColor("#ff4d4d"))
        palette.setColor(QPalette.Highlight, QColor("#0078d7"))
        palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        palette.setColor(QPalette.ToolTipBase, QColor("#252526"))
        palette.setColor(QPalette.ToolTipText, QColor("#ffffff"))

        app.setPalette(palette)
        stile = """
            QWidget {
                background-color: #252526;
                color: #ffffff;
                font-family: __FONT_FAMILY__;
                font-size: 13px;
            }
            QLineEdit, QTextEdit, QPlainTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #55555a;
                border-radius: 4px;
                padding: 4px 8px;
                outline: none;
            }
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
                border: 1px solid #0078d7;
            }
            QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {
                background-color: #2d2d30;
                color: #88888f;
                border: 1px solid #424247;
            }
            QComboBox, QDateTimeEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #55555a;
                border-radius: 4px;
                padding: 4px 28px 4px 8px;
                combobox-popup: 0;
                outline: none;
            }
            QComboBox:hover, QDateTimeEdit:hover {
                border: 1px solid #787882;
                background-color: #232327;
            }
            QComboBox:focus, QComboBox:on, QDateTimeEdit:focus {
                border: 1px solid #0078d7;
            }
            QComboBox:disabled, QDateTimeEdit:disabled {
                background-color: #2d2d30;
                color: #88888f;
                border: 1px solid #424247;
            }
            QComboBox::drop-down, QDateTimeEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
                background-color: transparent;
                border-top-right-radius: 4px;
                border-bottom-right-radius: 4px;
            }
            QComboBox::down-arrow, QDateTimeEdit::down-arrow {
                image: url("__ARROW__");
                width: 12px;
                height: 12px;
            }
            QComboBox::down-arrow:disabled, QDateTimeEdit::down-arrow:disabled {
                image: url("__ARROW_DISABLED__");
            }
            QComboBox QFrame {
                border: none;
                background-color: #1e1e22;
            }
            QComboBox QAbstractItemView {
                background-color: #1e1e22;
                color: #ffffff;
                border: 1px solid #55555a;
                padding: 3px;
                selection-background-color: #0078d7;
                selection-color: #ffffff;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                min-height: 28px;
                padding: 4px 10px;
                border-radius: 3px;
            }
            QComboBox QAbstractItemView::item:selected,
            QComboBox QAbstractItemView::item:hover {
                background-color: #0078d7;
                color: #ffffff;
            }
            QTableWidget {
                background-color: #1b1b1e;
                alternate-background-color: #28282d;
                color: #ffffff;
                border: 1px solid #55555a;
                gridline-color: #5a5a63;
                selection-background-color: #0078d7;
                selection-color: #ffffff;
                padding: 0px;
                outline: 0;
            }
            QHeaderView {
                background-color: #34343a;
                border: none;
            }
            QHeaderView::section:horizontal {
                background-color: #34343a;
                color: #ffffff;
                font-weight: bold;
                border: none;
                border-right: 1px solid #5a5a63;
                border-bottom: 1px solid #5a5a63;
                padding: 6px 8px;
            }
            QHeaderView::section:horizontal:last {
                border-right: none;
            }
            QHeaderView::section:vertical {
                background-color: #2e2e33;
                color: #d0d0d5;
                font-weight: bold;
                border: none;
                border-right: 1px solid #5a5a63;
                border-bottom: 1px solid #5a5a63;
                padding: 0px 6px;
            }
            QTableCornerButton::section {
                background-color: #34343a;
                border: none;
                border-right: 1px solid #5a5a63;
                border-bottom: 1px solid #5a5a63;
            }
            QCheckBox {
                color: #ffffff;
                spacing: 8px;
                font-weight: bold;
                outline: none;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                background-color: #1e1e1e;
                border: 2px solid #cccccc;
                border-radius: 3px;
            }
            QCheckBox::indicator:hover {
                border: 2px solid #ffffff;
            }
            QCheckBox::indicator:checked {
                background-color: #0078d7;
                border: 2px solid #0078d7;
                image: url("__CHECK__");
            }
            QPushButton {
                background-color: #3c3c3c;
                color: #ffffff;
                border: 1px solid #666666;
                border-radius: 4px;
                padding: 6px 12px;
                outline: none;
            }
            QPushButton:focus {
                outline: none;
            }
            QPushButton:hover {
                background-color: #505050;
            }
            QPushButton:pressed {
                background-color: #2f2f2f;
            }
            QPushButton:disabled {
                background-color: #2d2d30;
                color: #777777;
                border: 1px solid #444444;
            }
            QTabWidget {
                background-color: transparent;
            }
            QTabWidget::pane {
                border: none;
                border-top: 1px solid #4a4a50;
                background-color: transparent;
                top: -1px;
            }
            QTabWidget::tab-bar {
                subcontrol-position: top left;
                left: 0px;
            }
            QTabBar {
                background-color: transparent;
                font-family: __FONT_FAMILY__;
                font-size: 13px;
                font-weight: bold;
                qproperty-drawBase: 0;
                outline: none;
            }
            QTabBar::tab {
                background-color: transparent;
                color: #a0a0aa;
                border: none;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
                border-bottom: 3px solid transparent;
                padding: 9px 18px 7px 18px;
                margin-right: 4px;
                margin-bottom: 0px;
                outline: none;
            }
            QTabBar::tab:hover:!selected {
                background-color: #2f2f35;
                color: #ffffff;
                border-bottom: 2px solid transparent;
                margin-bottom: 1px;
            }
            QTabBar::tab:selected {
                background-color: #2e3239;
                color: #ffffff;
                border-bottom: 3px solid #0078d7;
                margin-bottom: 0px;
            }
        """
    else:
        icona_freccia = _ottieni_icona_vettoriale("arrow", "arrow_light.png", "#3d4450")
        icona_freccia_dis = _ottieni_icona_vettoriale("arrow", "arrow_light_dis.png", "#9aa2ad")

        palette.setColor(QPalette.Window, QColor("#f4f5f7"))
        palette.setColor(QPalette.WindowText, QColor("#111111"))
        palette.setColor(QPalette.Base, QColor("#ffffff"))
        palette.setColor(QPalette.AlternateBase, QColor("#e5e9f0"))
        palette.setColor(QPalette.Text, QColor("#111111"))
        palette.setColor(QPalette.Button, QColor("#e1e4e8"))
        palette.setColor(QPalette.ButtonText, QColor("#111111"))
        palette.setColor(QPalette.BrightText, QColor("#cc0000"))
        palette.setColor(QPalette.Highlight, QColor("#005fb8"))
        palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        palette.setColor(QPalette.ToolTipBase, QColor("#ffffff"))
        palette.setColor(QPalette.ToolTipText, QColor("#111111"))

        app.setPalette(palette)
        stile = """
            QWidget {
                background-color: #f4f5f7;
                color: #111111;
                font-family: __FONT_FAMILY__;
                font-size: 13px;
            }
            QLineEdit, QTextEdit, QPlainTextEdit {
                background-color: #ffffff;
                color: #111111;
                border: 1px solid #aeb6c2;
                border-radius: 4px;
                padding: 4px 8px;
                outline: none;
            }
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
                border: 1px solid #005fb8;
            }
            QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {
                background-color: #e6e9ef;
                color: #707882;
                border: 1px solid #c6ccd4;
            }
            QComboBox, QDateTimeEdit {
                background-color: #ffffff;
                color: #111111;
                border: 1px solid #aeb6c2;
                border-radius: 4px;
                padding: 4px 28px 4px 8px;
                combobox-popup: 0;
                outline: none;
            }
            QComboBox:hover, QDateTimeEdit:hover {
                border: 1px solid #7c8796;
                background-color: #fafbfc;
            }
            QComboBox:focus, QComboBox:on, QDateTimeEdit:focus {
                border: 1px solid #005fb8;
            }
            QComboBox:disabled, QDateTimeEdit:disabled {
                background-color: #e6e9ef;
                color: #707882;
                border: 1px solid #c6ccd4;
            }
            QComboBox::drop-down, QDateTimeEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border: none;
                background-color: transparent;
                border-top-right-radius: 4px;
                border-bottom-right-radius: 4px;
            }
            QComboBox::down-arrow, QDateTimeEdit::down-arrow {
                image: url("__ARROW__");
                width: 12px;
                height: 12px;
            }
            QComboBox::down-arrow:disabled, QDateTimeEdit::down-arrow:disabled {
                image: url("__ARROW_DISABLED__");
            }
            QComboBox QFrame {
                border: none;
                background-color: #ffffff;
            }
            QComboBox QAbstractItemView {
                background-color: #ffffff;
                color: #111111;
                border: 1px solid #9ca4b0;
                padding: 3px;
                selection-background-color: #005fb8;
                selection-color: #ffffff;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                min-height: 28px;
                padding: 4px 10px;
                border-radius: 3px;
            }
            QComboBox QAbstractItemView::item:selected,
            QComboBox QAbstractItemView::item:hover {
                background-color: #005fb8;
                color: #ffffff;
            }
            QTableWidget {
                background-color: #ffffff;
                alternate-background-color: #e5e9f0;
                color: #111111;
                border: 1px solid #9ca4b0;
                gridline-color: #9ca4b0;
                selection-background-color: #005fb8;
                selection-color: #ffffff;
                padding: 0px;
                outline: 0;
            }
            QHeaderView {
                background-color: #dce1e8;
                border: none;
            }
            QHeaderView::section:horizontal {
                background-color: #dce1e8;
                color: #111111;
                font-weight: bold;
                border: none;
                border-right: 1px solid #9ca4b0;
                border-bottom: 1px solid #9ca4b0;
                padding: 6px 8px;
            }
            QHeaderView::section:horizontal:last {
                border-right: none;
            }
            QHeaderView::section:vertical {
                background-color: #e3e7ee;
                color: #2b3038;
                font-weight: bold;
                border: none;
                border-right: 1px solid #9ca4b0;
                border-bottom: 1px solid #9ca4b0;
                padding: 0px 6px;
            }
            QTableCornerButton::section {
                background-color: #dce1e8;
                border: none;
                border-right: 1px solid #9ca4b0;
                border-bottom: 1px solid #9ca4b0;
            }
            QCheckBox {
                color: #111111;
                spacing: 8px;
                font-weight: bold;
                outline: none;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                background-color: #ffffff;
                border: 2px solid #495057;
                border-radius: 3px;
            }
            QCheckBox::indicator:hover {
                border: 2px solid #111111;
            }
            QCheckBox::indicator:checked {
                background-color: #005fb8;
                border: 2px solid #005fb8;
                image: url("__CHECK__");
            }
            QPushButton {
                background-color: #dfe3e9;
                color: #111111;
                border: 1px solid #a9b1bc;
                border-radius: 4px;
                padding: 6px 12px;
                outline: none;
            }
            QPushButton:focus {
                outline: none;
            }
            QPushButton:hover {
                background-color: #cdd3dc;
            }
            QPushButton:pressed {
                background-color: #bcc3ce;
            }
            QPushButton:disabled {
                background-color: #eaedf1;
                color: #848c96;
                border: 1px solid #cdd2d9;
            }
            QTabWidget {
                background-color: transparent;
            }
            QTabWidget::pane {
                border: none;
                border-top: 1px solid #b8c0cc;
                background-color: transparent;
                top: -1px;
            }
            QTabWidget::tab-bar {
                subcontrol-position: top left;
                left: 0px;
            }
            QTabBar {
                background-color: transparent;
                font-family: __FONT_FAMILY__;
                font-size: 13px;
                font-weight: bold;
                qproperty-drawBase: 0;
                outline: none;
            }
            QTabBar::tab {
                background-color: transparent;
                color: #4b5563;
                border: none;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
                border-bottom: 3px solid transparent;
                padding: 9px 18px 7px 18px;
                margin-right: 4px;
                margin-bottom: 0px;
                outline: none;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e4e8ee;
                color: #111111;
                border-bottom: 2px solid transparent;
                margin-bottom: 1px;
            }
            QTabBar::tab:selected {
                background-color: #d6e6fa;
                color: #004a8f;
                border-bottom: 3px solid #005fb8;
                margin-bottom: 0px;
            }
        """

    stile = (
        stile.replace("__FONT_FAMILY__", font_stack)
        .replace("__ARROW__", icona_freccia)
        .replace("__ARROW_DISABLED__", icona_freccia_dis)
        .replace("__CHECK__", icona_check)
    )
    app.setStyleSheet(stile)