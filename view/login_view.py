from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
)
from PyQt5.QtCore import Qt


class LoginView(QWidget):
    """RF-1.6: Schermata di autenticazione utente."""

    def __init__(self, gestore_utenti, callback_login_riuscito):
        super().__init__()
        self.gestore_utenti = gestore_utenti
        self.callback_login_riuscito = callback_login_riuscito
        self.init_ui()

    def init_ui(self):
        layout_principale = QVBoxLayout()
        layout_principale.setAlignment(Qt.AlignCenter)

        titolo = QLabel("NumanaBlu - Gestionale Resort")
        titolo.setStyleSheet("font-size: 22px; font-weight: bold; margin-bottom: 8px;")
        titolo.setAlignment(Qt.AlignCenter)
        layout_principale.addWidget(titolo)

        sottotitolo = QLabel("Inserisci le tue credenziali per accedere")
        sottotitolo.setAlignment(Qt.AlignCenter)
        sottotitolo.setStyleSheet("margin-bottom: 15px;")
        layout_principale.addWidget(sottotitolo)

        form_layout = QFormLayout()

        self.input_username = QLineEdit()
        self.input_username.setPlaceholderText("Inserisci l'username")
        self.input_username.setMinimumWidth(260)
        form_layout.addRow("Username:", self.input_username)

        self.input_password = QLineEdit()
        self.input_password.setPlaceholderText("Inserisci la password")
        self.input_password.setEchoMode(QLineEdit.Password)
        self.input_password.setMinimumWidth(260)
        form_layout.addRow("Password:", self.input_password)

        layout_principale.addLayout(form_layout)

        self.btn_login = QPushButton("Accedi")
        self.btn_login.setMinimumHeight(38)
        self.btn_login.clicked.connect(self.esegui_login)
        layout_principale.addWidget(self.btn_login)

        self.input_username.returnPressed.connect(self.esegui_login)
        self.input_password.returnPressed.connect(self.esegui_login)
        self.setLayout(layout_principale)

    def showEvent(self, event):
        """Posiziona sempre il focus sul campo username all'apertura della schermata."""
        super().showEvent(event)
        self.input_username.setFocus()

    def esegui_login(self):
        username = self.input_username.text()
        password = self.input_password.text()

        try:
            autenticato = self.gestore_utenti.login(username, password)
            if autenticato:
                self.input_username.clear()
                self.input_password.clear()
                self.callback_login_riuscito()
            else:
                QMessageBox.warning(self, "Accesso Negato", "Credenziali non valide. Riprova.")
                self.input_password.clear()
                self.input_username.setFocus()
                self.input_username.selectAll()
        except Exception as e:
            QMessageBox.warning(self, "Errore", str(e))
            if not username.strip():
                self.input_username.setFocus()
            else:
                self.input_password.setFocus()