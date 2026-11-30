from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from database import Base, session
from model.enums import Reparto, PrioritaTicket, StatoTicket, Frequenza


class Ticket(Base):
    """Entità Ticket."""
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titolo = Column(String, nullable=False)
    descrizione = Column(String, nullable=False)
    luogo_id = Column(Integer, ForeignKey("luoghi.id"), nullable=False)
    reparto = Column(Enum(Reparto), nullable=False)
    priorita = Column(Enum(PrioritaTicket), nullable=False, default=PrioritaTicket.NORMALE)
    stato = Column(Enum(StatoTicket), nullable=False, default=StatoTicket.APERTO)

    creatore_id = Column(Integer, ForeignKey("utenti.id"), nullable=True)
    utenteAssegnato_id = Column(Integer, ForeignKey("utenti.id"), nullable=True)
    motivazioneSospensione = Column(String, nullable=True)
    dataCreazione = Column(DateTime, nullable=False, default=datetime.now)
    dataCompletamento = Column(DateTime, nullable=True)
    isFastTrack = Column(Boolean, nullable=False, default=False)

    luogo = relationship("Luogo", back_populates="tickets")
    creatore = relationship("Utente", foreign_keys=[creatore_id])
    utenteAssegnato = relationship("Utente", foreign_keys=[utenteAssegnato_id])

    def getStato(self):
        return self.stato

    def setInfoTicket(self, titolo, descrizione, luogo, reparto, priorita, stato):
        self.titolo = titolo
        self.descrizione = descrizione
        self.luogo = luogo
        self.reparto = reparto
        self.priorita = priorita
        self.stato = stato

    @staticmethod
    def aggiungiTicket(titolo, descrizione, luogo, reparto, priorita, creatore, isFastTrack):
        ticket = Ticket()
        ticket.setInfoTicket(titolo, descrizione, luogo, reparto, priorita, StatoTicket.APERTO)
        ticket.creatore = creatore
        ticket.isFastTrack = isFastTrack
        ticket.dataCreazione = datetime.now()
        session.add(ticket)
        return ticket

    @staticmethod
    def modificaTicket(id, titolo, descrizione, reparto, priorita, stato):
        ticket = session.query(Ticket).filter_by(id=id).first()
        if ticket is not None:
            ticket.setInfoTicket(titolo, descrizione, ticket.luogo, reparto, priorita, stato)
            return ticket
        return None

    @staticmethod
    def rimuoviTicket(id):
        ticket = session.query(Ticket).filter_by(id=id).first()
        if ticket is not None:
            if ticket.luogo is not None and ticket in ticket.luogo.tickets:
                ticket.luogo.tickets.remove(ticket)
            session.delete(ticket)
            return True
        return False


class Segnalazione(Base):
    """Entità Segnalazione."""
    __tablename__ = "segnalazioni"

    id = Column(Integer, primary_key=True, autoincrement=True)
    descrizione = Column(String, nullable=False)
    luogo_id = Column(Integer, ForeignKey("luoghi.id"), nullable=False)
    creatore_id = Column(Integer, ForeignKey("utenti.id"), nullable=True)
    dataInvio = Column(DateTime, nullable=False, default=datetime.now)
    aperta = Column(Boolean, nullable=False, default=True)

    luogo = relationship("Luogo", back_populates="segnalazioni")
    creatore = relationship("Utente")

    def setInfoSegnalazione(self, descrizione, luogo, creatore, aperta):
        self.descrizione = descrizione
        self.luogo = luogo
        self.creatore = creatore
        self.aperta = aperta

    @staticmethod
    def aggiungiSegnalazione(descrizione, luogo, creatore):
        segnalazione = Segnalazione()
        segnalazione.setInfoSegnalazione(descrizione, luogo, creatore, True)
        segnalazione.dataInvio = datetime.now()
        session.add(segnalazione)
        return segnalazione

    @staticmethod
    def convertiSegnalazione(id, reparto, priorita):
        segnalazione = session.query(Segnalazione).filter_by(id=id).first()
        if segnalazione is not None:
            segnalazione.aperta = False
            return Ticket.aggiungiTicket(
                f"Da segnalazione #{segnalazione.id}",
                segnalazione.descrizione,
                segnalazione.luogo,
                reparto,
                priorita,
                segnalazione.creatore,
                False
            )
        return None

    @staticmethod
    def rimuoviSegnalazione(id):
        segnalazione = session.query(Segnalazione).filter_by(id=id).first()
        if segnalazione is not None:
            session.delete(segnalazione)
            return True
        return False


class ModelloTicket(Base):
    """Entità ModelloTicket."""
    __tablename__ = "modelli_ticket"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titolo = Column(String, nullable=False)
    descrizione = Column(String, nullable=False)
    luogo_id = Column(Integer, ForeignKey("luoghi.id"), nullable=False)
    reparto = Column(Enum(Reparto), nullable=False)
    priorita = Column(Enum(PrioritaTicket), nullable=False, default=PrioritaTicket.NORMALE)
    frequenza = Column(Enum(Frequenza), nullable=False)
    dataProssimaEsecuzione = Column(DateTime, nullable=False)
    attivo = Column(Boolean, nullable=False, default=True)

    luogo = relationship("Luogo", back_populates="modelli")

    def getDataProssimaEsecuzione(self):
        return self.dataProssimaEsecuzione

    def setInfoModello(self, dataProssimaEsecuzione):
        self.dataProssimaEsecuzione = dataProssimaEsecuzione

    @staticmethod
    def controllaModelli():
        return session.query(ModelloTicket).filter_by(attivo=True).all()

    @staticmethod
    def aggiungiModello(titolo, descrizione, luogo, reparto, priorita, frequenza, dataProssimaEsecuzione):
        modello = ModelloTicket(
            titolo=titolo,
            descrizione=descrizione,
            luogo=luogo,
            reparto=reparto,
            priorita=priorita,
            frequenza=frequenza,
            dataProssimaEsecuzione=dataProssimaEsecuzione,
            attivo=True
        )
        session.add(modello)
        return modello

    @staticmethod
    def modificaModello(id, titolo, descrizione, luogo, reparto, priorita, frequenza, dataProssimaEsecuzione):
        modello = session.query(ModelloTicket).filter_by(id=id).first()
        if modello is not None:
            modello.titolo = titolo
            modello.descrizione = descrizione
            modello.luogo = luogo
            modello.reparto = reparto
            modello.priorita = priorita
            modello.frequenza = frequenza
            modello.setInfoModello(dataProssimaEsecuzione)
            return modello
        return None

    @staticmethod
    def rimuoviModello(id):
        modello = session.query(ModelloTicket).filter_by(id=id).first()
        if modello is not None:
            session.delete(modello)
            return True
        return False
