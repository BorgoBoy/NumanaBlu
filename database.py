from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Configurazione database locale SQLite
engine = create_engine("sqlite:///numanablu.db")
Base = declarative_base()

Session = sessionmaker(bind=engine)
session = Session()


def init_db():
    """Crea le tabelle nel database se non esistono."""
    import model.enums
    import model.utente
    import model.struttura
    import model.lavori
    Base.metadata.create_all(engine)
