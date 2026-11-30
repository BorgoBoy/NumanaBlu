from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship
from database import Base, session
from model.enums import TipoLuogo, StatoLuogo, StatoTicket, Reparto


class Luogo(Base):
    """Entità Luogo."""
    __tablename__ = "luoghi"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String, unique=True, nullable=False)
    descrizione = Column(String, nullable=False)
    tipo = Column(Enum(TipoLuogo), nullable=False)
    stato = Column(Enum(StatoLuogo), nullable=False, default=StatoLuogo.LIBERO)

    # Relazioni con eliminazione a cascata
    tickets = relationship("Ticket", back_populates="luogo", cascade="all, delete-orphan")
    segnalazioni = relationship("Segnalazione", back_populates="luogo", cascade="all, delete-orphan")
    modelli = relationship("ModelloTicket", back_populates="luogo", cascade="all, delete-orphan")

    def getStato(self):
        return self.stato

    def setStato(self, stato):
        self.stato = stato

    def verificaStatoLuogo(self):
        return self.stato

    def aggiornaStatoLuogo(self):
        """Ricalcola lo stato del luogo in base ai ticket attivi."""
        if self.stato == StatoLuogo.OCCUPATO:
            return

        manutenzione_attiva = False
        pulizia_attiva = False

        for ticket in self.tickets:
            if ticket.stato != StatoTicket.COMPLETATO:
                if ticket.reparto == Reparto.MANUTENZIONE:
                    manutenzione_attiva = True
                elif ticket.reparto == Reparto.PULIZIE:
                    pulizia_attiva = True

        if manutenzione_attiva:
            self.stato = StatoLuogo.IN_MANUTENZIONE
        elif pulizia_attiva:
            self.stato = StatoLuogo.IN_PULIZIA
        else:
            self.stato = StatoLuogo.LIBERO

    def setInfoLuogo(self, nome, descrizione, tipo, stato):
        self.nome = nome
        self.descrizione = descrizione
        self.tipo = tipo
        self.stato = stato

    @staticmethod
    def aggiungiLuogo(nome, descrizione, tipo):
        luogo = Luogo()
        luogo.setInfoLuogo(nome, descrizione, tipo, StatoLuogo.LIBERO)
        session.add(luogo)
        return luogo

    @staticmethod
    def modificaLuogo(id, nome, descrizione, tipo, stato):
        luogo = session.query(Luogo).filter_by(id=id).first()
        if luogo is not None:
            luogo.setInfoLuogo(nome, descrizione, tipo, stato)
            return True
        return False

    @staticmethod
    def rimuoviLuogo(id):
        luogo = session.query(Luogo).filter_by(id=id).first()
        if luogo is not None:
            session.delete(luogo)
            return True
        return False
