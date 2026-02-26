from sqlalchemy import Column, Integer, String, Boolean, Text
from app.db.base import Base


class Anforderung(Base):
    __tablename__ = "anforderungen"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anf_id = Column(String(10), unique=True, nullable=False)  # ANF-0001
    kapitel_nr = Column(String(20), nullable=False)  # 6.2.1, 6.3.2, etc.
    kapitel_titel = Column(String(300))
    deklaration = Column(String(10), nullable=False)  # MUSS, SOLL, KANN
    beschreibung = Column(Text, nullable=False)
    aufgehoben = Column(Boolean, default=False)
