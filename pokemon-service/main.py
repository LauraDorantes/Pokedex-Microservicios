"""Microservicio 1: CATÁLOGO. Dueño de la base de datos de Pokémon (tabla `pokemon`)."""
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from data import POKEDEX_DB
from database import Base, SessionLocal, engine
from models import Pokemon


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(Pokemon).count() == 0:
            db.add_all(Pokemon(**p) for p in POKEDEX_DB)
            db.commit()
        # En PostgreSQL el contador de ids no avanza al insertar ids manuales (seed):
        # lo sincronizamos con el id más alto para que los POST nuevos no choquen.
        if engine.dialect.name == "postgresql":
            db.execute(text(
                "SELECT setval(pg_get_serial_sequence('pokemon', 'id'), "
                "(SELECT COALESCE(MAX(id), 1) FROM pokemon))"
            ))
            db.commit()
    yield


app = FastAPI(title="Pokemon Service", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class PokemonNuevo(BaseModel):
    nombre: str
    tipo: str
    pista: str
    imagen_silueta: str
    imagen_revelada: str


@app.get("/health")
def health(db: Session = Depends(get_db)):
    return {"service": "pokemon-service", "status": "ok", "total": db.query(Pokemon).count()}


@app.get("/pokemon")
def listar(tipo: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Pokemon)
    if tipo:
        q = q.filter(Pokemon.tipo.ilike(f"%{tipo}%"))
    return [{"id": p.id, "nombre": p.nombre, "tipo": p.tipo, "imagen": p.imagen_revelada}
            for p in q.order_by(Pokemon.id).all()]


@app.get("/pokemon/reto")
def reto(db: Session = Depends(get_db)):
    """Pokémon aleatorio SIN revelar el nombre (para el juego)."""
    p = db.query(Pokemon).order_by(func.random()).first()
    if not p:
        raise HTTPException(status_code=404, detail="Catálogo vacío")
    return {"id": p.id, "pista": p.pista, "imagen_silueta": p.imagen_silueta}


@app.get("/pokemon/{pokemon_id}")
def detalle(pokemon_id: int, db: Session = Depends(get_db)):
    p = db.get(Pokemon, pokemon_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pokemon no encontrado")
    return p.to_dict()


@app.post("/pokemon", status_code=201)
def crear(nuevo: PokemonNuevo, db: Session = Depends(get_db)):
    if db.query(Pokemon).filter(func.lower(Pokemon.nombre) == nuevo.nombre.lower()).first():
        raise HTTPException(status_code=409, detail="Ese Pokémon ya existe")
    p = Pokemon(**nuevo.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p.to_dict()


@app.delete("/pokemon/{pokemon_id}")
def eliminar(pokemon_id: int, db: Session = Depends(get_db)):
    p = db.get(Pokemon, pokemon_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pokemon no encontrado")
    db.delete(p)
    db.commit()
    return {"eliminado": pokemon_id}
