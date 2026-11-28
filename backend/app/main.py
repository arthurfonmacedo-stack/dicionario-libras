import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import SessionLocal
from .erros import ErroDominio
from .routers import auth, dicionario, notificacoes, propostas
from .services.midia import executar_descartes

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    try:
        with SessionLocal() as db:
            apagados = executar_descartes(db)
            if apagados:
                logging.getLogger("descarte").info("%s vídeo(s) descartado(s)", apagados)
    except Exception as exc:  # o servidor sobe mesmo se o banco ainda não existir
        logging.getLogger("descarte").warning("Descarte não executado: %s", exc)
    yield


def criar_app() -> FastAPI:
    app = FastAPI(title="Dicionário de Libras", version="0.1.0", lifespan=ciclo_de_vida)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ErroDominio)
    async def tratar_erro_dominio(_: Request, exc: ErroDominio):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.mensagem})

    for modulo in (auth, dicionario, propostas, notificacoes):
        app.include_router(modulo.router, prefix="/api")

    settings.media_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/media", StaticFiles(directory=settings.media_dir), name="media")
    return app


app = criar_app()
