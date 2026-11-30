import enum


# --- Package 'Utente' ---

class Ruoli(enum.Enum):
    AMMINISTRATORE = "AMMINISTRATORE"
    RECEPTIONIST = "RECEPTIONIST"
    OPERATORE = "OPERATORE"


class Reparto(enum.Enum):
    PULIZIE = "PULIZIE"
    MANUTENZIONE = "MANUTENZIONE"


# --- Package 'Struttura' ---

class StatoLuogo(enum.Enum):
    OCCUPATO = "OCCUPATO"
    IN_PULIZIA = "IN_PULIZIA"
    IN_MANUTENZIONE = "IN_MANUTENZIONE"
    LIBERO = "LIBERO"


class TipoLuogo(enum.Enum):
    ALLOGGIO = "ALLOGGIO"
    AREA_COMUNE = "AREA_COMUNE"
    CAMPO_SPORTIVO = "CAMPO_SPORTIVO"


# --- Package 'Lavori' ---

class Frequenza(enum.Enum):
    GIORNALIERA = "GIORNALIERA"
    SETTIMANALE = "SETTIMANALE"
    MENSILE = "MENSILE"


class PrioritaTicket(enum.Enum):
    NORMALE = "NORMALE"
    ALTA = "ALTA"
    URGENTE = "URGENTE"


class StatoTicket(enum.Enum):
    APERTO = "APERTO"
    IN_LAVORAZIONE = "IN_LAVORAZIONE"
    SOSPESO = "SOSPESO"
    COMPLETATO = "COMPLETATO"
