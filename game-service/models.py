from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Integer, String
from database import Base


class Partida(Base):
    """Cada intento de un jugador queda registrado (historial)."""
    __tablename__ = "partidas"

    id = Column(Integer, primary_key=True, index=True)
    jugador = Column(String(50), index=True, nullable=False)
    id_pokemon = Column(Integer, nullable=False)   # referencia lógica al otro servicio (sin FK)
    respuesta = Column(String(100), nullable=False)
    correcto = Column(Boolean, nullable=False)
    fecha = Column(DateTime, default=datetime.utcnow)
