import unittest
from datetime import datetime, timedelta

import database
from model.enums import Ruoli, Reparto, TipoLuogo, StatoLuogo, PrioritaTicket, Frequenza
from model.struttura import Luogo
from model.lavori import Ticket, Segnalazione, ModelloTicket
from controller.gestore_utenti import GestoreUtenti
from controller.gestore_struttura import GestoreStruttura
from controller.gestore_ticket import GestoreTicket
from controller.gestore_segnalazioni_modelli import GestoreSegnalazioniModelli
from test.base_test import BaseTest


class TestGestoreStruttura(BaseTest):

    def setUp(self):
        super().setUp()
        self.gestore_utenti = GestoreUtenti()
        self.gestore_struttura = GestoreStruttura()

        self.gestore_utenti.inizializzaAdmin()
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Elena", "Bianchi", "reception", "rec123", Ruoli.RECEPTIONIST, None
        )
        self.gestore_utenti.registraUtente(
            "Paolo", "Verdi", "op_pul", "op123", Ruoli.OPERATORE, Reparto.PULIZIE
        )
        self.gestore_utenti.logout()

    def test_aggiungi_luogo(self):
        self.gestore_utenti.login("admin", "admin123")

        esito = self.gestore_struttura.aggiungiLuogo(
            "Camera 101", "Camera matrimoniale vista mare", TipoLuogo.ALLOGGIO
        )
        self.assertTrue(esito)

        luogo = database.session.query(Luogo).filter_by(nome="Camera 101").first()
        self.assertIsNotNone(luogo)
        self.assertEqual(luogo.stato, StatoLuogo.LIBERO)
        self.assertEqual(luogo.tipo, TipoLuogo.ALLOGGIO)

    def test_aggiungi_luogo_duplicato(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Camera 101", "Matrimoniale", TipoLuogo.ALLOGGIO)

        with self.assertRaises(ValueError):
            self.gestore_struttura.aggiungiLuogo("Camera 101", "Duplicato", TipoLuogo.ALLOGGIO)

    def test_modifica_luogo(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo(
            "Campo 1", "Campo tennis terra rossa", TipoLuogo.CAMPO_SPORTIVO
        )
        luogo = database.session.query(Luogo).filter_by(nome="Campo 1").first()

        esito = self.gestore_struttura.modificaLuogo(
            luogo.id, "Campo Tennis A", "Campo in sintetico", TipoLuogo.CAMPO_SPORTIVO
        )
        self.assertTrue(esito)
        self.assertEqual(luogo.nome, "Campo Tennis A")
        self.assertEqual(luogo.descrizione, "Campo in sintetico")
        self.assertEqual(luogo.stato, StatoLuogo.LIBERO)

    def test_elimina_luogo_cascata(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Bungalow 5", "Bungalow pineta", TipoLuogo.ALLOGGIO)
        luogo_id = database.session.query(Luogo).filter_by(nome="Bungalow 5").first().id

        # Collega un ticket, un modello e una segnalazione al luogo
        GestoreTicket().creaTicket(
            "Riparazione porta", "Serratura bloccata", luogo_id,
            Reparto.MANUTENZIONE, PrioritaTicket.ALTA
        )
        GestoreSegnalazioniModelli().creaModello(
            "Controllo mensile", "Verifica impianti", luogo_id,
            Reparto.MANUTENZIONE, PrioritaTicket.NORMALE, Frequenza.MENSILE,
            datetime.now() + timedelta(days=10)
        )
        self.gestore_utenti.login("op_pul", "op123")
        GestoreSegnalazioniModelli().inviaSegnalazione(luogo_id, "Vetro scheggiato")

        # Eliminando il luogo devono sparire anche tutti i dati collegati
        self.gestore_utenti.login("admin", "admin123")
        self.assertTrue(self.gestore_struttura.eliminaLuogo(luogo_id))
        self.assertIsNone(database.session.query(Luogo).filter_by(id=luogo_id).first())
        self.assertEqual(database.session.query(Ticket).count(), 0)
        self.assertEqual(database.session.query(Segnalazione).count(), 0)
        self.assertEqual(database.session.query(ModelloTicket).count(), 0)

    def test_elimina_luogo_occupato_vietato(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Camera 102", "Singola", TipoLuogo.ALLOGGIO)
        luogo = database.session.query(Luogo).filter_by(nome="Camera 102").first()

        self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)
        with self.assertRaises(ValueError):
            self.gestore_struttura.eliminaLuogo(luogo.id)

    def test_assegna_luogo(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Camera 103", "Doppia", TipoLuogo.ALLOGGIO)
        luogo = database.session.query(Luogo).filter_by(nome="Camera 103").first()

        self.gestore_utenti.login("reception", "rec123")
        esito = self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)
        self.assertTrue(esito)
        self.assertEqual(luogo.stato, StatoLuogo.OCCUPATO)

    def test_rilascia_luogo(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Camera 104", "Suite", TipoLuogo.ALLOGGIO)
        luogo = database.session.query(Luogo).filter_by(nome="Camera 104").first()

        self.gestore_utenti.login("reception", "rec123")
        self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)
        self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.IN_PULIZIA)

        self.assertEqual(luogo.stato, StatoLuogo.IN_PULIZIA)
        tickets = database.session.query(Ticket).filter_by(luogo_id=luogo.id).all()
        self.assertEqual(len(tickets), 1)
        self.assertEqual(tickets[0].reparto, Reparto.PULIZIE)

    def test_assegna_luogo_non_libero_vietato(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Camera 105", "Doppia", TipoLuogo.ALLOGGIO)
        luogo = database.session.query(Luogo).filter_by(nome="Camera 105").first()

        self.gestore_utenti.login("reception", "rec123")
        self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)
        self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.IN_PULIZIA)

        # Un luogo IN_PULIZIA non può essere assegnato
        with self.assertRaises(ValueError):
            self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)

    def test_ricalcola_stato_luogo(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Camera 106", "Singola", TipoLuogo.ALLOGGIO)
        luogo = database.session.query(Luogo).filter_by(nome="Camera 106").first()

        stato = self.gestore_struttura.ricalcolaStatoLuogo(luogo.id)
        self.assertEqual(stato, StatoLuogo.LIBERO)

    def test_visualizza_luoghi_e_permessi(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_struttura.aggiungiLuogo("Piscina", "Area piscine", TipoLuogo.AREA_COMUNE)
        luogo = database.session.query(Luogo).filter_by(nome="Piscina").first()

        # Il Receptionist non può aggiungere luoghi
        self.gestore_utenti.login("reception", "rec123")
        with self.assertRaises(PermissionError):
            self.gestore_struttura.aggiungiLuogo("Bar", "Bar centrale", TipoLuogo.AREA_COMUNE)

        # L'Operatore può visualizzare i luoghi ma non cambiarne lo stato
        self.gestore_utenti.login("op_pul", "op123")
        self.assertEqual(len(self.gestore_struttura.visualizzaLuoghi()), 1)
        with self.assertRaises(PermissionError):
            self.gestore_struttura.cambiaStatoLuogo(luogo.id, StatoLuogo.OCCUPATO)


if __name__ == "__main__":
    unittest.main()