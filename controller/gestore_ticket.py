from datetime import datetime
from database import session
from model.enums import PrioritaTicket, StatoTicket, StatoLuogo, Ruoli
from model.struttura import Luogo
from model.lavori import Ticket
from controller.gestore_utenti import GestoreUtenti


class GestoreTicket:
    def _verifica_permessi(self, ruoli_ammessi):
        """Verifica che ci sia un utente loggato con ruolo autorizzato."""
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            raise PermissionError("Devi effettuare il login per eseguire questa operazione.")
        if utente.ruolo not in ruoli_ammessi:
            raise PermissionError("Non hai i permessi necessari per eseguire questa operazione.")
        return utente

    def creaTicket(self, titolo, descrizione, idLuogo, reparto, priorita):
        """Crea un ticket e aggiorna lo stato del luogo se non è OCCUPATO."""
        utente = self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        if not titolo or not titolo.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Titolo e descrizione del ticket sono campi obbligatori.")

        luogo = session.query(Luogo).filter_by(id=idLuogo).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{idLuogo}'.")

        try:
            Ticket.aggiungiTicket(
                titolo=titolo.strip(),
                descrizione=descrizione.strip(),
                luogo=luogo,
                reparto=reparto,
                priorita=priorita,
                creatore=utente,
                isFastTrack=False,
            )

            # Aggiorna lo stato del luogo se non è occupato
            if luogo.verificaStatoLuogo() != StatoLuogo.OCCUPATO:
                luogo.aggiornaStatoLuogo()

            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def modificaTicket(self, id, titolo, descrizione, reparto, priorita, stato):
        """Modifica i dati e lo stato di un ticket e ricalcola lo stato del luogo."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        if not titolo or not titolo.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Titolo e descrizione del ticket sono campi obbligatori.")

        ticket = session.query(Ticket).filter_by(id=id).first()
        if ticket is None:
            raise ValueError(f"Non esiste un ticket con l'ID '{id}'.")

        if stato == StatoTicket.IN_LAVORAZIONE and ticket.utenteAssegnato is None:
            raise ValueError("Non puoi impostare lo stato 'In Lavorazione' senza un operatore assegnato.")

        try:
            # Se cambia il reparto e l'operatore assegnato appartiene all'altro reparto, lo sgancia
            if ticket.utenteAssegnato is not None and ticket.utenteAssegnato.reparto != reparto:
                ticket.utenteAssegnato = None
                if stato == StatoTicket.IN_LAVORAZIONE:
                    stato = StatoTicket.APERTO

            Ticket.modificaTicket(
                id=id,
                titolo=titolo.strip(),
                descrizione=descrizione.strip(),
                reparto=reparto,
                priorita=priorita,
                stato=stato,
            )

            # Aggiorna coerentemente i campi collegati allo stato
            if stato == StatoTicket.APERTO:
                ticket.motivazioneSospensione = None
                ticket.utenteAssegnato = None
                ticket.dataCompletamento = None
            elif stato == StatoTicket.IN_LAVORAZIONE:
                ticket.motivazioneSospensione = None
                ticket.dataCompletamento = None
            elif stato == StatoTicket.SOSPESO:
                ticket.utenteAssegnato = None
                ticket.dataCompletamento = None
            elif stato == StatoTicket.COMPLETATO:
                if ticket.dataCompletamento is None:
                    ticket.dataCompletamento = datetime.now()

            ticket.luogo.aggiornaStatoLuogo()
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def eliminaTicket(self, id):
        """Elimina un ticket e ricalcola lo stato del luogo associato."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        ticket = session.query(Ticket).filter_by(id=id).first()
        if ticket is None:
            raise ValueError(f"Non esiste un ticket con l'ID '{id}'.")

        luogo = ticket.luogo

        try:
            Ticket.rimuoviTicket(id)
            luogo.aggiornaStatoLuogo()
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def visualizzaTicket(self):
        """Restituisce tutti i ticket per Admin/Reception, o quelli del reparto ordinati per priorità per l'Operatore."""
        utente = self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST, Ruoli.OPERATORE])

        if utente.ruolo == Ruoli.AMMINISTRATORE or utente.ruolo == Ruoli.RECEPTIONIST:
            return session.query(Ticket).all()

        # L'Operatore vede i ticket del proprio reparto ordinati per priorità (URGENTE -> ALTA -> NORMALE)
        ticket_reparto = session.query(Ticket).filter_by(reparto=utente.reparto).all()

        ticket_ordinati_priorita = []
        priorita_in_ordine = [PrioritaTicket.URGENTE, PrioritaTicket.ALTA, PrioritaTicket.NORMALE]
        for priorita_corrente in priorita_in_ordine:
            for t in ticket_reparto:
                if t.priorita == priorita_corrente:
                    ticket_ordinati_priorita.append(t)

        in_lavorazione_miei = []
        aperti_disponibili = []
        altri_attivi_reparto = []
        completati = []

        for t in ticket_ordinati_priorita:
            if t.stato == StatoTicket.IN_LAVORAZIONE and t.utenteAssegnato_id == utente.id:
                in_lavorazione_miei.append(t)
            elif t.stato == StatoTicket.APERTO:
                aperti_disponibili.append(t)
            elif t.stato == StatoTicket.COMPLETATO:
                completati.append(t)
            else:
                altri_attivi_reparto.append(t)

        return in_lavorazione_miei + aperti_disponibili + altri_attivi_reparto + completati

    def cambiaStatoTicket(self, id, stato, motivazione=""):
        """Permette all'Operatore la presa in carico, sospensione (con motivazione) o completamento del ticket."""
        utente = self._verifica_permessi([Ruoli.OPERATORE])

        ticket = session.query(Ticket).filter_by(id=id).first()
        if ticket is None:
            raise ValueError(f"Non esiste un ticket con l'ID '{id}'.")

        if ticket.reparto != utente.reparto:
            raise PermissionError("Non puoi modificare un ticket di un altro reparto.")

        if stato == StatoTicket.IN_LAVORAZIONE:
            if ticket.getStato() != StatoTicket.APERTO:
                raise ValueError("Solo i ticket in stato APERTO possono essere presi in carico.")

        elif stato == StatoTicket.SOSPESO:
            if ticket.getStato() != StatoTicket.IN_LAVORAZIONE:
                raise ValueError("Solo i ticket IN_LAVORAZIONE possono essere sospesi.")
            if ticket.utenteAssegnato_id != utente.id:
                raise PermissionError("Puoi sospendere solo i ticket che hai preso in carico.")
            if not motivazione or not motivazione.strip():
                raise ValueError("È obbligatorio inserire una motivazione per sospendere il ticket.")

        elif stato == StatoTicket.COMPLETATO:
            if ticket.getStato() != StatoTicket.IN_LAVORAZIONE:
                raise ValueError("Solo i ticket IN_LAVORAZIONE possono essere completati.")
            if ticket.utenteAssegnato_id != utente.id:
                raise PermissionError("Puoi completare solo i ticket che hai preso in carico.")

        else:
            raise ValueError("Stato richiesto non valido per l'Operatore.")

        try:
            if stato == StatoTicket.IN_LAVORAZIONE:
                ticket.stato = StatoTicket.IN_LAVORAZIONE
                ticket.utenteAssegnato = utente

            elif stato == StatoTicket.SOSPESO:
                ticket.stato = StatoTicket.SOSPESO
                ticket.motivazioneSospensione = motivazione.strip()
                ticket.utenteAssegnato = None

            elif stato == StatoTicket.COMPLETATO:
                ticket.stato = StatoTicket.COMPLETATO
                ticket.dataCompletamento = datetime.now()
                ticket.luogo.aggiornaStatoLuogo()

            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def registraFastTrack(self, titolo, descrizione, idLuogo, stato):
        """Crea un ticket urgente auto-assegnato all'Operatore (IN_LAVORAZIONE o COMPLETATO) su un luogo non OCCUPATO."""
        utente = self._verifica_permessi([Ruoli.OPERATORE])

        if not titolo or not titolo.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Titolo e descrizione sono obbligatori.")

        if stato != StatoTicket.IN_LAVORAZIONE and stato != StatoTicket.COMPLETATO:
            raise ValueError("Un intervento Fast-Track può essere solo IN_LAVORAZIONE o COMPLETATO.")

        luogo = session.query(Luogo).filter_by(id=idLuogo).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{idLuogo}'.")

        if luogo.verificaStatoLuogo() == StatoLuogo.OCCUPATO:
            raise ValueError(f"Il luogo '{luogo.nome}' è occupato: invia una segnalazione alla Reception.")

        try:
            ticket = Ticket.aggiungiTicket(
                titolo=titolo.strip(),
                descrizione=descrizione.strip(),
                luogo=luogo,
                reparto=utente.reparto,
                priorita=PrioritaTicket.URGENTE,
                creatore=utente,
                isFastTrack=True,
            )
            ticket.stato = stato
            ticket.utenteAssegnato = utente

            if stato == StatoTicket.COMPLETATO:
                ticket.dataCompletamento = datetime.now()

            luogo.aggiornaStatoLuogo()
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
