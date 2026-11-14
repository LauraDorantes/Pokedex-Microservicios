from sqlalchemy import Column, Integer, String
from database import Base


class Pokemon(Base):
    __tablename__ = "pokemon"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), unique=True, nullable=False)
    tipo = Column(String(50), nullable=False)
    pista = Column(String(300), nullable=False)
    imagen_silueta = Column(String(300), nullable=False)
    imagen_revelada = Column(String(300), nullable=False)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}
