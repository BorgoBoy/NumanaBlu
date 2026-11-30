from database import session
from model.enums import Ruoli, StatoTicket
from model.utente import Utente
from model.lavori import Ticket, Segnalazione


class GestoreUtenti:
    utente_loggato = None

    def _verifica_permessi(self, ruoli_ammessi):
        """Verifica che ci sia un utente loggato con ruolo autorizzato."""
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            raise PermissionError("Devi effettuare il login per eseguire questa operazione.")
        if utente.ruolo not in ruoli_ammessi:
            raise PermissionError("Non hai i permessi necessari per eseguire questa operazione.")
        return utente

    def inizializzaAdmin(self):
        """Crea un account Amministratore di default se il DB è vuoto."""
        if session.query(Utente).first() is None:
            try:
                Utente.aggiungiUtente(
                    nome="Admin",
                    cognome="Default",
                    username="admin",
                    password="admin123",
                    ruolo=Ruoli.AMMINISTRATORE,
                    reparto=None,
                )
                session.commit()
            except Exception as e:
                session.rollback()
                raise e

    def login(self, username, password):
        """Autentica l'utente e salva il profilo in GestoreUtenti.utente_loggato."""
        if not username or not password or not username.strip() or not password.strip():
            raise ValueError("Username e password sono obbligatori.")

        username = username.strip()
        password = password.strip()

        if Utente.login(username, password):
            utente = session.query(Utente).filter_by(username=username).first()
            GestoreUtenti.utente_loggato = utente
            return True
        return False

    def logout(self):
        """Disconnette l'utente corrente."""
        GestoreUtenti.utente_loggato = None

    def registraUtente(self, nome, cognome, username, password, ruolo, reparto):
        """Crea un nuovo utente verificando che lo username non sia duplicato."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE])

        if not nome or not cognome or not username or not password:
            raise ValueError("Nome, cognome, username e password sono campi obbligatori.")

        nome = nome.strip()
        cognome = cognome.strip()
        username = username.strip()
        password = password.strip()

        if not nome or not cognome or not username or not password:
            raise ValueError("Nome, cognome, username e password sono campi obbligatori.")

        # Il reparto è obbligatorio per gli Operatori, mentre è nullo per Admin e Receptionist
        if ruolo == Ruoli.OPERATORE and reparto is None:
            raise ValueError("Per il ruolo Operatore è obbligatorio specificare il reparto (Pulizie o Manutenzione).")
        if ruolo != Ruoli.OPERATORE:
            reparto = None

        if session.query(Utente).filter_by(username=username).first() is not None:
            raise ValueError(f"Esiste già un utente con lo username '{username}'.")

        try:
            Utente.aggiungiUtente(nome, cognome, username, password, ruolo, reparto)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def modificaUtente(self, id, nome, cognome, username, password, ruolo, reparto):
        """Modifica i dati di un utente esistente."""
        utente_corrente = self._verifica_permessi([Ruoli.AMMINISTRATORE])

        if not nome or not cognome or not username:
            raise ValueError("Nome, cognome e username sono campi obbligatori.")

        nome = nome.strip()
        cognome = cognome.strip()
        username = username.strip()
        password = password.strip() if password else ""

        if not nome or not cognome or not username:
            raise ValueError("Nome, cognome e username sono campi obbligatori.")

        if ruolo == Ruoli.OPERATORE and reparto is None:
            raise ValueError("Per il ruolo Operatore è obbligatorio specificare il reparto (Pulizie o Manutenzione).")
        if ruolo != Ruoli.OPERATORE:
            reparto = None

        utente = session.query(Utente).filter_by(id=id).first()
        if utente is None:
            raise ValueError(f"Non esiste un utente con l'ID '{id}'.")

        if utente.id == utente_corrente.id and ruolo != Ruoli.AMMINISTRATORE:
            raise ValueError("Non puoi rimuovere il ruolo di Amministratore dall'account con cui sei attualmente loggato.")

        utente_stesso_username = session.query(Utente).filter_by(username=username).first()
        if utente_stesso_username is not None and utente_stesso_username.id != id:
            raise ValueError(f"Esiste già un altro utente con lo username '{username}'.")

        try:
            if ruolo != Ruoli.OPERATORE or utente.reparto != reparto:
                ticket_assegnati = session.query(Ticket).filter_by(utenteAssegnato_id=id).all()
                for t in ticket_assegnati:
                    if t.stato == StatoTicket.IN_LAVORAZIONE:
                        t.utenteAssegnato = None
                        t.stato = StatoTicket.APERTO

            Utente.modificaUtente(id, nome, cognome, username, password, ruolo, reparto)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def eliminaUtente(self, id):
        """Elimina un utente dal database."""
        utente_corrente = self._verifica_permessi([Ruoli.AMMINISTRATORE])

        utente = session.query(Utente).filter_by(id=id).first()
        if utente is None:
            raise ValueError(f"Non esiste un utente con l'ID '{id}'.")

        if utente.id == utente_corrente.id:
            raise ValueError("Non puoi eliminare l'account con cui sei attualmente loggato.")

        try:
            # Libera eventuali ticket presi in carico dall'utente eliminato
            ticket_assegnati = session.query(Ticket).filter_by(utenteAssegnato_id=id).all()
            for t in ticket_assegnati:
                t.utenteAssegnato = None
                if t.stato == StatoTicket.IN_LAVORAZIONE:
                    t.stato = StatoTicket.APERTO

            ticket_creati = session.query(Ticket).filter_by(creatore_id=id).all()
            for t in ticket_creati:
                t.creatore = None

            segnalazioni_create = session.query(Segnalazione).filter_by(creatore_id=id).all()
            for s in segnalazioni_create:
                s.creatore = None

            Utente.rimuoviUtente(id)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def visualizzaUtenti(self):
        """Restituisce la lista di tutti gli utenti."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE])
        return session.query(Utente).all()
