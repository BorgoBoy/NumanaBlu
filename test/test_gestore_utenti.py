import unittest

import database
from model.enums import Ruoli, Reparto
from model.utente import Utente
from controller.gestore_utenti import GestoreUtenti
from test.base_test import BaseTest


class TestGestoreUtenti(BaseTest):

    def setUp(self):
        super().setUp()
        self.gestore_utenti = GestoreUtenti()
        self.gestore_utenti.inizializzaAdmin()

    def test_inizializza_admin(self):
        # Una seconda chiamata non deve creare un secondo admin
        self.gestore_utenti.inizializzaAdmin()

        utenti = database.session.query(Utente).all()
        self.assertEqual(len(utenti), 1)
        self.assertEqual(utenti[0].username, "admin")
        self.assertEqual(utenti[0].ruolo, Ruoli.AMMINISTRATORE)
        self.assertNotEqual(utenti[0].passwordHash, "admin123")

    def test_login_valido(self):
        esito = self.gestore_utenti.login("admin", "admin123")

        self.assertTrue(esito)
        self.assertIsNotNone(GestoreUtenti.utente_loggato)
        self.assertEqual(GestoreUtenti.utente_loggato.username, "admin")

    def test_login_credenziali_errate(self):
        self.assertFalse(self.gestore_utenti.login("admin", "sbagliata"))
        self.assertFalse(self.gestore_utenti.login("inesistente", "admin123"))
        self.assertIsNone(GestoreUtenti.utente_loggato)

    def test_login_campi_vuoti(self):
        with self.assertRaises(ValueError):
            self.gestore_utenti.login("", "admin123")

    def test_logout(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.logout()

        self.assertIsNone(GestoreUtenti.utente_loggato)

    def test_registra_utente(self):
        self.gestore_utenti.login("admin", "admin123")

        esito = self.gestore_utenti.registraUtente(
            "Mario", "Rossi", "mrossi", "pass123", Ruoli.OPERATORE, Reparto.PULIZIE
        )
        self.assertTrue(esito)

        utente = database.session.query(Utente).filter_by(username="mrossi").first()
        self.assertIsNotNone(utente)
        self.assertEqual(utente.reparto, Reparto.PULIZIE)

    def test_registra_username_duplicato(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Mario", "Rossi", "mrossi", "pass123", Ruoli.OPERATORE, Reparto.PULIZIE
        )

        with self.assertRaises(ValueError):
            self.gestore_utenti.registraUtente(
                "Marco", "Rossi", "mrossi", "altra123", Ruoli.RECEPTIONIST, None
            )

    def test_registra_operatore_senza_reparto(self):
        self.gestore_utenti.login("admin", "admin123")

        with self.assertRaises(ValueError):
            self.gestore_utenti.registraUtente(
                "Luca", "Bianchi", "lbianchi", "pass123", Ruoli.OPERATORE, None
            )

    def test_modifica_utente(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Anna", "Verdi", "averdi", "vecchia123", Ruoli.RECEPTIONIST, None
        )
        utente = database.session.query(Utente).filter_by(username="averdi").first()

        # Password vuota: mantiene quella attuale
        self.gestore_utenti.modificaUtente(
            utente.id, "Anna Maria", "Verdi", "averdi", "", Ruoli.RECEPTIONIST, None
        )
        self.assertEqual(utente.nome, "Anna Maria")
        self.assertTrue(Utente.login("averdi", "vecchia123"))

        # Nuova password: aggiorna l'hash
        self.gestore_utenti.modificaUtente(
            utente.id, "Anna Maria", "Verdi", "averdi", "nuova456", Ruoli.RECEPTIONIST, None
        )
        self.assertTrue(Utente.login("averdi", "nuova456"))

    def test_modifica_proprio_ruolo_admin_vietato(self):
        self.gestore_utenti.login("admin", "admin123")
        admin_id = GestoreUtenti.utente_loggato.id

        with self.assertRaises(ValueError):
            self.gestore_utenti.modificaUtente(
                admin_id, "Admin", "Default", "admin", "", Ruoli.RECEPTIONIST, None
            )

    def test_elimina_utente(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Giulia", "Neri", "gneri", "pass123", Ruoli.RECEPTIONIST, None
        )
        utente_id = database.session.query(Utente).filter_by(username="gneri").first().id

        esito = self.gestore_utenti.eliminaUtente(utente_id)
        self.assertTrue(esito)
        self.assertIsNone(database.session.query(Utente).filter_by(id=utente_id).first())

    def test_elimina_se_stesso_vietato(self):
        self.gestore_utenti.login("admin", "admin123")
        admin_id = GestoreUtenti.utente_loggato.id

        with self.assertRaises(ValueError):
            self.gestore_utenti.eliminaUtente(admin_id)

    def test_visualizza_utenti_e_permessi(self):
        self.gestore_utenti.login("admin", "admin123")
        self.gestore_utenti.registraUtente(
            "Sara", "Blu", "sblu", "pass123", Ruoli.RECEPTIONIST, None
        )
        self.assertEqual(len(self.gestore_utenti.visualizzaUtenti()), 2)

        # Un Receptionist non ha i permessi per gestire gli utenti
        self.gestore_utenti.login("sblu", "pass123")
        with self.assertRaises(PermissionError):
            self.gestore_utenti.visualizzaUtenti()
        with self.assertRaises(PermissionError):
            self.gestore_utenti.registraUtente(
                "Test", "User", "tuser", "pass", Ruoli.OPERATORE, Reparto.PULIZIE
            )


if __name__ == "__main__":
    unittest.main()