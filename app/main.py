"""FastAPI application entrypoint for the DRG ERP + AI Accountant."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import categories, products, stock, warehouses
from app.api.routes import auth, bookkeeping, reporting, invoices, tax, contacts, ai_chat, dashboard
from app.core.config import settings
from app.core.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI Accountant SaaS — bookkeeping, invoicing, tax, and financial AI for small businesses.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# Legacy ERP routes
app.include_router(categories.router, prefix="/api")
app.include_router(products.router, prefix="/api")
app.include_router(warehouses.router, prefix="/api")
app.include_router(stock.router, prefix="/api")

# AI Accountant routes
app.include_router(auth.router, prefix="/api")
app.include_router(bookkeeping.router, prefix="/api")
app.include_router(reporting.router, prefix="/api")
app.include_router(invoices.router, prefix="/api")
app.include_router(tax.router, prefix="/api")
app.include_router(contacts.router, prefix="/api")
app.include_router(ai_chat.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
