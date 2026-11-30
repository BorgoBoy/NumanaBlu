import bcrypt
from sqlalchemy import Column, Integer, String, Enum
from database import Base, session
from model.enums import Ruoli, Reparto


class Utente(Base):
    """Entità Utente (Package 'Utente')."""
    __tablename__ = "utenti"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String, nullable=False)
    cognome = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False)
    passwordHash = Column(String, nullable=False)
    ruolo = Column(Enum(Ruoli), nullable=False)
    reparto = Column(Enum(Reparto), nullable=True)

    def getUsername(self):
        return self.username

    def getPasswordHash(self):
        return self.passwordHash

    def setInfoUtente(self, nome, cognome, username, passwordHash, ruolo, reparto):
        self.nome = nome
        self.cognome = cognome
        self.username = username
        self.passwordHash = passwordHash
        self.ruolo = ruolo
        self.reparto = reparto

    @staticmethod
    def aggiungiUtente(nome, cognome, username, password, ruolo, reparto):
        pwd_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        utente = Utente()
        utente.setInfoUtente(nome, cognome, username, pwd_hash, ruolo, reparto)
        session.add(utente)
        return utente

    @staticmethod
    def modificaUtente(id, nome, cognome, username, password, ruolo, reparto):
        utente = session.query(Utente).filter_by(id=id).first()
        if utente is not None:
            if password:
                pwd_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            else:
                pwd_hash = utente.getPasswordHash()
            utente.setInfoUtente(nome, cognome, username, pwd_hash, ruolo, reparto)

    @staticmethod
    def rimuoviUtente(id):
        utente = session.query(Utente).filter_by(id=id).first()
        if utente is not None:
            session.delete(utente)

    @staticmethod
    def login(username, password):
        utente = session.query(Utente).filter_by(username=username).first()
        if utente is not None:
            return bcrypt.checkpw(password.encode("utf-8"), utente.getPasswordHash().encode("utf-8"))
        return False
