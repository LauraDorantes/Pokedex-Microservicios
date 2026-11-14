"""Microservicio 2: JUEGO. Base de datos propia (tabla `partidas`).
No tiene los datos de los Pokémon: se los pide al pokemon-service por HTTP."""
import os
import unicodedata
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Partida

POKEMON_SERVICE_URL = os.getenv("POKEMON_SERVICE_URL", "http://localhost:8001")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Game Service", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Intento(BaseModel):
    id_pokemon: int
    respuesta: str
    jugador: str = "Anónimo"


def normalizar(texto: str) -> str:
    """Quita acentos, espacios y mayúsculas para comparar."""
    texto = unicodedata.normalize("NFD", texto.strip().lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def estadisticas(db: Session, jugador: str) -> dict:
    intentos, aciertos = db.query(
        func.count(Partida.id),
        func.coalesce(func.sum(case((Partida.correcto.is_(True), 1), else_=0)), 0),
    ).filter(Partida.jugador == jugador).one()
    return {"aciertos": int(aciertos), "intentos": int(intentos)}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    return {"service": "game-service", "status": "ok", "partidas": db.query(Partida).count()}


@app.post("/validar")
def validar(intento: Intento, db: Session = Depends(get_db)):
    try:
        r = httpx.get(f"{POKEMON_SERVICE_URL}/pokemon/{intento.id_pokemon}", timeout=10)
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="pokemon-service no disponible")
    if r.status_code == 404:
        raise HTTPException(status_code=404, detail="Pokemon no encontrado")
    r.raise_for_status()
    p = r.json()

    correcto = normalizar(p["nombre"]) == normalizar(intento.respuesta)
    jugador = intento.jugador.strip()[:50] or "Anónimo"

    db.add(Partida(jugador=jugador, id_pokemon=p["id"],
                   respuesta=intento.respuesta.strip()[:100], correcto=correcto))
    db.commit()

    return {
        "correcto": correcto,
        "nombre_correcto": p["nombre"],
        "tipo": p["tipo"],
        "imagen_revelada": p["imagen_revelada"],
        "puntaje": estadisticas(db, jugador),
    }


@app.get("/ranking")
def ranking(db: Session = Depends(get_db)):
    aciertos = func.coalesce(func.sum(case((Partida.correcto.is_(True), 1), else_=0)), 0)
    intentos = func.count(Partida.id)
    filas = (db.query(Partida.jugador, aciertos, intentos)
               .group_by(Partida.jugador)
               .order_by(aciertos.desc(), intentos.asc())
               .limit(10).all())
    return [{"jugador": j, "aciertos": int(a), "intentos": int(i)} for j, a, i in filas]


@app.get("/historial/{jugador}")
def historial(jugador: str, db: Session = Depends(get_db)):
    filas = (db.query(Partida).filter(Partida.jugador == jugador)
               .order_by(Partida.fecha.desc()).limit(20).all())
    return [{"id_pokemon": f.id_pokemon, "respuesta": f.respuesta,
             "correcto": f.correcto, "fecha": f.fecha.isoformat()} for f in filas]
