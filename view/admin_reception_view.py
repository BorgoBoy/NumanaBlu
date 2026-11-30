from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QAbstractItemView,
    QPushButton,
    QLabel,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QDialog,
    QMessageBox,
)
from PyQt5.QtCore import Qt

from model.enums import (
    Ruoli,
    Reparto,
    TipoLuogo,
    StatoLuogo,
    StatoTicket,
)
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_struttura import GestoreStruttura
from controller.gestore_ticket import GestoreTicket
from controller.gestore_segnalazioni_modelli import GestoreSegnalazioniModelli
from view.dialogs import (
    DialogLuogo,
    DialogTicket,
    DialogUtente,
    DialogConvertiSegnalazione,
    DialogModello,
    DialogDettagli,
)
from view.style import (
    TabellaDeselezionabile,
    BarraLegenda,
    crea_cella,
    applica_colore_priorita,
    applica_colore_stato_luogo,
    applica_colore_neutro,
    formatta_data,
)


class AdminReceptionView(QWidget):
    """RNF-1.1, RF-1.8: Dashboard tabellare per Receptionist e Amministratore."""

    def __init__(self):
        super().__init__()
        self.gestore_utenti = GestoreUtenti()
        self.gestore_struttura = GestoreStruttura()
        self.gestore_ticket = GestoreTicket()
        self.gestore_segnalazioni = GestoreSegnalazioniModelli()

        self.lista_luoghi_filtrata = []
        self.lista_ticket_filtrata = []
        self.lista_utenti_filtrata = []
        self.lista_segnalazioni_corrente = []
        self.lista_modelli_corrente = []

        self.init_ui()

    def mousePressEvent(self, event):
        """Deseleziona tutte le tabelle se l'utente clicca in un punto vuoto della finestra."""
        for tabella in (
            self.tabella_luoghi,
            self.tabella_ticket,
            self.tabella_segnalazioni,
            self.tabella_modelli,
            self.tabella_utenti,
        ):
            tabella.clearSelection()
            tabella.setCurrentItem(None)
        super().mousePressEvent(event)

    def init_ui(self):
        layout_principale = QVBoxLayout()
        layout_principale.setContentsMargins(0, 6, 0, 0)

        self.tabs = QTabWidget()
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setElideMode(Qt.ElideNone)
        self.tabs.tabBar().setUsesScrollButtons(True)

        self.tab_struttura = self._crea_tab_struttura()
        self.tab_ticket = self._crea_tab_ticket()
        self.tab_segnalazioni_modelli = self._crea_tab_segnalazioni_modelli()
        self.tab_utenti = self._crea_tab_utenti()

        self.tabs.addTab(self.tab_struttura, "1. Gestione Struttura (Luoghi)")
        self.tabs.addTab(self.tab_ticket, "2. Gestione Ticket")
        self.indice_tab_segnalazioni = self.tabs.addTab(self.tab_segnalazioni_modelli, "3. Segnalazioni e Modelli")
        self.indice_tab_utenti = self.tabs.addTab(self.tab_utenti, "4. Gestione Utenti (Admin)")

        self.tabs.currentChanged.connect(self.aggiorna_dati)

        layout_principale.addWidget(self.tabs)
        self.setLayout(layout_principale)

    # -----------------------------------------------------------------
    # CONFIGURAZIONE PERMESSI RUOLO (RF-1.8)
    # -----------------------------------------------------------------
    def configura_per_ruolo(self):
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            return

        is_admin = (utente.ruolo == Ruoli.AMMINISTRATORE)

        self.btn_aggiungi_luogo.setVisible(is_admin)
        self.btn_modifica_luogo.setVisible(is_admin)
        self.btn_elimina_luogo.setVisible(is_admin)
        self.tabs.setTabVisible(self.indice_tab_utenti, is_admin)

        if not is_admin and self.tabs.currentIndex() == self.indice_tab_utenti:
            self.tabs.setCurrentIndex(0)

        self.aggiorna_dati()

    def aggiorna_dati(self):
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            return

        self.legenda_luoghi.aggiorna_colori()
        self.legenda_ticket.aggiorna_colori()

        self.aggiorna_tabella_luoghi()
        self.aggiorna_tabella_ticket()
        self.aggiorna_tabelle_segnalazioni_modelli()

        if utente.ruolo == Ruoli.AMMINISTRATORE:
            self.aggiorna_tabella_utenti()

    # -----------------------------------------------------------------
    # TAB 1: GESTIONE STRUTTURA (LUOGHI)
    # -----------------------------------------------------------------
    def _crea_tab_struttura(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 12, 0, 0)

        barra_filtri = QHBoxLayout()
        barra_filtri.addWidget(QLabel("Filtra per Stato:"))
        self.combo_filtro_stato_luogo = QComboBox()
        self.combo_filtro_stato_luogo.addItem("Tutti gli stati", None)
        for s in StatoLuogo:
            self.combo_filtro_stato_luogo.addItem(s.value, s)
        self.combo_filtro_stato_luogo.currentIndexChanged.connect(self.aggiorna_tabella_luoghi)
        barra_filtri.addWidget(self.combo_filtro_stato_luogo)

        barra_filtri.addWidget(QLabel("Filtra per Tipo:"))
        self.combo_filtro_tipo_luogo = QComboBox()
        self.combo_filtro_tipo_luogo.addItem("Tutti i tipi", None)
        for t in TipoLuogo:
            self.combo_filtro_tipo_luogo.addItem(t.value, t)
        self.combo_filtro_tipo_luogo.currentIndexChanged.connect(self.aggiorna_tabella_luoghi)
        barra_filtri.addWidget(self.combo_filtro_tipo_luogo)

        barra_filtri.addStretch()
        layout.addLayout(barra_filtri)

        self.legenda_luoghi = BarraLegenda(
            tipo="luoghi",
            testo_destra="(Doppio click su una riga per i dettagli)",
        )
        layout.addWidget(self.legenda_luoghi)

        self.tabella_luoghi = TabellaDeselezionabile()
        self.tabella_luoghi.setColumnCount(4)
        self.tabella_luoghi.setHorizontalHeaderLabels(["Nome Luogo", "Tipologia", "Stato Attuale", "Descrizione"])
        self.tabella_luoghi.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabella_luoghi.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabella_luoghi.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabella_luoghi.cellDoubleClicked.connect(self.mostra_dettagli_luogo)
        layout.addWidget(self.tabella_luoghi)

        layout_stato = QHBoxLayout()
        btn_assegna = QPushButton("Assegna Luogo (LIBERO -> OCCUPATO)")
        btn_assegna.setMinimumHeight(35)
        btn_assegna.clicked.connect(self.assegna_luogo)
        layout_stato.addWidget(btn_assegna)

        btn_rilascia = QPushButton("Rilascia Luogo (OCCUPATO -> IN PULIZIA + Crea Ticket)")
        btn_rilascia.setMinimumHeight(35)
        btn_rilascia.clicked.connect(self.rilascia_luogo)
        layout_stato.addWidget(btn_rilascia)

        btn_aggiorna = QPushButton("Aggiorna")
        btn_aggiorna.setMinimumHeight(35)
        btn_aggiorna.clicked.connect(self.aggiorna_dati)
        layout_stato.addWidget(btn_aggiorna)
        layout.addLayout(layout_stato)

        layout_crud = QHBoxLayout()
        self.btn_aggiungi_luogo = QPushButton("Aggiungi Nuovo Luogo")
        self.btn_aggiungi_luogo.setMinimumHeight(35)
        self.btn_aggiungi_luogo.clicked.connect(self.aggiungi_luogo)
        layout_crud.addWidget(self.btn_aggiungi_luogo)

        self.btn_modifica_luogo = QPushButton("Modifica Luogo Selezionato")
        self.btn_modifica_luogo.setMinimumHeight(35)
        self.btn_modifica_luogo.clicked.connect(self.modifica_luogo)
        layout_crud.addWidget(self.btn_modifica_luogo)

        self.btn_elimina_luogo = QPushButton("Elimina Luogo Selezionato")
        self.btn_elimina_luogo.setMinimumHeight(35)
        self.btn_elimina_luogo.clicked.connect(self.elimina_luogo)
        layout_crud.addWidget(self.btn_elimina_luogo)
        layout.addLayout(layout_crud)

        widget.setLayout(layout)
        return widget

    def aggiorna_tabella_luoghi(self):
        try:
            tutti_luoghi = self.gestore_struttura.visualizzaLuoghi()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            return

        filtro_stato = self.combo_filtro_stato_luogo.currentData()
        filtro_tipo = self.combo_filtro_tipo_luogo.currentData()

        self.lista_luoghi_filtrata = []
        for l in tutti_luoghi:
            if filtro_stato is not None and l.stato != filtro_stato:
                continue
            if filtro_tipo is not None and l.tipo != filtro_tipo:
                continue
            self.lista_luoghi_filtrata.append(l)

        self.tabella_luoghi.setRowCount(0)
        for riga, luogo in enumerate(self.lista_luoghi_filtrata):
            self.tabella_luoghi.insertRow(riga)
            valori = [
                luogo.nome,
                luogo.tipo.value,
                luogo.stato.value,
                luogo.descrizione,
            ]
            for col, testo in enumerate(valori):
                centra = col != 3
                item = crea_cella(testo, centrato=centra)
                applica_colore_stato_luogo(item, luogo.stato, riga=riga)
                self.tabella_luoghi.setItem(riga, col, item)

        self.tabella_luoghi.adatta_colonne()

    def mostra_dettagli_luogo(self, riga, _colonna):
        if riga < 0 or riga >= len(self.lista_luoghi_filtrata):
            return
        l = self.lista_luoghi_filtrata[riga]
        ticket_attivi = 0
        for t in l.tickets:
            if t.stato != StatoTicket.COMPLETATO:
                ticket_attivi += 1

        campi = [
            ("ID Luogo", f"#{l.id}"),
            ("Nome", l.nome),
            ("Tipologia", l.tipo.value),
            ("Stato Attuale", l.stato.value),
            ("Descrizione Completa", l.descrizione),
            ("Ticket Attivi Associati", str(ticket_attivi)),
        ]
        DialogDettagli(f"Dettagli Luogo: {l.nome}", campi, self).exec_()

    def _ottieni_luogo_selezionato(self):
        riga = self.tabella_luoghi.currentRow()
        if riga < 0 or riga >= len(self.lista_luoghi_filtrata):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un luogo dalla tabella.")
            return None
        return self.lista_luoghi_filtrata[riga]

    def assegna_luogo(self):
        luogo = self._ottieni_luogo_selezionato()
        if luogo is None:
            return

        if luogo.getStato() != StatoLuogo.LIBERO:
            QMessageBox.warning(self, "Errore", f"Non è possibile assegnare il luogo '{luogo.nome}' perché non è libero.")
            return

        risposta = QMessageBox.question(
            self,
            "Conferma Assegnazione Luogo",
            f"Vuoi assegnare il luogo '{luogo.nome}' impostandolo nello stato OCCUPATO?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    def rilascia_luogo(self):
        luogo = self._ottieni_luogo_selezionato()
        if luogo is None:
            return

        if luogo.getStato() != StatoLuogo.OCCUPATO:
            QMessageBox.warning(self, "Errore", f"Non è possibile rilasciare il luogo '{luogo.nome}' perché non è occupato.")
            return

        risposta = QMessageBox.question(
            self,
            "Conferma Rilascio Luogo",
            f"Vuoi rilasciare il luogo '{luogo.nome}'?\n"
            "Lo stato passerà a IN_PULIZIA e verrà generato automaticamente un ticket per il reparto Pulizie.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.IN_PULIZIA)
                self.aggiorna_dati()
                QMessageBox.information(
                    self,
                    "Rilascio Completato",
                    f"Il luogo '{luogo.nome}' è ora {luogo.getStato().value} ed è stato generato automaticamente il ticket di pulizia.",
                )
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    def aggiungi_luogo(self):
        dialog = DialogLuogo(parent=self)

        def salva():
            self.gestore_struttura.aggiungiLuogo(
                dialog.input_nome.text(),
                dialog.input_descrizione.text(),
                dialog.combo_tipo.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def modifica_luogo(self):
        luogo = self._ottieni_luogo_selezionato()
        if luogo is None:
            return
        dialog = DialogLuogo(luogo=luogo, parent=self)

        def salva():
            self.gestore_struttura.modificaLuogo(
                luogo.id,
                dialog.input_nome.text(),
                dialog.input_descrizione.text(),
                dialog.combo_tipo.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def elimina_luogo(self):
        luogo = self._ottieni_luogo_selezionato()
        if luogo is None:
            return

        if luogo.getStato() == StatoLuogo.OCCUPATO:
            QMessageBox.warning(self, "Errore", f"Non è possibile eliminare il luogo '{luogo.nome}' perché è attualmente occupato.")
            return

        risposta = QMessageBox.question(
            self,
            "Conferma Eliminazione",
            f"Sei sicuro di voler eliminare il luogo '{luogo.nome}' e tutti i ticket/segnalazioni/modelli associati?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_struttura.eliminaLuogo(luogo.id)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    # -----------------------------------------------------------------
    # TAB 2: GESTIONE TICKET (SNELLEZZA + DOPPIO CLICK PER AUDIT TRAIL)
    # -----------------------------------------------------------------
    def _crea_tab_ticket(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 12, 0, 0)

        barra_filtri = QHBoxLayout()
        barra_filtri.addWidget(QLabel("Filtra per Stato:"))
        self.combo_filtro_stato_ticket = QComboBox()
        self.combo_filtro_stato_ticket.addItem("Tutti gli stati", None)
        for s in StatoTicket:
            self.combo_filtro_stato_ticket.addItem(s.value, s)
        self.combo_filtro_stato_ticket.currentIndexChanged.connect(self.aggiorna_tabella_ticket)
        barra_filtri.addWidget(self.combo_filtro_stato_ticket)

        barra_filtri.addWidget(QLabel("Filtra per Reparto:"))
        self.combo_filtro_reparto_ticket = QComboBox()
        self.combo_filtro_reparto_ticket.addItem("Tutti i reparti", None)
        for r in Reparto:
            self.combo_filtro_reparto_ticket.addItem(r.value, r)
        self.combo_filtro_reparto_ticket.currentIndexChanged.connect(self.aggiorna_tabella_ticket)
        barra_filtri.addWidget(self.combo_filtro_reparto_ticket)

        self.chk_mostra_completati_ticket = QCheckBox("Mostra Ticket Completati")
        self.chk_mostra_completati_ticket.setChecked(False)
        self.chk_mostra_completati_ticket.stateChanged.connect(self.aggiorna_tabella_ticket)
        barra_filtri.addWidget(self.chk_mostra_completati_ticket)

        barra_filtri.addStretch()
        layout.addLayout(barra_filtri)

        self.legenda_ticket = BarraLegenda(
            tipo="ticket",
            testo_destra="(Doppio click su una riga per Audit Trail e Dettagli)",
        )
        layout.addWidget(self.legenda_ticket)

        self.tabella_ticket = TabellaDeselezionabile()
        self.tabella_ticket.setColumnCount(6)
        self.tabella_ticket.setHorizontalHeaderLabels([
            "Luogo", "Titolo Ticket", "Reparto", "Priorità", "Stato", "Operatore Assegnato"
        ])
        self.tabella_ticket.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabella_ticket.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabella_ticket.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabella_ticket.cellDoubleClicked.connect(self.mostra_dettagli_ticket)
        layout.addWidget(self.tabella_ticket)

        btn_layout = QHBoxLayout()
        btn_crea = QPushButton("Crea Nuovo Ticket")
        btn_crea.setMinimumHeight(35)
        btn_crea.clicked.connect(self.crea_ticket)
        btn_layout.addWidget(btn_crea)

        btn_modifica = QPushButton("Modifica Ticket Selezionato")
        btn_modifica.setMinimumHeight(35)
        btn_modifica.clicked.connect(self.modifica_ticket)
        btn_layout.addWidget(btn_modifica)

        btn_elimina = QPushButton("Elimina Ticket Selezionato")
        btn_elimina.setMinimumHeight(35)
        btn_elimina.clicked.connect(self.elimina_ticket)
        btn_layout.addWidget(btn_elimina)

        btn_aggiorna = QPushButton("Aggiorna")
        btn_aggiorna.setMinimumHeight(35)
        btn_aggiorna.clicked.connect(self.aggiorna_dati)
        btn_layout.addWidget(btn_aggiorna)

        layout.addLayout(btn_layout)
        widget.setLayout(layout)
        return widget

    def aggiorna_tabella_ticket(self):
        try:
            tutti_ticket = self.gestore_ticket.visualizzaTicket()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            return

        filtro_stato = self.combo_filtro_stato_ticket.currentData()
        filtro_reparto = self.combo_filtro_reparto_ticket.currentData()
        mostra_completati = self.chk_mostra_completati_ticket.isChecked()

        self.lista_ticket_filtrata = []
        for t in tutti_ticket:
            if not mostra_completati and filtro_stato != StatoTicket.COMPLETATO:
                if t.stato == StatoTicket.COMPLETATO:
                    continue
            if filtro_stato is not None and t.stato != filtro_stato:
                continue
            if filtro_reparto is not None and t.reparto != filtro_reparto:
                continue
            self.lista_ticket_filtrata.append(t)

        self.tabella_ticket.setRowCount(0)
        for riga, t in enumerate(self.lista_ticket_filtrata):
            self.tabella_ticket.insertRow(riga)

            nome_luogo = t.luogo.nome if t.luogo else str(t.luogo_id)
            assegnato = f"{t.utenteAssegnato.nome} {t.utenteAssegnato.cognome}" if t.utenteAssegnato else "-"

            valori = [
                nome_luogo,
                t.titolo,
                t.reparto.value,
                t.priorita.value,
                t.stato.value,
                assegnato,
            ]
            for col, testo in enumerate(valori):
                centra = col != 1
                item = crea_cella(testo, centrato=centra)
                applica_colore_priorita(item, t.priorita, t.stato, riga=riga)
                self.tabella_ticket.setItem(riga, col, item)

        self.tabella_ticket.adatta_colonne()

    def mostra_dettagli_ticket(self, riga, _colonna):
        """RNF-3.3: Mostra tutti i dettagli e l'Audit Trail completo del ticket."""
        if riga < 0 or riga >= len(self.lista_ticket_filtrata):
            return
        t = self.lista_ticket_filtrata[riga]
        nome_luogo = t.luogo.nome if t.luogo else str(t.luogo_id)
        creatore = f"{t.creatore.nome} {t.creatore.cognome} (ID: {t.creatore.id}, user: {t.creatore.username})" if t.creatore else "Sistema"
        assegnato = (
            f"{t.utenteAssegnato.nome} {t.utenteAssegnato.cognome} (ID: {t.utenteAssegnato.id})"
            if t.utenteAssegnato else "Nessuno"
        )

        campi = [
            ("ID Ticket", f"#{t.id}"),
            ("Titolo", t.titolo),
            ("Descrizione Completa", t.descrizione),
            ("Luogo", nome_luogo),
            ("Reparto", t.reparto.value),
            ("Priorità", t.priorita.value),
            ("Stato Lavorazione", t.stato.value),
            ("Utente Creatore (Audit Trail)", creatore),
            ("Operatore Assegnatario", assegnato),
            ("Timestamp Creazione", formatta_data(t.dataCreazione)),
            ("Timestamp Completamento", formatta_data(t.dataCompletamento)),
            ("Intervento Fast-Track", "Sì" if t.isFastTrack else "No"),
            ("Motivazione Sospensione", t.motivazioneSospensione if t.motivazioneSospensione else "-"),
        ]
        DialogDettagli(f"Dettagli e Audit Trail Ticket #{t.id}", campi, self).exec_()

    def _ottieni_ticket_selezionato(self):
        riga = self.tabella_ticket.currentRow()
        if riga < 0 or riga >= len(self.lista_ticket_filtrata):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un ticket dalla tabella.")
            return None
        return self.lista_ticket_filtrata[riga]

    def crea_ticket(self):
        luoghi = self.gestore_struttura.visualizzaLuoghi()
        if not luoghi:
            QMessageBox.warning(self, "Attenzione", "Crea almeno un luogo prima di inserire un ticket.")
            return
        dialog = DialogTicket(luoghi=luoghi, parent=self)

        def salva():
            self.gestore_ticket.creaTicket(
                dialog.input_titolo.text(),
                dialog.input_descrizione.text(),
                dialog.combo_luogo.currentData(),
                dialog.combo_reparto.currentData(),
                dialog.combo_priorita.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def modifica_ticket(self):
        ticket = self._ottieni_ticket_selezionato()
        if ticket is None:
            return
        luoghi = self.gestore_struttura.visualizzaLuoghi()
        dialog = DialogTicket(luoghi=luoghi, ticket=ticket, parent=self)

        def salva():
            self.gestore_ticket.modificaTicket(
                ticket.id,
                dialog.input_titolo.text(),
                dialog.input_descrizione.text(),
                dialog.combo_reparto.currentData(),
                dialog.combo_priorita.currentData(),
                dialog.combo_stato.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def elimina_ticket(self):
        ticket = self._ottieni_ticket_selezionato()
        if ticket is None:
            return
        risposta = QMessageBox.question(
            self,
            "Conferma Eliminazione",
            f"Vuoi eliminare definitivamente il ticket #{ticket.id} ('{ticket.titolo}')?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_ticket.eliminaTicket(ticket.id)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    # -----------------------------------------------------------------
    # TAB 3: SEGNALAZIONI E MODELLI RICORRENTI
    # -----------------------------------------------------------------
    def _crea_tab_segnalazioni_modelli(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 12, 0, 0)

        lbl_seg = QLabel("Segnalazioni Aperte inviate dagli Operatori (Doppio click per i dettagli):")
        lbl_seg.setStyleSheet("font-weight: bold;")
        layout.addWidget(lbl_seg)

        self.tabella_segnalazioni = TabellaDeselezionabile()
        self.tabella_segnalazioni.setColumnCount(4)
        self.tabella_segnalazioni.setHorizontalHeaderLabels([
            "Luogo", "Inviata da", "Data Invio", "Descrizione Guasto/Irregolarità"
        ])
        self.tabella_segnalazioni.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabella_segnalazioni.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabella_segnalazioni.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabella_segnalazioni.cellDoubleClicked.connect(self.mostra_dettagli_segnalazione)
        layout.addWidget(self.tabella_segnalazioni)

        btn_seg_layout = QHBoxLayout()
        btn_converti = QPushButton("Converti Segnalazione in Ticket Operativo...")
        btn_converti.setMinimumHeight(34)
        btn_converti.clicked.connect(self.converti_segnalazione)
        btn_seg_layout.addWidget(btn_converti)

        btn_elimina_seg = QPushButton("Elimina Segnalazione")
        btn_elimina_seg.setMinimumHeight(34)
        btn_elimina_seg.clicked.connect(self.elimina_segnalazione)
        btn_seg_layout.addWidget(btn_elimina_seg)
        layout.addLayout(btn_seg_layout)

        lbl_mod = QLabel("Modelli di Ticket Ricorrenti (Doppio click per i dettagli):")
        lbl_mod.setStyleSheet("font-weight: bold; margin-top: 10px;")
        layout.addWidget(lbl_mod)

        self.tabella_modelli = TabellaDeselezionabile()
        self.tabella_modelli.setColumnCount(6)
        self.tabella_modelli.setHorizontalHeaderLabels([
            "Luogo", "Titolo Modello", "Reparto", "Priorità", "Frequenza", "Prossima Esecuzione"
        ])
        self.tabella_modelli.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabella_modelli.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabella_modelli.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabella_modelli.cellDoubleClicked.connect(self.mostra_dettagli_modello)
        layout.addWidget(self.tabella_modelli)

        btn_mod_layout = QHBoxLayout()
        btn_crea_mod = QPushButton("Crea Nuovo Modello")
        btn_crea_mod.setMinimumHeight(34)
        btn_crea_mod.clicked.connect(self.crea_modello)
        btn_mod_layout.addWidget(btn_crea_mod)

        btn_modifica_mod = QPushButton("Modifica Modello Selezionato")
        btn_modifica_mod.setMinimumHeight(34)
        btn_modifica_mod.clicked.connect(self.modifica_modello)
        btn_mod_layout.addWidget(btn_modifica_mod)

        btn_elimina_mod = QPushButton("Elimina Modello Selezionato")
        btn_elimina_mod.setMinimumHeight(34)
        btn_elimina_mod.clicked.connect(self.elimina_modello)
        btn_mod_layout.addWidget(btn_elimina_mod)

        btn_esegui_mod = QPushButton("Controlla ed Esegui Modelli Scaduti Ora")
        btn_esegui_mod.setMinimumHeight(34)
        btn_esegui_mod.clicked.connect(self.esegui_modelli_scaduti)
        btn_mod_layout.addWidget(btn_esegui_mod)

        layout.addLayout(btn_mod_layout)
        widget.setLayout(layout)
        return widget

    def aggiorna_tabelle_segnalazioni_modelli(self):
        try:
            self.lista_segnalazioni_corrente = self.gestore_segnalazioni.visualizzaSegnalazioni() or []
            self.lista_modelli_corrente = self.gestore_segnalazioni.visualizzaModelli() or []
        except Exception:
            self.lista_segnalazioni_corrente = []
            self.lista_modelli_corrente = []

        num_seg = len(self.lista_segnalazioni_corrente)
        if num_seg > 0:
            self.tabs.setTabText(self.indice_tab_segnalazioni, f"3. Segnalazioni ({num_seg}) e Modelli")
        else:
            self.tabs.setTabText(self.indice_tab_segnalazioni, "3. Segnalazioni e Modelli")

        self.tabella_segnalazioni.setRowCount(0)
        for riga, s in enumerate(self.lista_segnalazioni_corrente):
            self.tabella_segnalazioni.insertRow(riga)
            nome_luogo = s.luogo.nome if s.luogo else str(s.luogo_id)
            creatore = f"{s.creatore.nome} {s.creatore.cognome}" if s.creatore else "-"
            valori = [
                nome_luogo,
                creatore,
                formatta_data(s.dataInvio),
                s.descrizione,
            ]
            for col, testo in enumerate(valori):
                centra = col != 3
                item = crea_cella(testo, centrato=centra)
                applica_colore_neutro(item, riga=riga)
                self.tabella_segnalazioni.setItem(riga, col, item)

        self.tabella_segnalazioni.adatta_colonne()

        self.tabella_modelli.setRowCount(0)
        for riga, m in enumerate(self.lista_modelli_corrente):
            self.tabella_modelli.insertRow(riga)
            nome_luogo = m.luogo.nome if m.luogo else str(m.luogo_id)
            valori = [
                nome_luogo,
                m.titolo,
                m.reparto.value,
                m.priorita.value,
                m.frequenza.value,
                formatta_data(m.dataProssimaEsecuzione),
            ]
            for col, testo in enumerate(valori):
                centra = col != 1
                item = crea_cella(testo, centrato=centra)
                applica_colore_priorita(item, m.priorita, riga=riga)
                self.tabella_modelli.setItem(riga, col, item)

        self.tabella_modelli.adatta_colonne()

    def mostra_dettagli_segnalazione(self, riga, _colonna):
        if riga < 0 or riga >= len(self.lista_segnalazioni_corrente):
            return
        s = self.lista_segnalazioni_corrente[riga]
        nome_luogo = s.luogo.nome if s.luogo else str(s.luogo_id)
        creatore = f"{s.creatore.nome} {s.creatore.cognome} ({s.creatore.username})" if s.creatore else "-"
        campi = [
            ("ID Segnalazione", f"#{s.id}"),
            ("Luogo", nome_luogo),
            ("Inviata da", creatore),
            ("Data/Ora Invio", formatta_data(s.dataInvio)),
            ("Descrizione Completa", s.descrizione),
        ]
        DialogDettagli(f"Dettagli Segnalazione #{s.id}", campi, self).exec_()

    def mostra_dettagli_modello(self, riga, _colonna):
        if riga < 0 or riga >= len(self.lista_modelli_corrente):
            return
        m = self.lista_modelli_corrente[riga]
        nome_luogo = m.luogo.nome if m.luogo else str(m.luogo_id)
        campi = [
            ("ID Modello", f"#{m.id}"),
            ("Titolo", m.titolo),
            ("Descrizione Completa", m.descrizione),
            ("Luogo", nome_luogo),
            ("Reparto", m.reparto.value),
            ("Priorità", m.priorita.value),
            ("Frequenza", m.frequenza.value),
            ("Prossima Esecuzione", formatta_data(m.dataProssimaEsecuzione)),
        ]
        DialogDettagli(f"Dettagli Modello Ricorrente #{m.id}", campi, self).exec_()

    def converti_segnalazione(self):
        riga = self.tabella_segnalazioni.currentRow()
        if riga < 0 or riga >= len(self.lista_segnalazioni_corrente):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima una segnalazione dalla tabella.")
            return
        seg = self.lista_segnalazioni_corrente[riga]

        dialog = DialogConvertiSegnalazione(seg, self)

        def salva():
            reparto_scelto = dialog.combo_reparto.currentData()
            priorita_scelta = dialog.combo_priorita.currentData()

            risposta = QMessageBox.question(
                dialog,
                "Conferma Conversione Segnalazione",
                f"Vuoi convertire la segnalazione #{seg.id} in un ticket operativo "
                f"(Reparto: {reparto_scelto.value}, Priorità: {priorita_scelta.value})?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if risposta != QMessageBox.Yes:
                return False

            self.gestore_segnalazioni.convertiSegnalazione(
                seg.id,
                reparto_scelto,
                priorita_scelta,
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def elimina_segnalazione(self):
        riga = self.tabella_segnalazioni.currentRow()
        if riga < 0 or riga >= len(self.lista_segnalazioni_corrente):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima una segnalazione dalla tabella.")
            return
        seg = self.lista_segnalazioni_corrente[riga]
        nome_luogo = seg.luogo.nome if seg.luogo else str(seg.luogo_id)

        risposta = QMessageBox.question(
            self,
            "Conferma Eliminazione Segnalazione",
            f"Sei sicuro di voler eliminare definitivamente la segnalazione #{seg.id} relativa a '{nome_luogo}'?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_segnalazioni.eliminaSegnalazione(seg.id)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    def crea_modello(self):
        luoghi = self.gestore_struttura.visualizzaLuoghi()
        if not luoghi:
            QMessageBox.warning(self, "Attenzione", "Crea prima almeno un luogo.")
            return
        dialog = DialogModello(luoghi=luoghi, parent=self)

        def salva():
            self.gestore_segnalazioni.creaModello(
                dialog.input_titolo.text(),
                dialog.input_descrizione.text(),
                dialog.combo_luogo.currentData(),
                dialog.combo_reparto.currentData(),
                dialog.combo_priorita.currentData(),
                dialog.combo_frequenza.currentData(),
                dialog.input_data.dateTime().toPyDateTime(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def modifica_modello(self):
        riga = self.tabella_modelli.currentRow()
        if riga < 0 or riga >= len(self.lista_modelli_corrente):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un modello dalla tabella.")
            return
        modello = self.lista_modelli_corrente[riga]
        luoghi = self.gestore_struttura.visualizzaLuoghi()

        dialog = DialogModello(luoghi=luoghi, modello=modello, parent=self)

        def salva():
            self.gestore_segnalazioni.modificaModello(
                modello.id,
                dialog.input_titolo.text(),
                dialog.input_descrizione.text(),
                dialog.combo_luogo.currentData(),
                dialog.combo_reparto.currentData(),
                dialog.combo_priorita.currentData(),
                dialog.combo_frequenza.currentData(),
                dialog.input_data.dateTime().toPyDateTime(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_dati()

    def elimina_modello(self):
        riga = self.tabella_modelli.currentRow()
        if riga < 0 or riga >= len(self.lista_modelli_corrente):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un modello dalla tabella.")
            return
        modello = self.lista_modelli_corrente[riga]

        risposta = QMessageBox.question(
            self,
            "Conferma Eliminazione Modello",
            f"Sei sicuro di voler eliminare definitivamente il modello ricorrente #{modello.id} ('{modello.titolo}')?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_segnalazioni.eliminaModello(modello.id)
                self.aggiorna_dati()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    def esegui_modelli_scaduti(self):
        risposta = QMessageBox.question(
            self,
            "Conferma Controllo Modelli Scaduti",
            "Vuoi controllare ora tutti i modelli ricorrenti scaduti e generare automaticamente i relativi ticket?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                generati = self.gestore_segnalazioni.generaTicketAutomatici()
                self.aggiorna_dati()
                QMessageBox.information(
                    self,
                    "Controllo Completato",
                    f"Controllo dei modelli ricorrenti completato. Ticket generati: {generati}.",
                )
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))

    # -----------------------------------------------------------------
    # TAB 4: GESTIONE UTENTI CON RICERCA E FILTRI (SOLO ADMIN - RF-1.8)
    # -----------------------------------------------------------------
    def _crea_tab_utenti(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 12, 0, 0)

        barra_ricerca = QHBoxLayout()

        barra_ricerca.addWidget(QLabel("Cerca Utente:"))
        self.input_cerca_utente = QLineEdit()
        self.input_cerca_utente.setPlaceholderText("Scrivi nome, cognome o username...")
        self.input_cerca_utente.textChanged.connect(self.aggiorna_tabella_utenti)
        barra_ricerca.addWidget(self.input_cerca_utente)

        barra_ricerca.addWidget(QLabel("Filtra per Ruolo:"))
        self.combo_filtro_ruolo_utente = QComboBox()
        self.combo_filtro_ruolo_utente.addItem("Tutti i ruoli", None)
        for r in Ruoli:
            self.combo_filtro_ruolo_utente.addItem(r.value, r)
        self.combo_filtro_ruolo_utente.currentIndexChanged.connect(self.aggiorna_tabella_utenti)
        barra_ricerca.addWidget(self.combo_filtro_ruolo_utente)

        barra_ricerca.addWidget(QLabel("Filtra per Reparto:"))
        self.combo_filtro_reparto_utente = QComboBox()
        self.combo_filtro_reparto_utente.addItem("Tutti i reparti", "TUTTI")
        self.combo_filtro_reparto_utente.addItem("Nessun reparto (Admin/Reception)", None)
        for rep in Reparto:
            self.combo_filtro_reparto_utente.addItem(rep.value, rep)
        self.combo_filtro_reparto_utente.currentIndexChanged.connect(self.aggiorna_tabella_utenti)
        barra_ricerca.addWidget(self.combo_filtro_reparto_utente)

        layout.addLayout(barra_ricerca)

        self.tabella_utenti = TabellaDeselezionabile()
        self.tabella_utenti.setColumnCount(4)
        self.tabella_utenti.setHorizontalHeaderLabels([
            "Nome e Cognome", "Username", "Ruolo", "Reparto"
        ])
        self.tabella_utenti.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabella_utenti.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabella_utenti.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabella_utenti.cellDoubleClicked.connect(self.mostra_dettagli_utente)
        layout.addWidget(self.tabella_utenti)

        btn_layout = QHBoxLayout()
        btn_registra = QPushButton("Registra Nuovo Utente")
        btn_registra.setMinimumHeight(35)
        btn_registra.clicked.connect(self.registra_utente)
        btn_layout.addWidget(btn_registra)

        btn_modifica = QPushButton("Modifica Utente Selezionato")
        btn_modifica.setMinimumHeight(35)
        btn_modifica.clicked.connect(self.modifica_utente)
        btn_layout.addWidget(btn_modifica)

        btn_elimina = QPushButton("Elimina Utente Selezionato")
        btn_elimina.setMinimumHeight(35)
        btn_elimina.clicked.connect(self.elimina_utente)
        btn_layout.addWidget(btn_elimina)

        layout.addLayout(btn_layout)
        widget.setLayout(layout)
        return widget

    def aggiorna_tabella_utenti(self):
        try:
            tutti_utenti = self.gestore_utenti.visualizzaUtenti()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            return

        testo_ricerca = self.input_cerca_utente.text().strip().lower()
        filtro_ruolo = self.combo_filtro_ruolo_utente.currentData()
        filtro_reparto = self.combo_filtro_reparto_utente.currentData()

        self.lista_utenti_filtrata = []
        for u in tutti_utenti:
            if testo_ricerca:
                testo_utente = f"{u.nome} {u.cognome} {u.username}".lower()
                if testo_ricerca not in testo_utente:
                    continue

            if filtro_ruolo is not None and u.ruolo != filtro_ruolo:
                continue

            if filtro_reparto != "TUTTI" and u.reparto != filtro_reparto:
                continue

            self.lista_utenti_filtrata.append(u)

        self.tabella_utenti.setRowCount(0)
        for riga, u in enumerate(self.lista_utenti_filtrata):
            self.tabella_utenti.insertRow(riga)
            reparto = u.reparto.value if u.reparto else "-"
            valori = [f"{u.nome} {u.cognome}", u.username, u.ruolo.value, reparto]
            for col, testo in enumerate(valori):
                item = crea_cella(testo, centrato=True)
                applica_colore_neutro(item, riga=riga)
                self.tabella_utenti.setItem(riga, col, item)

        self.tabella_utenti.adatta_colonne()

    def mostra_dettagli_utente(self, riga, _colonna):
        """RF-1.5: Mostra i dettagli del singolo utente."""
        if riga < 0 or riga >= len(self.lista_utenti_filtrata):
            return
        u = self.lista_utenti_filtrata[riga]
        campi = [
            ("ID Utente", f"#{u.id}"),
            ("Nome", u.nome),
            ("Cognome", u.cognome),
            ("Username", u.username),
            ("Ruolo", u.ruolo.value),
            ("Reparto", u.reparto.value if u.reparto else "Nessuno"),
        ]
        DialogDettagli(f"Dettagli Utente: {u.username}", campi, self).exec_()

    def _ottieni_utente_selezionato(self):
        riga = self.tabella_utenti.currentRow()
        if riga < 0 or riga >= len(self.lista_utenti_filtrata):
            QMessageBox.warning(self, "Attenzione", "Seleziona prima un utente dalla tabella.")
            return None
        return self.lista_utenti_filtrata[riga]

    def registra_utente(self):
        dialog = DialogUtente(parent=self)

        def salva():
            self.gestore_utenti.registraUtente(
                dialog.input_nome.text(),
                dialog.input_cognome.text(),
                dialog.input_username.text(),
                dialog.input_password.text(),
                dialog.combo_ruolo.currentData(),
                dialog.combo_reparto.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_tabella_utenti()

    def modifica_utente(self):
        utente = self._ottieni_utente_selezionato()
        if utente is None:
            return
        dialog = DialogUtente(utente=utente, parent=self)

        def salva():
            self.gestore_utenti.modificaUtente(
                utente.id,
                dialog.input_nome.text(),
                dialog.input_cognome.text(),
                dialog.input_username.text(),
                dialog.input_password.text(),
                dialog.combo_ruolo.currentData(),
                dialog.combo_reparto.currentData(),
            )

        dialog.imposta_azione_salvataggio(salva)
        if dialog.exec_() == QDialog.Accepted:
            self.aggiorna_tabella_utenti()

    def elimina_utente(self):
        utente = self._ottieni_utente_selezionato()
        if utente is None:
            return

        utente_loggato = GestoreUtenti.utente_loggato
        if utente_loggato is not None and utente.id == utente_loggato.id:
            QMessageBox.warning(self, "Errore", "Non puoi eliminare l'account con cui sei attualmente loggato.")
            return

        risposta = QMessageBox.question(
            self,
            "Conferma Eliminazione",
            f"Sei sicuro di voler eliminare l'utente '{utente.username}'?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if risposta == QMessageBox.Yes:
            try:
                self.gestore_utenti.eliminaUtente(utente.id)
                self.aggiorna_tabella_utenti()
            except Exception as e:
                QMessageBox.warning(self, "Errore", str(e))