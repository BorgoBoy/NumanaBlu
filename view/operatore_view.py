from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QCheckBox,
    QAbstractItemView,
    QMessageBox,
    QDialog,
)

from model.enums import StatoTicket
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_ticket import GestoreTicket
from controller.gestore_struttura import GestoreStruttura
from controller.gestore_segnalazioni_modelli import GestoreSegnalazioniModelli
from view.dialogs import (
    DialogFastTrack,
    DialogSegnalazione,
    DialogSospendiTicket,
    DialogDettagli,
)
from view.style import (
    TabellaDeselezionabile,
    BarraLegenda,
    crea_cella,
    applica_colore_priorita,
    formatta_data,
)


class OperatoreView(QWidget):
    """RNF-1.1, RNF-1.2, RNF-1.3: Vista semplificata per gli Operatori con azioni in massimo 2 click."""

    def __init__(self):
        super().__init__()
        self.gestore_ticket = GestoreTicket()
        self.gestore_struttura = GestoreStruttura()
        self.gestore_segnalazioni = GestoreSegnalazioniModelli()
        self.lista_ticket_filtrata = []
        self.init_ui()

    def mousePressEvent(self, event):
        """Deseleziona la tabella se l'utente clicca in un punto vuoto della finestra."""
        self.tabella_ticket.clearSelection()
        self.tabella_ticket.setCurrentItem(None)
        super().mousePressEvent(event)

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 4, 0, 0)

        # Barra superiore: Reparto + Filtro modalità + Checkbox Mostra Completati
        barra_superiore = QHBoxLayout()

        self.lbl_reparto = QLabel("Ticket del Reparto")
        self.lbl_reparto.setStyleSheet("font-size: 16px; font-weight: bold;")
        barra_superiore.addWidget(self.lbl_reparto)

        barra_superiore.addStretch()

        barra_superiore.addWidget(QLabel("Filtra vista:"))
        self.combo_filtro = QComboBox()
        self.combo_filtro.addItem("Tutti i Ticket del Reparto", "TUTTI")
        self.combo_filtro.addItem("Solo i Miei Ticket In Lavorazione", "MIEI")
        self.combo_filtro.addItem("Solo Ticket Aperti da Prendere", "APERTI")
        self.combo_filtro.currentIndexChanged.connect(self.aggiorna_dati)
        barra_superiore.addWidget(self.combo_filtro)

        self.chk_mostra_completati = QCheckBox("Mostra Ticket Completati")
        self.chk_mostra_completati.setChecked(False)
        self.chk_mostra_completati.stateChanged.connect(self.aggiorna_dati)
        barra_superiore.addWidget(self.chk_mostra_completati)

        layout.addLayout(barra_superiore)

        # Legenda con quadratini colorati + indicazione doppio click
        self.barra_legenda = BarraLegenda(
            tipo="ticket",
            testo_destra="(Doppio click su una riga per i dettagli completi)",
        )
        layout.addWidget(self.barra_legenda)

        # Tabella Ticket snella (5 colonne essenziali per l'Operatore)
        self.tabella_ticket = TabellaDeselezionabile()
        self.tabella_ticket.setColumnCount(5)
        self.tabella_ticket.setHorizontalHeaderLabels([
            "Luogo", "Titolo Intervento", "Priorità", "Stato", "Operatore Assegnato"
        ])
        self.tabella_ticket.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabella_ticket.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabella_ticket.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabella_ticket.cellDoubleClicked.connect(self.mostra_dettagli_ticket)
        layout.addWidget(self.tabella_ticket)

        # RNF-1.3: Barra Azioni Principali (2° Click diretto dalla schermata principale)
        layout_azioni = QHBoxLayout()

        self.btn_prendi = QPushButton("1. Prendi in Carico (APERTO -> IN LAVORAZIONE)")
        self.btn_prendi.setMinimumHeight(40)
        self.btn_prendi.clicked.connect(self.prendi_in_carico_ticket)
        layout_azioni.addWidget(self.btn_prendi)

        self.btn_completa = QPushButton("2. Completa Ticket (IN LAVORAZIONE -> COMPLETATO)")
        self.btn_completa.setMinimumHeight(40)
        self.btn_completa.clicked.connect(self.completa_ticket)
        layout_azioni.addWidget(self.btn_completa)

        self.btn_sospendi = QPushButton("3. Sospendi Ticket (Richiede motivazione)")
        self.btn_sospendi.setMinimumHeight(40)
        self.btn_sospendi.clicked.connect(self.sospendi_ticket)
        layout_azioni.addWidget(self.btn_sospendi)

        self.btn_aggiorna = QPushButton("Aggiorna Lista")
        self.btn_aggiorna.setMinimumHeight(40)
        self.btn_aggiorna.clicked.connect(self.aggiorna_dati)
        layout_azioni.addWidget(self.btn_aggiorna)

        layout.addLayout(layout_azioni)

        # Barra Segnalazioni e Fast-Track (RF-4.1, RF-4.3)
        layout_campo = QHBoxLayout()

        self.btn_fast_track = QPushButton("Registra Intervento Autonomo (Fast-Track)")
        self.btn_fast_track.setMinimumHeight(36)
        self.btn_fast_track.clicked.connect(self.apri_dialog_fast_track)
        layout_campo.addWidget(self.btn_fast_track)

        self.btn_segnalazione = QPushButton("Invia Segnalazione Guasto/Irregolarità alla Reception")
        self.btn_segnalazione.setMinimumHeight(36)
        self.btn_segnalazione.clicked.connect(self.apri_dialog_segnalazione)
        layout_campo.addWidget(self.btn_segnalazione)

        layout.addLayout(layout_campo)
        self.setLayout(layout)

    def aggiorna_dati(self):
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            return

        nome_reparto = utente.reparto.value if utente.reparto else "Nessuno"
        self.lbl_reparto.setText(f"Vista Operativa - Reparto: {nome_reparto}")
        self.barra_legenda.aggiorna_colori()

        try:
            tutti_i_ticket = self.gestore_ticket.visualizzaTicket()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            return

        modalita_filtro = self.combo_filtro.currentData()
        mostra_completati = self.chk_mostra_completati.isChecked()
        self.lista_ticket_filtrata = []

        for t in tutti_i_ticket:
            if not mostra_completati and t.stato == StatoTicket.COMPLETATO:
                continue

            if modalita_filtro == "MIEI":
                if t.stato == StatoTicket.IN_LAVORAZIONE and t.utenteAssegnato_id == utente.id:
                    self.lista_ticket_filtrata.append(t)
            elif modalita_filtro == "APERTI":
                if t.stato == StatoTicket.APERTO:
                    self.lista_ticket_filtrata.append(t)
            else:
                self.lista_ticket_filtrata.append(t)

        self.tabella_ticket.setRowCount(0)
        for riga, ticket in enumerate(self.lista_ticket_filtrata):
            self.tabella_ticket.insertRow(riga)

            assegnato = "-"
            if ticket.utenteAssegnato is not None:
                assegnato = f"{ticket.utenteAssegnato.nome} {ticket.utenteAssegnato.cognome}"

            nome_luogo = ticket.luogo.nome if ticket.luogo else str(ticket.luogo_id)

            valori = [
                nome_luogo,
                ticket.titolo,
                ticket.priorita.value,
                ticket.stato.value,
                assegnato,
            ]

            for col, testo in enumerate(valori):
                centra = col != 1
                item = crea_cella(testo, centrato=centra)
                applica_colore_priorita(item, ticket.priorita, ticket.stato, riga=riga)
                self.tabella_ticket.setItem(riga, col, item)

        self.tabella_ticket.adatta_colonne()

    def mostra_dettagli_ticket(self, riga, _colonna):
        """Apre il popup con tutti i dettagli completi del ticket selezionato."""
        if riga < 0 or riga >= len(self.lista_ticket_filtrata):
            return
        t = self.lista_ticket_filtrata[riga]
        nome_luogo = t.luogo.nome if t.luogo else str(t.luogo_id)
        creatore = f"{t.creatore.nome} {t.creatore.cognome} ({t.creatore.username})" if t.creatore else "Sistema"
        assegnato = f"{t.utenteAssegnato.nome} {t.utenteAssegnato.cognome}" if t.utenteAssegnato else "Nessuno"

        campi = [
            ("ID Ticket", f"#{t.id}"),
            ("Titolo", t.titolo),
            ("Descrizione Completa", t.descrizione),
            ("Luogo", nome_luogo),
            ("Reparto", t.reparto.value),
            ("Priorità", t.priorita.value),
            ("Stato Attuale", t.stato.value),
            ("Creato da", creatore),
            ("Operatore Assegnato", assegnato),
            ("Data/Ora Creazione", formatta_data(t.dataCreazione)),
            ("Data/Ora Completamento", formatta_data(t.dataCompletamento)),
            ("Intervento Fast-Track", "Sì" if t.isFastTrack else "No"),
            ("Motivazione Sospensione", t.motivazioneSospensione if t.motivazioneSospensione else "-"),
        ]
        dialog = DialogDettagli(f"Dettagli Ticket #{t.id}", campi, self)
        dialog.exec_()

    def _ottieni_ticket_selezionato(self):
        riga = self.tabella_ticket.currentRow()
        if riga < 0 or riga >= len(self.lista_ticket_filtrata):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un ticket dalla tabella.")
            return None
        return self.lista_ticket_filtrata[riga]

    def prendi_in_carico_ticket(self):
        ticket = self._ottieni_ticket_selezionato()
        if ticket is None:
            return

        if ticket.getStato() != StatoTicket.APERTO:
            QMessageBox.warning(self, "Errore", "Solo i ticket in stato APERTO possono essere presi in carico.")
            return

        nome_luogo = ticket.luogo.nome if ticket.luogo else str(ticket.luogo_id)
        risposta = QMessageBox.question(
            self,
            "Conferma Presa in Carico",
            f"Vuoi prendere in carico il ticket #{ticket.id} ('{ticket.titolo}') presso '{nome_luogo}'?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.IN_LAVORAZIONE)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    def completa_ticket(self):
        ticket = self._ottieni_ticket_selezionato()
        if ticket is None:
            return

        utente = GestoreUtenti.utente_loggato
        if ticket.getStato() != StatoTicket.IN_LAVORAZIONE:
            QMessageBox.warning(self, "Errore", "Solo i ticket IN_LAVORAZIONE possono essere completati.")
            return
        if utente is not None and ticket.utenteAssegnato_id != utente.id:
            QMessageBox.warning(self, "Errore", "Puoi completare solo i ticket che hai preso in carico.")
            return

        risposta = QMessageBox.question(
            self,
            "Conferma Completamento",
            f"Confermi di aver completato il ticket #{ticket.id} ('{ticket.titolo}')?\n"
            "L'operazione chiuderà definitivamente il ticket e ricalcolerà lo stato del luogo.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.COMPLETATO)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    def sospendi_ticket(self):
        ticket = self._ottieni_ticket_selezionato()
        if ticket is None:
            return

        # 1. Controllo preliminare PRIMA di aprire la finestra della motivazione
        utente = GestoreUtenti.utente_loggato
        if ticket.getStato() != StatoTicket.IN_LAVORAZIONE:
            QMessageBox.warning(self, "Errore", "Solo i ticket IN_LAVORAZIONE possono essere sospesi.")
            return
        if utente is not None and ticket.utenteAssegnato_id != utente.id:
            QMessageBox.warning(self, "Errore", "Puoi sospendere solo i ticket che hai preso in carico.")
            return

        # 2. Apre la finestra di sospensione (gli errori compaiono SOPRA la finestra senza chiuderla)
        dialog = DialogSospendiTicket(ticket, self)

        def salva():
            self.gestore_ticket.cambiaStatoTicket(
                ticket.id,
                StatoTicket.SOSPESO,
                dialog.input_motivazione.text(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def apri_dialog_fast_track(self):
        try:
            luoghi = self.gestore_struttura.visualizzaLuoghi()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            return

        if not luoghi:
            QMessageBox.warning(self, "Attenzione", "Nessun luogo presente nel sistema.")
            return

        dialog = DialogFastTrack(luoghi, self)

        def salva():
            self.gestore_ticket.registraFastTrack(
                dialog.input_titolo.text(),
                dialog.input_descrizione.text(),
                dialog.combo_luogo.currentData(),
                dialog.combo_stato.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()
            QMessageBox.information(self, "Successo", "Intervento Fast-Track registrato con successo.")

    def apri_dialog_segnalazione(self):
        try:
            luoghi = self.gestore_struttura.visualizzaLuoghi()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            return

        if not luoghi:
            QMessageBox.warning(self, "Attenzione", "Nessun luogo presente nel sistema.")
            return

        dialog = DialogSegnalazione(luoghi, self)

        def salva():
            self.gestore_segnalazioni.inviaSegnalazione(
                dialog.combo_luogo.currentData(),
                dialog.input_descrizione.text(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            QMessageBox.information(self, "Successo", "Segnalazione inviata alla Reception.")