from sqlalchemy import Column, Integer, String, Text
from app.db.base import Base


class Schutzziel(Base):
    __tablename__ = "schutzziele"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), unique=True, nullable=False)  # V, I, A
    name = Column(String(100), nullable=False)
    description = Column(Text)
