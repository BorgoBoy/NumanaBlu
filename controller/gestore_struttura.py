from database import session
from model.enums import StatoLuogo, Reparto, PrioritaTicket, Ruoli
from model.struttura import Luogo
from model.lavori import Ticket
from controller.gestore_utenti import GestoreUtenti


class GestoreStruttura:
    def _verifica_permessi(self, ruoli_ammessi):
        """Verifica che ci sia un utente loggato con ruolo autorizzato."""
        utente = GestoreUtenti.utente_loggato
        if utente is None:
            raise PermissionError("Devi effettuare il login per eseguire questa operazione.")
        if utente.ruolo not in ruoli_ammessi:
            raise PermissionError("Non hai i permessi necessari per eseguire questa operazione.")
        return utente

    def aggiungiLuogo(self, nome, descrizione, tipo):
        """Crea un nuovo luogo verificando che il nome non sia già presente."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE])

        if not nome or not nome.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Nome e descrizione del luogo sono campi obbligatori.")

        nome = nome.strip()
        descrizione = descrizione.strip()

        luogo_esistente = session.query(Luogo).filter_by(nome=nome).first()
        if luogo_esistente is not None:
            raise ValueError(f"Esiste già un luogo con il nome '{nome}'.")

        try:
            Luogo.aggiungiLuogo(nome, descrizione, tipo)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def modificaLuogo(self, id, nome, descrizione, tipo):
        """Modifica nome, descrizione e tipo di un luogo esistente."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE])

        if not nome or not nome.strip() or not descrizione or not descrizione.strip():
            raise ValueError("Nome e descrizione del luogo sono campi obbligatori.")

        nome = nome.strip()
        descrizione = descrizione.strip()

        luogo = session.query(Luogo).filter_by(id=id).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{id}'.")

        # Controlla che il nuovo nome non sia già usato da un altro luogo
        luogo_stesso_nome = session.query(Luogo).filter_by(nome=nome).first()
        if luogo_stesso_nome is not None and luogo_stesso_nome.id != id:
            raise ValueError(f"Esiste già un altro luogo con il nome '{nome}'.")

        try:
            Luogo.modificaLuogo(id, nome, descrizione, tipo, luogo.getStato())
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def eliminaLuogo(self, id):
        """Elimina un luogo e i dati collegati solo se non è nello stato OCCUPATO."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE])

        luogo = session.query(Luogo).filter_by(id=id).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{id}'.")

        if luogo.getStato() == StatoLuogo.OCCUPATO:
            raise ValueError(f"Non è possibile eliminare il luogo '{luogo.nome}' perché è attualmente occupato.")

        try:
            Luogo.rimuoviLuogo(id)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def visualizzaLuoghi(self):
        """Restituisce la lista completa dei luoghi del resort."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST, Ruoli.OPERATORE])
        return session.query(Luogo).all()

    def cambiaStatoLuogo(self, id, nuovoStato):
        """Gestisce l'assegnazione (LIBERO -> OCCUPATO) e il rilascio (OCCUPATO -> IN_PULIZIA con creazione Ticket Pulizie)."""
        utente = self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST])

        luogo = session.query(Luogo).filter_by(id=id).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{id}'.")

        if nuovoStato == StatoLuogo.OCCUPATO:
            if luogo.getStato() != StatoLuogo.LIBERO:
                raise ValueError(f"Non è possibile assegnare il luogo '{luogo.nome}' perché non è libero.")
        elif nuovoStato == StatoLuogo.IN_PULIZIA:
            if luogo.getStato() != StatoLuogo.OCCUPATO:
                raise ValueError(f"Non è possibile rilasciare il luogo '{luogo.nome}' perché non è occupato.")
        else:
            raise ValueError("Stato richiesto non valido per questa operazione.")

        try:
            if nuovoStato == StatoLuogo.OCCUPATO:
                luogo.setStato(StatoLuogo.OCCUPATO)
            elif nuovoStato == StatoLuogo.IN_PULIZIA:
                luogo.setStato(StatoLuogo.IN_PULIZIA)
                Ticket.aggiungiTicket(
                    titolo=f"Pulizia post-rilascio: {luogo.nome}",
                    descrizione=f"Pulizia del luogo '{luogo.nome}' dopo il rilascio.",
                    luogo=luogo,
                    reparto=Reparto.PULIZIE,
                    priorita=PrioritaTicket.NORMALE,
                    creatore=utente,
                    isFastTrack=False,
                )
                luogo.aggiornaStatoLuogo()

            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e

    def ricalcolaStatoLuogo(self, idLuogo):
        """Ricalcola e aggiorna lo stato del luogo in base ai ticket attivi."""
        self._verifica_permessi([Ruoli.AMMINISTRATORE, Ruoli.RECEPTIONIST, Ruoli.OPERATORE])

        luogo = session.query(Luogo).filter_by(id=idLuogo).first()
        if luogo is None:
            raise ValueError(f"Non esiste un luogo con l'ID '{idLuogo}'.")

        try:
            luogo.aggiornaStatoLuogo()
            session.commit()
            return luogo.getStato()
        except Exception as e:
            session.rollback()
            raise e
