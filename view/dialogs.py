from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QComboBox,
    QPushButton,
    QDateTimeEdit,
    QSizePolicy,
    QLayout,
    QMessageBox,
)
from PyQt5.QtCore import Qt, QDateTime
from PyQt5.QtGui import QTextOption

from model.enums import (
    Ruoli,
    Reparto,
    TipoLuogo,
    PrioritaTicket,
    StatoTicket,
    Frequenza,
)

LARGHEZZA_CAMPO = 320


class CampoTestoAutoWrap(QTextEdit):
    """
    Campo di input che manda a capo automaticamente i testi lunghi (senza scorrere a destra)
    e adatta dinamicamente la propria altezza e quella della finestra di dialogo.
    Espone .text() e .setText() per essere compatibile con QLineEdit.
    """

    def __init__(self, testo_iniziale="", larghezza=LARGHEZZA_CAMPO, parent=None):
        super().__init__(parent)
        self._larghezza_fissa = larghezza
        self.setFixedWidth(self._larghezza_fissa)
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.document().setDocumentMargin(2)

        if testo_iniziale:
            self.setPlainText(testo_iniziale)

        self.textChanged.connect(self._aggiorna_altezza)
        self._aggiorna_altezza()

    def _aggiorna_altezza(self):
        larghezza_doc = self._larghezza_fissa - 12
        self.document().setTextWidth(larghezza_doc)
        altezza_contenuto = int(self.document().size().height()) + 10
        altezza_min = 32
        altezza_max = 150
        nuova_altezza = max(altezza_min, min(altezza_contenuto, altezza_max))

        if self.height() != nuova_altezza:
            self.setFixedHeight(nuova_altezza)
            finestra = self.window()
            if finestra is not None and isinstance(finestra, QDialog):
                finestra.adjustSize()

    def showEvent(self, event):
        super().showEvent(event)
        self._aggiorna_altezza()

    def text(self):
        return self.toPlainText()

    def setText(self, testo):
        self.setPlainText(testo if testo else "")
        self._aggiorna_altezza()


class DialogFormBase(QDialog):
    """
    Classe base per tutte le finestre di inserimento/modifica:
    - Si adatta al pixel esatto del contenuto (come DialogDettagli).
    - Esegue la validazione prima di chiudersi, mostrando gli errori SOPRA la finestra aperta.
    """

    def __init__(self, titolo_finestra, parent=None):
        super().__init__(parent)
        self.setWindowTitle(titolo_finestra)
        self._azione_salvataggio = None

        self.layout_principale = QVBoxLayout()
        self.layout_principale.setContentsMargins(16, 16, 16, 16)
        self.layout_principale.setSpacing(12)
        self.layout_principale.setSizeConstraint(QLayout.SetFixedSize)

        self.griglia = QGridLayout()
        self.griglia.setHorizontalSpacing(14)
        self.griglia.setVerticalSpacing(8)
        self.layout_principale.addLayout(self.griglia)
        self._riga_corrente = 0

    def aggiungi_riga(self, testo_etichetta, widget_campo):
        lbl = QLabel(testo_etichetta)
        lbl.setStyleSheet("font-weight: bold;")
        lbl.setAlignment(Qt.AlignTop | Qt.AlignRight)
        lbl.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)

        if isinstance(widget_campo, (QComboBox, QDateTimeEdit, QLineEdit)):
            widget_campo.setFixedWidth(LARGHEZZA_CAMPO)
            widget_campo.setMinimumHeight(30)

        self.griglia.addWidget(lbl, self._riga_corrente, 0)
        self.griglia.addWidget(widget_campo, self._riga_corrente, 1)
        self._riga_corrente += 1
        return lbl

    def aggiungi_riga_testo_statico(self, testo_etichetta, valore_testo):
        lbl_valore = QLabel(str(valore_testo))
        lbl_valore.setWordWrap(True)
        lbl_valore.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lbl_valore.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lbl_valore.setFixedWidth(LARGHEZZA_CAMPO)
        lbl_valore.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        self.aggiungi_riga(testo_etichetta, lbl_valore)

    def finalizza_bottoni(self, testo_conferma="Salva"):
        layout_bottoni = QHBoxLayout()
        btn_salva = QPushButton(testo_conferma)
        btn_salva.setMinimumHeight(32)
        btn_salva.clicked.connect(self._gestisci_salva)

        btn_annulla = QPushButton("Annulla")
        btn_annulla.setMinimumHeight(32)
        btn_annulla.clicked.connect(self.reject)

        layout_bottoni.addWidget(btn_salva)
        layout_bottoni.addWidget(btn_annulla)
        self.layout_principale.addLayout(layout_bottoni)

        self.setLayout(self.layout_principale)
        self.adjustSize()

    def imposta_azione_salvataggio(self, callback):
        """Registra la funzione da eseguire al click su Salva prima di chiudere il dialog."""
        self._azione_salvataggio = callback

    def _gestisci_salva(self):
        if self._azione_salvataggio is not None:
            try:
                esito = self._azione_salvataggio()
                if esito is False:
                    return
            except Exception as e:
                # Mostra l'errore in primo piano SOPRA la scheda senza chiuderla
                QMessageBox.warning(self, "Errore", str(e))
                return
        self.accept()


