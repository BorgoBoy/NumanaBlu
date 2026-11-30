from datetime import datetime, timedelta
from database import session
from model.enums import Frequenza, StatoLuogo, Ruoli
from model.struttura import Luogo
from model.lavori import Segnalazione, ModelloTicket, Ticket
from controller.gestore_utenti import GestoreUtenti


class GestoreSegnalazioniModelli:
    def _verifica_permessi(self, ruoli_ammessi):
        """Verifica che ci sia un utente loggato con ruolo autorizzato."""
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            raise PermissionError("Devi effettuare il login per eseguire questa operazione.")
        if utente.ruolo not in ruoli_ammessi:
            raise PermissionError("Non hai i permessi necessari per eseguire questa operazione.")
        return utente

    def inviaSegnalazione(self, idLuogo, descrizione):
        """Invia una nuova segnalazione su qualsiasi luogo senza modificarne lo stato."""
        utente = self._verifica_permessi([Ruoli.OPERATORE])

        if not descrizione or not descrizione.strip():
            raise ValueError("La descrizione della segnalazione è obbligatoria.")

        descrizione = descrizione.strip()

        luogo = session.query(Luogo).filter_by(id=idLuogo).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{idLuogo}'.")

        try:
            Segnalazione.aggiungiSegnalazione(descrizione, luogo, utente)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def visualizzaSegnalazioni(self):
        """Restituisce la lista delle segnalazioni aperte."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])
        return session.query(Segnalazione).filter_by(aperta=True).all()

    def convertiSegnalazione(self, id, reparto, priorita):
        """Converte una segnalazione aperta in Ticket e aggiorna lo stato del luogo se non OCCUPATO."""
        utente = self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        segnalazione = session.query(Segnalazione).filter_by(id=id, aperta=True).first()
        if segnalazione is None:
            raise ValueError(f"Non esiste una segnalazione aperta con l'ID '{id}'.")

        try:
            ticket = Segnalazione.convertiSegnalazione(id, reparto, priorita)
            if ticket is not None:
                ticket.creatore = utente

            if segnalazione.luogo and segnalazione.luogo.verificaStatoLuogo() != StatoLuogo.OCCUPATO:
                segnalazione.luogo.aggiornaStatoLuogo()

            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def eliminaSegnalazione(self, id):
        """Elimina una segnalazione dal sistema."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        segnalazione = session.query(Segnalazione).filter_by(id=id).first()
        if segnalazione is None:
            raise ValueError(f"Non esiste una segnalazione con l'ID '{id}'.")

        try:
            Segnalazione.rimuoviSegnalazione(id)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def creaModello(self, titolo, descrizione, idLuogo, reparto, priorita, frequenza, data):
        """Crea un modello di ticket ricorrente con frequenza e data di prossima esecuzione."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        if not titolo or not titolo.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Titolo e descrizione del modello sono campi obbligatori.")
        if data is None:
            raise ValueError("La data di prossima esecuzione è obbligatoria.")

        titolo = titolo.strip()
        descrizione = descrizione.strip()

        luogo = session.query(Luogo).filter_by(id=idLuogo).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{idLuogo}'.")

        try:
            ModelloTicket.aggiungiModello(
                titolo=titolo,
                descrizione=descrizione,
                luogo=luogo,
                reparto=reparto,
                priorita=priorita,
                frequenza=frequenza,
                dataProssimaEsecuzione=data,
            )
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def modificaModello(self, id, titolo, descrizione, idLuogo, reparto, priorita, frequenza, data):
        """Modifica i dati e le regole temporali di un modello di ticket esistente."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        if not titolo or not titolo.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Titolo e descrizione del modello sono campi obbligatori.")
        if data is None:
            raise ValueError("La data di prossima esecuzione è obbligatoria.")

        titolo = titolo.strip()
        descrizione = descrizione.strip()

        modello = session.query(ModelloTicket).filter_by(id=id).first()
        if modello is None:
            raise ValueError(f"Non esiste un modello di ticket con l'ID '{id}'.")

        luogo = session.query(Luogo).filter_by(id=idLuogo).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{idLuogo}'.")

        try:
            ModelloTicket.modificaModello(
                id=id,
                titolo=titolo,
                descrizione=descrizione,
                luogo=luogo,
                reparto=reparto,
                priorita=priorita,
                frequenza=frequenza,
                dataProssimaEsecuzione=data,
            )
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def eliminaModello(self, id):
        """Elimina un modello di ticket lasciando invariati i ticket già generati."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        modello = session.query(ModelloTicket).filter_by(id=id).first()
        if modello is None:
            raise ValueError(f"Non esiste un modello di ticket con l'ID '{id}'.")

        try:
            ModelloTicket.rimuoviModello(id)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def visualizzaModelli(self):
        """Restituisce la lista dei modelli di ticket presenti."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])
        return session.query(ModelloTicket).all()

    def generaTicketAutomatici(self):
        """Controlla i modelli scaduti all'avvio/login e genera i ticket per i luoghi non OCCUPATI."""
        modelliAttivi = ModelloTicket.controllaModelli()
        now = datetime.now()
        ticket_generati = 0

        try:
            for modello in modelliAttivi:
                if modello.getDataProssimaEsecuzione() <= now:
                    # Se il luogo è OCCUPATO, la generazione e il ricalcolo scadenza vengono posticipati
                    if modello.luogo and modello.luogo.verificaStatoLuogo() != StatoLuogo.OCCUPATO:
                        Ticket.aggiungiTicket(
                            titolo=modello.titolo,
                            descrizione=modello.descrizione,
                            luogo=modello.luogo,
                            reparto=modello.reparto,
                            priorita=modello.priorita,
                            creatore=None,
                            isFastTrack=False,
                        )
                        modello.luogo.aggiornaStatoLuogo()

                        if modello.frequenza == Frequenza.GIORNALIERA:
                            delta = timedelta(days=1)
                        elif modello.frequenza == Frequenza.SETTIMANALE:
                            delta = timedelta(weeks=1)
                        else:
                            delta = timedelta(days=30)

                        nuova_data = modello.getDataProssimaEsecuzione()
                        while nuova_data <= now:
                            nuova_data += delta

                        modello.setInfoModello(nuova_data)
                        ticket_generati += 1

            session.commit()
            return ticket_generati
        except Exception as e:
            session.rollback()
            raise e
