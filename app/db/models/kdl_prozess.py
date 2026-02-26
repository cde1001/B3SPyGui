from sqlalchemy import Column, Integer, String, Text
from app.db.base import Base


class KdlProzess(Base):
    __tablename__ = "kdl_prozesse"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    beschreibung = Column(Text)
    verfuegbarkeitsanforderung = Column(String(20), nullable=False)  # sehr_hoch, hoch, normal
    begruendung = Column(Text)