class DialogLuogo(DialogFormBase):
    """RF-2.1, RF-2.2: Finestra di dialogo per aggiungere o modificare un Luogo."""

    def __init__(self, luogo=None, parent=None):
        super().__init__("Modifica Luogo" if luogo else "Aggiungi Nuovo Luogo", parent)

        self.input_nome = CampoTestoAutoWrap(luogo.nome if luogo else "")
        self.input_nome.setPlaceholderText("Es. Camera 101, Piscina, Campo Tennis...")
        self.aggiungi_riga("Nome Luogo:", self.input_nome)

        self.input_descrizione = CampoTestoAutoWrap(luogo.descrizione if luogo else "")
        self.input_descrizione.setPlaceholderText("Inserisci descrizione del luogo...")
        self.aggiungi_riga("Descrizione:", self.input_descrizione)

        self.combo_tipo = QComboBox()
        for t in TipoLuogo:
            self.combo_tipo.addItem(t.value, t)
        if luogo is not None:
            indice = self.combo_tipo.findData(luogo.tipo)
            if indice >= 0:
                self.combo_tipo.setCurrentIndex(indice)
        self.aggiungi_riga("Tipologia:", self.combo_tipo)

        self.finalizza_bottoni("Salva")


class DialogTicket(DialogFormBase):
    """RF-3.1, RF-3.2: Finestra di dialogo per creare o modificare un Ticket."""

    def __init__(self, luoghi, ticket=None, parent=None):
        super().__init__("Modifica Ticket" if ticket else "Crea Nuovo Ticket", parent)

        self.input_titolo = CampoTestoAutoWrap(ticket.titolo if ticket else "")
        self.input_titolo.setPlaceholderText("Inserisci titolo sintetico...")
        self.aggiungi_riga("Titolo:", self.input_titolo)

        self.input_descrizione = CampoTestoAutoWrap(ticket.descrizione if ticket else "")
        self.input_descrizione.setPlaceholderText("Inserisci descrizione dettagliata...")
        self.aggiungi_riga("Descrizione:", self.input_descrizione)

        self.combo_luogo = QComboBox()
        for l in luoghi:
            self.combo_luogo.addItem(f"{l.nome} [{l.stato.value}]", l.id)
        if ticket is not None:
            indice_luogo = self.combo_luogo.findData(ticket.luogo_id)
            if indice_luogo >= 0:
                self.combo_luogo.setCurrentIndex(indice_luogo)
            self.combo_luogo.setEnabled(False)
        self.aggiungi_riga("Luogo:", self.combo_luogo)

        self.combo_reparto = QComboBox()
        for r in Reparto:
            self.combo_reparto.addItem(r.value, r)
        if ticket is not None:
            indice_rep = self.combo_reparto.findData(ticket.reparto)
            if indice_rep >= 0:
                self.combo_reparto.setCurrentIndex(indice_rep)
        self.aggiungi_riga("Reparto:", self.combo_reparto)

        self.combo_priorita = QComboBox()
        for p in PrioritaTicket:
            self.combo_priorita.addItem(p.value, p)
        if ticket is not None:
            indice_prio = self.combo_priorita.findData(ticket.priorita)
            if indice_prio >= 0:
                self.combo_priorita.setCurrentIndex(indice_prio)
        self.aggiungi_riga("Priorità:", self.combo_priorita)

        self.combo_stato = QComboBox()
        for s in StatoTicket:
            self.combo_stato.addItem(s.value, s)
        if ticket is not None:
            indice_stato = self.combo_stato.findData(ticket.stato)
            if indice_stato >= 0:
                self.combo_stato.setCurrentIndex(indice_stato)
            self.aggiungi_riga("Stato Lavorazione:", self.combo_stato)

        self.finalizza_bottoni("Salva")


