from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QStackedWidget,
    QLabel,
    QPushButton,
)

from model.enums import Ruoli
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_segnalazioni_modelli import GestoreSegnalazioniModelli
from view.login_view import LoginView
from view.admin_reception_view import AdminReceptionView
from view.operatore_view import OperatoreView
from view.style import is_tema_scuro, applica_tema, rileva_tema_scuro_sistema


class MainWindow(QMainWindow):
    """Finestra principale dell'applicazione NumanaBlu."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NumanaBlu - Gestionale Resort")
        self.resize(1180, 720)

        # Rileva automaticamente se il PC è in Dark Mode o Light Mode e applica il tema
        scuro_di_sistema = rileva_tema_scuro_sistema()
        applica_tema(scuro_di_sistema)

        self.gestore_utenti = GestoreUtenti()
        self.gestore_segnalazioni = GestoreSegnalazioniModelli()
        self.init_ui()

    def init_ui(self):
        contenitore = QWidget()
        layout_principale = QVBoxLayout()

        # Barra superiore (Utente connesso + Switch Tema Chiaro/Scuro + Logout)
        barra_superiore = QHBoxLayout()

        self.lbl_info_utente = QLabel("Non autenticato")
        self.lbl_info_utente.setStyleSheet("font-weight: bold; font-size: 14px;")
        barra_superiore.addWidget(self.lbl_info_utente)

        barra_superiore.addStretch()

        testo_bottone_tema = "Passa a Tema Chiaro" if is_tema_scuro() else "Passa a Tema Scuro"
        self.btn_tema = QPushButton(testo_bottone_tema)
        self.btn_tema.clicked.connect(self.cambia_tema_grafica)
        barra_superiore.addWidget(self.btn_tema)

        self.btn_logout = QPushButton("Logout (Disconnetti)")
        self.btn_logout.clicked.connect(self.esegui_logout)
        self.btn_logout.setVisible(False)
        barra_superiore.addWidget(self.btn_logout)

        layout_principale.addLayout(barra_superiore)

        # QStackedWidget centrale per alternare le schermate
        self.stack = QStackedWidget()

        self.vista_login = LoginView(self.gestore_utenti, self.gestisci_login_riuscito)
        self.vista_admin_reception = AdminReceptionView()
        self.vista_operatore = OperatoreView()

        self.stack.addWidget(self.vista_login)
        self.stack.addWidget(self.vista_admin_reception)
        self.stack.addWidget(self.vista_operatore)

        layout_principale.addWidget(self.stack)

        contenitore.setLayout(layout_principale)
        self.setCentralWidget(contenitore)

    def gestisci_login_riuscito(self):
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            return

        # RF-5.3: Controlla i modelli scaduti anche ad ogni login
        try:
            self.gestore_segnalazioni.generaTicketAutomatici()
        except Exception:
            pass

        dettaglio_reparto = f" | Reparto: {utente.reparto.value}" if utente.reparto else ""
        self.lbl_info_utente.setText(
            f"Utente connesso: {utente.nome} {utente.cognome} ({utente.username}) | Ruolo: {utente.ruolo.value}{dettaglio_reparto}"
        )
        self.btn_logout.setVisible(True)

        # RNF-1.1 e RF-1.8: Mostra la vista dedicata in base al ruolo
        if utente.ruolo == Ruoli.OPERATORE:
            self.vista_operatore.aggiorna_dati()
            self.stack.setCurrentWidget(self.vista_operatore)
        else:
            self.vista_admin_reception.configura_per_ruolo()
            self.stack.setCurrentWidget(self.vista_admin_reception)

    def esegui_logout(self):
        """RF-1.7: Disconnette l'utente corrente e riporta alla schermata di login col focus su username."""
        self.gestore_utenti.logout()
        self.lbl_info_utente.setText("Non autenticato")
        self.btn_logout.setVisible(False)
        self.stack.setCurrentWidget(self.vista_login)
        self.vista_login.input_username.setFocus()

    def cambia_tema_grafica(self):
        """Alterna tra Light Mode e Dark Mode ricolorando automaticamente tutte le tabelle."""
        nuovo_scuro = not is_tema_scuro()
        applica_tema(nuovo_scuro)

        if nuovo_scuro:
            self.btn_tema.setText("Passa a Tema Chiaro")
        else:
            self.btn_tema.setText("Passa a Tema Scuro")

        if GestoreUtenti.utente_loggato is not None:
            if GestoreUtenti.utente_loggato.ruolo == Ruoli.OPERATORE:
                self.vista_operatore.aggiorna_dati()
            else:
                self.vista_admin_reception.aggiorna_dati()