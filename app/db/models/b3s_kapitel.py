from sqlalchemy import Column, Integer, String, Text
from app.db.base import Base


class B3sKapitel(Base):
    __tablename__ = "b3s_kapitel"

    id = Column(Integer, primary_key=True, autoincrement=True)
    kapitel_nr = Column(String(20), unique=True, nullable=False)  # 5.1, 6.2.1, etc.
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
