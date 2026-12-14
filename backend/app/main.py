
from fastapi import FastAPI, HTTPException

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.db.session import engine

from app.routers import (
    produtos,
    clientes,
    estoque,
    vendas,
    financeiro,
    cancelamentos
)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Sistema de gestão de revenda de gás e água."
    )
)


app.include_router(produtos.router)
app.include_router(clientes.router)
app.include_router(estoque.router)
app.include_router(vendas.router)
app.include_router(financeiro.router)
app.include_router(cancelamentos.router)


@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online"
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "api": "online",
            "database": "connected"
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Banco de dados indisponível."
        )
