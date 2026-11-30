import unittest
from datetime import datetime, timedelta

import database
from model.enums import Ruoli, Reparto, TipoLuogo, StatoLuogo, PrioritaTicket, Frequenza
from model.struttura import Luogo
from model.lavori import Ticket, Segnalazione, ModelloTicket
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_struttura import GestoreStruttura
from controller.gestore_segnalazioni_modelli import GestoreSegnalazioniModelli
from test.base_test import BaseTest


class TestGestoreSegnalazioniModelli(BaseTest):

    def setUp(self):
        super().setUp()
        self.gestore_utenti = GestoreUtenti()
        self.gestore_struttura = GestoreStruttura()
        self.gestore_modelli = GestoreSegnalazioniModelli()

        self.gestore_utenti.inizializzaAdmin()
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Elena", "Bianchi", "reception", "rec123", Ruoli.RECEPTIONIST, None
        )
        self.gestore_utenti.registraUtente(
            "Luca", "Neri", "op1", "op123", Ruoli.OPERATORE, Reparto.PULIZIE
        )
        self.gestore_struttura.aggiungiLuogo("Piscina", "Piscina centrale", TipoLuogo.AREA_COMUNE)
        self.luogo = database.session.query(Luogo).filter_by(nome="Piscina").first()
        self.gestore_utenti.logout()

    def test_invia_segnalazione(self):
        self.gestore_utenti.login("reception", "rec123")
        self.gestore_struttura.cambiaStatoLuogo(self.luogo.id, StatoLuogo.OCCUPATO)

        # Inviare una segnalazione non deve cambiare lo stato del luogo
        self.gestore_utenti.login("op1", "op123")
        self.assertTrue(self.gestore_modelli.inviaSegnalazione(self.luogo.id, "Piastrella scollata"))
        self.assertEqual(self.luogo.stato, StatoLuogo.OCCUPATO)

        self.gestore_utenti.login("reception", "rec123")
        segnalazioni = self.gestore_modelli.visualizzaSegnalazioni()
        self.assertEqual(len(segnalazioni), 1)
        self.assertEqual(segnalazioni[0].descrizione, "Piastrella scollata")

    def test_converti_segnalazione(self):
        self.gestore_utenti.login("op1", "op123")
        self.gestore_modelli.inviaSegnalazione(self.luogo.id, "Perdita bordo vasca")
        seg = database.session.query(Segnalazione).first()

        self.gestore_utenti.login("reception", "rec123")
        esito = self.gestore_modelli.convertiSegnalazione(
            seg.id, Reparto.MANUTENZIONE, PrioritaTicket.URGENTE
        )
        self.assertTrue(esito)
        self.assertFalse(seg.aperta)
        self.assertEqual(len(self.gestore_modelli.visualizzaSegnalazioni()), 0)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_MANUTENZIONE)

        ticket = database.session.query(Ticket).first()
        self.assertIsNotNone(ticket)
        self.assertEqual(ticket.reparto, Reparto.MANUTENZIONE)
        self.assertEqual(ticket.priorita, PrioritaTicket.URGENTE)

    def test_elimina_segnalazione(self):
        self.gestore_utenti.login("op1", "op123")
        self.gestore_modelli.inviaSegnalazione(self.luogo.id, "Falso allarme")
        seg_id = database.session.query(Segnalazione).first().id

        self.gestore_utenti.login("reception", "rec123")
        self.assertTrue(self.gestore_modelli.eliminaSegnalazione(seg_id))
        self.assertIsNone(database.session.query(Segnalazione).filter_by(id=seg_id).first())

    def test_crea_modello(self):
        self.gestore_utenti.login("reception", "rec123")
        data = datetime.now() + timedelta(days=1)

        esito = self.gestore_modelli.creaModello(
            "Controllo cloro", "Verifica pH acqua", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.ALTA, Frequenza.GIORNALIERA, data
        )
        self.assertTrue(esito)

        modelli = self.gestore_modelli.visualizzaModelli()
        self.assertEqual(len(modelli), 1)
        self.assertEqual(modelli[0].titolo, "Controllo cloro")

    def test_modifica_modello(self):
        self.gestore_utenti.login("reception", "rec123")
        data_iniziale = datetime.now() + timedelta(days=1)

        self.gestore_modelli.creaModello(
            "Controllo cloro", "Verifica pH acqua", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.ALTA, Frequenza.GIORNALIERA, data_iniziale
        )
        modello = self.gestore_modelli.visualizzaModelli()[0]

        nuova_data = datetime.now() + timedelta(days=7)
        esito = self.gestore_modelli.modificaModello(
            modello.id, "Controllo settimanale", "Verifica completa", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.NORMALE, Frequenza.SETTIMANALE, nuova_data
        )
        self.assertTrue(esito)
        self.assertEqual(modello.titolo, "Controllo settimanale")
        self.assertEqual(modello.frequenza, Frequenza.SETTIMANALE)

    def test_elimina_modello_mantiene_ticket(self):
        self.gestore_utenti.login("reception", "rec123")
        data_scaduta = datetime.now() - timedelta(hours=1)

        self.gestore_modelli.creaModello(
            "Controllo cloro", "Verifica pH", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.ALTA, Frequenza.GIORNALIERA, data_scaduta
        )
        modello_id = self.gestore_modelli.visualizzaModelli()[0].id

        # Genera un ticket, poi elimina il modello: il ticket già creato deve rimanere
        self.assertEqual(self.gestore_modelli.generaTicketAutomatici(), 1)
        self.assertTrue(self.gestore_modelli.eliminaModello(modello_id))
        self.assertEqual(len(self.gestore_modelli.visualizzaModelli()), 0)
        self.assertEqual(database.session.query(Ticket).count(), 1)

    def test_ticket_automatici_luogo_libero(self):
        self.gestore_utenti.login("reception", "rec123")
        data_passata = datetime.now() - timedelta(hours=2)

        self.gestore_modelli.creaModello(
            "Pulizia bordo piscina", "Lavaggio quotidiano", self.luogo.id,
            Reparto.PULIZIE, PrioritaTicket.NORMALE, Frequenza.GIORNALIERA, data_passata
        )
        self.gestore_utenti.logout()

        generati = self.gestore_modelli.generaTicketAutomatici()
        self.assertEqual(generati, 1)

        ticket = database.session.query(Ticket).first()
        self.assertIsNotNone(ticket)
        self.assertIsNone(ticket.creatore_id)
        self.assertEqual(self.luogo.stato, StatoLuogo.IN_PULIZIA)

        modello = database.session.query(ModelloTicket).first()
        self.assertGreater(modello.dataProssimaEsecuzione, datetime.now())

    def test_ticket_automatici_luogo_occupato(self):
        self.gestore_utenti.login("reception", "rec123")
        data_passata = datetime.now() - timedelta(hours=2)

        self.gestore_modelli.creaModello(
            "Sanificazione", "Controllo periodico", self.luogo.id,
            Reparto.PULIZIE, PrioritaTicket.ALTA, Frequenza.GIORNALIERA, data_passata
        )
        self.gestore_struttura.cambiaStatoLuogo(self.luogo.id, StatoLuogo.OCCUPATO)
        self.gestore_utenti.logout()

        generati = self.gestore_modelli.generaTicketAutomatici()
        self.assertEqual(generati, 0)
        self.assertEqual(database.session.query(Ticket).count(), 0)
        self.assertEqual(self.luogo.stato, StatoLuogo.OCCUPATO)

        modello = database.session.query(ModelloTicket).first()
        self.assertEqual(modello.dataProssimaEsecuzione, data_passata)

    def test_ticket_automatici_non_scaduto(self):
        self.gestore_utenti.login("reception", "rec123")
        data_futura = datetime.now() + timedelta(days=3)

        self.gestore_modelli.creaModello(
            "Manutenzione mensile", "Controllo pompe", self.luogo.id,
            Reparto.MANUTENZIONE, PrioritaTicket.NORMALE, Frequenza.MENSILE, data_futura
        )

        self.assertEqual(self.gestore_modelli.generaTicketAutomatici(), 0)
        self.assertEqual(database.session.query(Ticket).count(), 0)


if __name__ == "__main__":
    unittest.main()