class DialogUtente(DialogFormBase):
    """RF-1.2, RF-1.3: Finestra di dialogo per registrare o modificare un Utente."""

    def __init__(self, utente=None, parent=None):
        super().__init__("Modifica Utente" if utente else "Registra Nuovo Utente", parent)

        self.input_nome = QLineEdit(utente.nome if utente else "")
        self.aggiungi_riga("Nome:", self.input_nome)

        self.input_cognome = QLineEdit(utente.cognome if utente else "")
        self.aggiungi_riga("Cognome:", self.input_cognome)

        self.input_username = QLineEdit(utente.username if utente else "")
        self.aggiungi_riga("Username:", self.input_username)

        self.input_password = QLineEdit()
        self.input_password.setEchoMode(QLineEdit.Password)
        if utente is not None:
            self.input_password.setPlaceholderText("Lascia vuoto per mantenere l'attuale")
        else:
            self.input_password.setPlaceholderText("Inserisci password obbligatoria")
        self.aggiungi_riga("Password:", self.input_password)

        self.combo_ruolo = QComboBox()
        for r in Ruoli:
            self.combo_ruolo.addItem(r.value, r)
        self.aggiungi_riga("Ruolo:", self.combo_ruolo)

        self.combo_reparto = QComboBox()
        self.combo_reparto.addItem("Nessuno", None)
        for rep in Reparto:
            self.combo_reparto.addItem(rep.value, rep)
        self.aggiungi_riga("Reparto (solo Operatore):", self.combo_reparto)

        self.combo_ruolo.currentIndexChanged.connect(self.aggiorna_stato_reparto)

        if utente is not None:
            indice_ruolo = self.combo_ruolo.findData(utente.ruolo)
            if indice_ruolo >= 0:
                self.combo_ruolo.setCurrentIndex(indice_ruolo)
            indice_rep = self.combo_reparto.findData(utente.reparto)
            if indice_rep >= 0:
                self.combo_reparto.setCurrentIndex(indice_rep)

        self.aggiorna_stato_reparto()
        self.finalizza_bottoni("Salva")

    def aggiorna_stato_reparto(self):
        ruolo_scelto = self.combo_ruolo.currentData()
        if ruolo_scelto == Ruoli.OPERATORE:
            self.combo_reparto.setEnabled(True)
        else:
            self.combo_reparto.setCurrentIndex(0)
            self.combo_reparto.setEnabled(False)


class DialogConvertiSegnalazione(DialogFormBase):
    """RF-4.5: Finestra di dialogo per convertire una Segnalazione in Ticket scegliendo Reparto e Priorità."""

    def __init__(self, segnalazione, parent=None):
        super().__init__(f"Converti Segnalazione #{segnalazione.id} in Ticket", parent)

        nome_luogo = segnalazione.luogo.nome if segnalazione.luogo else str(segnalazione.luogo_id)
        self.aggiungi_riga_testo_statico("Luogo segnalato:", nome_luogo)
        self.aggiungi_riga_testo_statico("Descrizione:", segnalazione.descrizione)

        self.combo_reparto = QComboBox()
        for r in Reparto:
            self.combo_reparto.addItem(r.value, r)
        self.aggiungi_riga("Assegna a Reparto:", self.combo_reparto)

        self.combo_priorita = QComboBox()
        for p in PrioritaTicket:
            self.combo_priorita.addItem(p.value, p)
        self.aggiungi_riga("Priorità Ticket:", self.combo_priorita)

        self.finalizza_bottoni("Converti in Ticket")


