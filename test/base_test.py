import unittest
from sqlalchemy import create_engine

import database
import model  # Carica tutti i model così Base.metadata conosce tutte le tabelle
from controller.gestore_utenti import GestoreUtenti


class BaseTest(unittest.TestCase):

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        database.session.close()
        database.session.bind = self.engine
        database.Base.metadata.create_all(self.engine)
        GestoreUtenti.utente_loggato = None

    def tearDown(self):
        database.session.close()
        self.engine.dispose()
        database.session.bind = database.engine
        GestoreUtenti.utente_loggato = None