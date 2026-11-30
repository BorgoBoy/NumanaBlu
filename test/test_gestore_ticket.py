import unittest

import database
from model.enums import Ruoli, Reparto, TipoLuogo, StatoLuogo, PrioritaTicket, StatoTicket
from model.struttura import Luogo
from model.lavori import Ticket
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_struttura import GestoreStruttura
from controller.gestore_ticket import GestoreTicket
from test.base_test import BaseTest


class TestGestoreTicket(BaseTest):

    def setUp(self):
        super().setUp()
        self.gestore_utenti = GestoreUtenti()
        self.gestore_struttura = GestoreStruttura()
        self.gestore_ticket = GestoreTicket()

        self.gestore_utenti.inizializzaAdmin()
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Elena", "Bianchi", "reception", "rec123", Ruoli.RECEPTIONIST, None
        )
        self.gestore_utenti.registraUtente(
            "Marco", "Gialli", "op_man", "man123", Ruoli.OPERATORE, Reparto.MANUTENZIONE
        )
        self.gestore_utenti.registraUtente(
            "Sara", "Rosa", "op_pul", "pul123", Ruoli.OPERATORE, Reparto.PULIZIE
        )
        self.gestore_struttura.aggiungiLuogo("Camera 201", "Camera doppia", TipoLuogo.ALLOGGIO)
        self.luogo = database.session.query(Luogo).filter_by(nome="Camera 201").first()
        self.gestore_utenti.logout()

    def test_crea_ticket(self):
        self.gestore_utenti.login("reception", "rec123")
        reception_id = GestoreUtenti.utente_loggato.id

        esito = self.gestore_ticket.creaTicket(
            "Climatizzatore rotto", "Non raffredda", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.URGENTE
        )
        self.assertTrue(esito)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_MANUTENZIONE)

        ticket = database.session.query(Ticket).first()
        self.assertEqual(ticket.stato, StatoTicket.APERTO)
        self.assertEqual(ticket.creatore_id, reception_id)
        self.assertIsNotNone(ticket.dataCreazione)
        self.assertIsNone(ticket.dataCompletamento)

    def test_crea_ticket_luogo_occupato(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_struttura.cambiaStatoLuogo(self.luogo.id, StatoLuogo.OCCUPATO)

        self.gestore_ticket.creaTicket(
            "Rubinetto gocciola", "Riparare al check-out", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.NORMALE
        )
        self.assertEqual(self.luogo.stato, StatoLuogo.OCCUPATO)
        self.assertEqual(database.session.query(Ticket).count(), 1)

    def test_visualizza_ticket_reception_e_operatore(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket("T1", "Desc", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.NORMALE)
        self.gestore_ticket.creaTicket("T2", "Desc", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.URGENTE)
        self.gestore_ticket.creaTicket("T3", "Desc", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.ALTA)
        self.gestore_ticket.creaTicket("T4", "Desc", self.luogo.id, Reparto.PULIZIE, PrioritaTicket.URGENTE)

        # La Reception vede tutti i 4 ticket
        self.assertEqual(len(self.gestore_ticket.visualizzaTicket()), 4)

        # L'Operatore vede solo i 3 del proprio reparto ordinati per priorità
        self.gestore_utenti.login("op_man", "man123")
        ticket_op = self.gestore_ticket.visualizzaTicket()
        self.assertEqual(len(ticket_op), 3)
        self.assertEqual(ticket_op[0].priorita, PrioritaTicket.URGENTE)
        self.assertEqual(ticket_op[1].priorita, PrioritaTicket.ALTA)
        self.assertEqual(ticket_op[2].priorita, PrioritaTicket.NORMALE)

    def test_presa_in_carico_e_completamento(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket(
            "Cambio lampadina", "Bagno", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.NORMALE
        )
        ticket = database.session.query(Ticket).first()

        self.gestore_utenti.login("op_man", "man123")
        op_id = GestoreUtenti.utente_loggato.id

        self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.IN_LAVORAZIONE)
        self.assertEqual(ticket.stato, StatoTicket.IN_LAVORAZIONE)
        self.assertEqual(ticket.utenteAssegnato_id, op_id)

        self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.COMPLETATO)
        self.assertEqual(ticket.stato, StatoTicket.COMPLETATO)
        self.assertIsNotNone(ticket.dataCompletamento)
        self.assertEqual(self.luogo.stato, StatoLuogo.LIBERO)

    def test_priorita_stato_luogo(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket("Pulizia", "Pulizia fondo", self.luogo.id, Reparto.PULIZIE, PrioritaTicket.NORMALE)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_PULIZIA)

        self.gestore_ticket.creaTicket("Guasto", "Presa rotta", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.ALTA)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_MANUTENZIONE)

        t_man = database.session.query(Ticket).filter_by(reparto=Reparto.MANUTENZIONE).first()
        t_pul = database.session.query(Ticket).filter_by(reparto=Reparto.PULIZIE).first()

        # Completata la manutenzione, il luogo torna IN_PULIZIA
        self.gestore_utenti.login("op_man", "man123")
        self.gestore_ticket.cambiaStatoTicket(t_man.id, StatoTicket.IN_LAVORAZIONE)
        self.gestore_ticket.cambiaStatoTicket(t_man.id, StatoTicket.COMPLETATO)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_PULIZIA)

        # Completata anche la pulizia, il luogo torna LIBERO
        self.gestore_utenti.login("op_pul", "pul123")
        self.gestore_ticket.cambiaStatoTicket(t_pul.id, StatoTicket.IN_LAVORAZIONE)
        self.gestore_ticket.cambiaStatoTicket(t_pul.id, StatoTicket.COMPLETATO)
        self.assertEqual(self.luogo.stato, StatoLuogo.LIBERO)

    def test_sospendi_senza_motivazione_vietato(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket(
            "Riparazione doccia", "Perdita tubo", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.ALTA
        )
        ticket = database.session.query(Ticket).first()

        self.gestore_utenti.login("op_man", "man123")
        self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.IN_LAVORAZIONE)

        with self.assertRaises(ValueError):
            self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.SOSPESO, "")

    def test_sospendi_e_riapri_ticket(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket(
            "Riparazione doccia", "Perdita tubo", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.ALTA
        )
        ticket = database.session.query(Ticket).first()

        self.gestore_utenti.login("op_man", "man123")
        self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.IN_LAVORAZIONE)
        self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.SOSPESO, "Manca ricambio")

        self.assertEqual(ticket.stato, StatoTicket.SOSPESO)
        self.assertEqual(ticket.motivazioneSospensione, "Manca ricambio")
        self.assertIsNone(ticket.utenteAssegnato_id)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_MANUTENZIONE)

        # La Reception modifica il ticket riportandolo APERTO
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.modificaTicket(
            ticket.id, ticket.titolo, ticket.descrizione,
            ticket.reparto, ticket.priorita, StatoTicket.APERTO
        )
        self.assertEqual(ticket.stato, StatoTicket.APERTO)
        self.assertIsNone(ticket.motivazioneSospensione)

    def test_elimina_ticket(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket(
            "Controllo TV", "Telecomando guasto", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.NORMALE
        )
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_MANUTENZIONE)

        ticket_id = database.session.query(Ticket).first().id
        self.assertTrue(self.gestore_ticket.eliminaTicket(ticket_id))
        self.assertIsNone(database.session.query(Ticket).filter_by(id=ticket_id).first())
        self.assertEqual(self.luogo.stato, StatoLuogo.LIBERO)

    def test_fast_track_luogo_libero(self):
        self.gestore_utenti.login("op_man", "man123")
        op_id = GestoreUtenti.utente_loggato.id

        esito = self.gestore_ticket.registraFastTrack(
            "Riparazione immediata", "Cerniera rotta", self.luogo.id, StatoTicket.IN_LAVORAZIONE
        )
        self.assertTrue(esito)

        ticket = database.session.query(Ticket).first()
        self.assertTrue(ticket.isFastTrack)
        self.assertEqual(ticket.priorita, PrioritaTicket.URGENTE)
        self.assertEqual(ticket.utenteAssegnato_id, op_id)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_MANUTENZIONE)

    def test_fast_track_luogo_occupato_vietato(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_struttura.cambiaStatoLuogo(self.luogo.id, StatoLuogo.OCCUPATO)

        self.gestore_utenti.login("op_man", "man123")
        with self.assertRaises(ValueError):
            self.gestore_ticket.registraFastTrack(
                "Intervento", "Dettaglio", self.luogo.id, StatoTicket.COMPLETATO
            )

    def test_permessi_reparto_diverso(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_ticket.creaTicket(
            "Guasto elettrico", "Salvavita", self.luogo.id, Reparto.MANUTENZIONE, PrioritaTicket.URGENTE
        )
        ticket = database.session.query(Ticket).first()

        # Un operatore Pulizie non può prendere in carico un ticket di Manutenzione
        self.gestore_utenti.login("op_pul", "pul123")
        with self.assertRaises(PermissionError):
            self.gestore_ticket.cambiaStatoTicket(ticket.id, StatoTicket.IN_LAVORAZIONE)


if __name__ == "__main__":
    unittest.main()