class DialogModello(DialogFormBase):
    """RF-5.1, RF-5.2, RF-5.5: Finestra di dialogo per creare o modificare un Modello di Ticket ricorrente."""

    def __init__(self, luoghi, modello=None, parent=None):
        super().__init__("Modifica Modello Ricorrente" if modello else "Crea Nuovo Modello Ricorrente", parent)

        self.input_titolo = CampoTestoAutoWrap(modello.titolo if modello else "")
        self.aggiungi_riga("Titolo Modello:", self.input_titolo)

        self.input_descrizione = CampoTestoAutoWrap(modello.descrizione if modello else "")
        self.aggiungi_riga("Descrizione:", self.input_descrizione)

        self.combo_luogo = QComboBox()
        for l in luoghi:
            self.combo_luogo.addItem(l.nome, l.id)
        if modello is not None:
            idx_luogo = self.combo_luogo.findData(modello.luogo_id)
            if idx_luogo >= 0:
                self.combo_luogo.setCurrentIndex(idx_luogo)
        self.aggiungi_riga("Luogo:", self.combo_luogo)

        self.combo_reparto = QComboBox()
        for r in Reparto:
            self.combo_reparto.addItem(r.value, r)
        if modello is not None:
            idx_rep = self.combo_reparto.findData(modello.reparto)
            if idx_rep >= 0:
                self.combo_reparto.setCurrentIndex(idx_rep)
        self.aggiungi_riga("Reparto:", self.combo_reparto)

        self.combo_priorita = QComboBox()
        for p in PrioritaTicket:
            self.combo_priorita.addItem(p.value, p)
        if modello is not None:
            idx_prio = self.combo_priorita.findData(modello.priorita)
            if idx_prio >= 0:
                self.combo_priorita.setCurrentIndex(idx_prio)
        self.aggiungi_riga("Priorità:", self.combo_priorita)

        self.combo_frequenza = QComboBox()
        for f in Frequenza:
            self.combo_frequenza.addItem(f.value, f)
        if modello is not None:
            idx_freq = self.combo_frequenza.findData(modello.frequenza)
            if idx_freq >= 0:
                self.combo_frequenza.setCurrentIndex(idx_freq)
        self.aggiungi_riga("Frequenza Ripetizione:", self.combo_frequenza)

        self.input_data = QDateTimeEdit()
        self.input_data.setCalendarPopup(True)
        self.input_data.setDisplayFormat("dd/MM/yyyy HH:mm")
        if modello is not None and modello.dataProssimaEsecuzione is not None:
            self.input_data.setDateTime(modello.dataProssimaEsecuzione)
        else:
            self.input_data.setDateTime(QDateTime.currentDateTime())
        self.aggiungi_riga("Data Prossima Esecuzione:", self.input_data)

        self.finalizza_bottoni("Salva Modello")


