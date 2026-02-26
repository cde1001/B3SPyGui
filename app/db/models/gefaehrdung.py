from sqlalchemy import Column, Integer, String, Text
from app.db.base import Base


class Gefaehrdung(Base):
    __tablename__ = "gefaehrdungen"

    id = Column(Integer, primary_key=True, autoincrement=True)
    kennung = Column(String(20), unique=True, nullable=False)  # BED 1, SWS 1, GEF 1
    typ = Column(String(20), nullable=False)  # Bedrohung, Schwachstelle, Gefaehrdung
    beschreibung = Column(Text, nullable=False)
