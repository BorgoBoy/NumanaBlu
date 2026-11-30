import sys
from PyQt5.QtWidgets import QApplication
from database import init_db
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_segnalazioni_modelli import GestoreSegnalazioniModelli
from view.main_window import MainWindow


def main():
    # Inizializzazione database SQLite
    init_db()

    # Creazione Amministratore di default al primo avvio
    gestore_utenti = GestoreUtenti()
    gestore_utenti.inizializzaAdmin()

    # Generazione automatica ticket da modelli scaduti
    gestore_modelli = GestoreSegnalazioniModelli()
    gestore_modelli.generaTicketAutomatici()

    print("Sistema NumanaBlu avviato correttamente. Database inizializzato.")

    # Avvio interfaccia grafica PyQt5
    app = QApplication(sys.argv)
    finestra = MainWindow()
    finestra.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