class DialogFastTrack(DialogFormBase):
    """RF-4.3: Finestra di dialogo per registrare un intervento autonomo Fast-Track."""

    def __init__(self, luoghi, parent=None):
        super().__init__("Registra Intervento Autonomo (Fast-Track)", parent)

        self.input_titolo = CampoTestoAutoWrap()
        self.input_titolo.setPlaceholderText("Es. Sostituzione lampadina fulminata")
        self.aggiungi_riga("Titolo Intervento:", self.input_titolo)

        self.input_descrizione = CampoTestoAutoWrap()
        self.input_descrizione.setPlaceholderText("Descrivi l'intervento urgente...")
        self.aggiungi_riga("Descrizione:", self.input_descrizione)

        self.combo_luogo = QComboBox()
        for luogo in luoghi:
            self.combo_luogo.addItem(f"{luogo.nome} [{luogo.stato.value}]", luogo.id)
        self.aggiungi_riga("Luogo (non occupato):", self.combo_luogo)

        self.combo_stato = QComboBox()
        self.combo_stato.addItem(StatoTicket.IN_LAVORAZIONE.value, StatoTicket.IN_LAVORAZIONE)
        self.combo_stato.addItem(StatoTicket.COMPLETATO.value, StatoTicket.COMPLETATO)
        self.aggiungi_riga("Stato Intervento:", self.combo_stato)

        self.finalizza_bottoni("Registra Fast-Track")


class DialogSegnalazione(DialogFormBase):
    """RF-4.1: Finestra di dialogo per inviare una segnalazione alla Reception."""

    def __init__(self, luoghi, parent=None):
        super().__init__("Invia Segnalazione alla Reception", parent)

        self.combo_luogo = QComboBox()
        for luogo in luoghi:
            self.combo_luogo.addItem(f"{luogo.nome} [{luogo.stato.value}]", luogo.id)
        self.aggiungi_riga("Luogo:", self.combo_luogo)

        self.input_descrizione = CampoTestoAutoWrap()
        self.input_descrizione.setPlaceholderText("Descrivi il guasto o l'irregolarità rilevata...")
        self.aggiungi_riga("Descrizione:", self.input_descrizione)

        self.finalizza_bottoni("Invia Segnalazione")


class DialogSospendiTicket(DialogFormBase):
    """RF-3.6: Finestra di dialogo per inserire la motivazione di sospensione di un Ticket."""

    def __init__(self, ticket, parent=None):
        super().__init__(f"Sospendi Ticket #{ticket.id}", parent)

        self.aggiungi_riga_testo_statico("Ticket selezionato:", f"#{ticket.id} - {ticket.titolo}")

        self.input_motivazione = CampoTestoAutoWrap()
        self.input_motivazione.setPlaceholderText("Inserisci la motivazione obbligatoria per la sospensione...")
        self.aggiungi_riga("Motivazione:", self.input_motivazione)

        self.finalizza_bottoni("Sospendi Ticket")


class DialogDettagli(QDialog):
    """
    RF-1.5, RNF-3.3: Finestra di riepilogo che si adatta esattamente al contenuto
    senza spazi vuoti e manda a capo i testi lunghi senza mai tagliarli.
    """

    def __init__(self, titolo_finestra, lista_campi, parent=None):
        super().__init__(parent)
        self.setWindowTitle(titolo_finestra)

        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        layout.setSizeConstraint(QLayout.SetFixedSize)

        griglia = QGridLayout()
        griglia.setHorizontalSpacing(14)
        griglia.setVerticalSpacing(8)

        for riga, (etichetta, valore) in enumerate(lista_campi):
            lbl_campo = QLabel(f"{etichetta}:")
            lbl_campo.setStyleSheet("font-weight: bold;")
            lbl_campo.setAlignment(Qt.AlignTop | Qt.AlignRight)
            lbl_campo.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)

            testo = str(valore)
            lbl_valore = QLabel(testo)
            lbl_valore.setWordWrap(True)
            lbl_valore.setAlignment(Qt.AlignTop | Qt.AlignLeft)
            lbl_valore.setTextInteractionFlags(Qt.TextSelectableByMouse)

            if len(testo) > 45:
                lbl_valore.setFixedWidth(400)
            else:
                lbl_valore.setMaximumWidth(400)

            lbl_valore.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)

            griglia.addWidget(lbl_campo, riga, 0)
            griglia.addWidget(lbl_valore, riga, 1)

        layout.addLayout(griglia)

        btn_chiudi = QPushButton("Chiudi")
        btn_chiudi.setMinimumHeight(32)
        btn_chiudi.clicked.connect(self.accept)
        layout.addWidget(btn_chiudi)

        self.setLayout(layout)
        self.adjustSize()