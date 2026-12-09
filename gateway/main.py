"""API Gateway: ÚNICO punto de entrada para el frontend.
Mantiene las mismas rutas que tu servicio web original (/api/reto, /api/validar)."""
import os

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

POKEMON_URL = os.getenv("POKEMON_SERVICE_URL", "http://localhost:8001")
GAME_URL = os.getenv("GAME_SERVICE_URL", "http://localhost:8002")

app = FastAPI(title="Pokedex API Gateway", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


async def reenviar(request: Request, destino: str) -> Response:
    body = await request.body()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.request(
                request.method, destino, content=body,
                params=request.query_params,
                headers={"content-type": request.headers.get("content-type", "application/json")},
            )
    except httpx.RequestError:
        return Response('{"error":"Servicio no disponible"}', status_code=503,
                        media_type="application/json")
    return Response(r.content, status_code=r.status_code, media_type="application/json")


@app.get("/")
def home():
    return {"message": "Bienvenido a la Pokedex API (microservicios)"}


@app.get("/health")
async def health():
    estado = {}
    async with httpx.AsyncClient(timeout=5) as client:
        for nombre, url in (("pokemon-service", POKEMON_URL), ("game-service", GAME_URL)):
            try:
                estado[nombre] = (await client.get(f"{url}/health")).json()["status"]
            except Exception:
                estado[nombre] = "caído"
    return {"gateway": "ok", "servicios": estado}


@app.get("/api/reto")
async def reto(request: Request):
    return await reenviar(request, f"{POKEMON_URL}/pokemon/reto")


@app.get("/api/pokemon")
async def catalogo(request: Request):
    return await reenviar(request, f"{POKEMON_URL}/pokemon")


@app.post("/api/validar")
async def validar(request: Request):
    return await reenviar(request, f"{GAME_URL}/validar")


@app.get("/api/ranking")
async def ranking(request: Request):
    return await reenviar(request, f"{GAME_URL}/ranking")


@app.get("/api/historial/{jugador}")
async def historial(jugador: str, request: Request):
    return await reenviar(request, f"{GAME_URL}/historial/{jugador}")


# Azure: la misma aplicacion sirve los archivos del frontend.
# Registrar este mount AL FINAL para no interceptar /api ni /health.
from fastapi.staticfiles import StaticFiles
app.mount('/', StaticFiles(directory='/app/frontend', html=True), name='frontend')
