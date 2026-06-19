# DRG ERP

A modular ERP system built with **FastAPI** + **SQLAlchemy**. This first
release implements the **Inventory & Products** module:

- **Products** — item master with SKU, pricing, units, reorder level, category.
- **Categories** — nestable product categories.
- **Warehouses** — storage locations.
- **Stock levels** — current on-hand quantity per product per warehouse.
- **Stock movements** — an immutable ledger of every inventory change
  (`IN`, `OUT`, `ADJUSTMENT`, `TRANSFER`) that keeps stock levels in sync.

## Architecture

```
app/
├── main.py            # FastAPI app + router wiring
├── core/
│   ├── config.py      # settings (env / .env)
│   └── database.py    # engine, session, declarative Base
├── models/            # SQLAlchemy ORM models
├── schemas/           # Pydantic request/response models
├── services/          # business logic (stock movement engine)
└── api/routes/        # HTTP endpoints (categories, products, warehouses, stock)
tests/                 # pytest suite (in-memory SQLite)
```

Stock movements are the source of truth. `StockLevel` rows are a derived
running total that `services/stock_service.py` updates atomically — a movement
that would drive stock negative (or a transfer that can't be fully sourced) is
rejected and rolled back, so the ledger and on-hand totals never diverge.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Optional: configure the database (defaults to a local SQLite file)
cp .env.example .env

uvicorn app.main:app --reload
```

Then open the interactive API docs at <http://localhost:8000/docs>.

By default the app uses SQLite (`drg.db`) for zero-setup local runs. For
PostgreSQL, set `DATABASE_URL` in `.env`:

```
DATABASE_URL="postgresql+psycopg2://erp:erp@localhost:5432/drg"
```

## API overview

All endpoints are prefixed with `/api`.

| Method | Path                     | Description                          |
|--------|--------------------------|--------------------------------------|
| GET    | `/health`                | Liveness check                       |
| CRUD   | `/api/categories`        | Manage product categories            |
| CRUD   | `/api/products`          | Manage products (search/filter on list) |
| CRUD   | `/api/warehouses`        | Manage warehouses                    |
| POST   | `/api/stock/movements`   | Record a stock movement              |
| GET    | `/api/stock/movements`   | List movements (filterable)          |
| GET    | `/api/stock/levels`      | Current on-hand stock levels         |

### Example: receive stock, then transfer

```bash
# Receive 10 units into warehouse A
curl -X POST localhost:8000/api/stock/movements -H 'Content-Type: application/json' \
  -d '{"product_id":1,"warehouse_id":1,"type":"IN","quantity":10}'

# Move 3 units from warehouse A to warehouse B
curl -X POST localhost:8000/api/stock/movements -H 'Content-Type: application/json' \
  -d '{"product_id":1,"warehouse_id":1,"dest_warehouse_id":2,"type":"TRANSFER","quantity":3}'
```

## Tests

```bash
pytest
```

## Roadmap

Future modules (Sales & Orders, Purchasing, Accounting, HR) plug in as
additional `models/`, `schemas/`, `services/`, and `api/routes/` packages.
