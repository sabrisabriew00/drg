"""FastAPI application entrypoint for the DRG ERP."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import categories, products, stock, warehouses
from app.core.config import settings
from app.core.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup. For real deployments use Alembic migrations.
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Inventory & Products module of the DRG ERP system.",
    lifespan=lifespan,
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(categories.router, prefix="/api")
app.include_router(products.router, prefix="/api")
app.include_router(warehouses.router, prefix="/api")
app.include_router(stock.router, prefix="/api")
