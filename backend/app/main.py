from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, engine
import app.models  # noqa: F401
from app.routes import ai, auth, dashboard, invoice, ledger, parties, settings as settings_route, stock
from app.services.pdf_generator import build_upi_link
from app.services.qr_pure import generate_qr_svg


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if not str(engine.url).startswith("sqlite"):
        migrations = [
            "ALTER TABLE parties ADD COLUMN IF NOT EXISTS upi_id VARCHAR(120)",
            "ALTER TABLE stock_items ALTER COLUMN units_per_pack TYPE DOUBLE PRECISION",
            "ALTER TABLE stock_items ALTER COLUMN stock_in_base_units TYPE DOUBLE PRECISION",
            "ALTER TABLE stock_items ALTER COLUMN reorder_level TYPE DOUBLE PRECISION",
            "ALTER TABLE stock_movements ALTER COLUMN change_qty TYPE DOUBLE PRECISION",
            "ALTER TABLE invoice_items ALTER COLUMN qty TYPE DOUBLE PRECISION",
            "ALTER TABLE invoice_items ALTER COLUMN base_units_total TYPE DOUBLE PRECISION",
        ]
        for stmt in migrations:
            try:
                with engine.begin() as conn:
                    conn.execute(text(stmt))
            except Exception:
                pass
    yield


app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(parties.router)
app.include_router(stock.router)
app.include_router(invoice.router)
app.include_router(ledger.router)
app.include_router(ai.router)
app.include_router(settings_route.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "project": settings.PROJECT_NAME}


@app.get("/api/qr.svg")
def get_dynamic_qr_svg(
    upi_id: str,
    name: str = "Merchant",
    amount: str = "0",
    note: str = "Wholesale Payment",
):
    clean_upi = upi_id.strip()
    if not clean_upi:
        raise HTTPException(status_code=400, detail="upi_id is required")
    try:
        amt = float(amount or 0)
    except ValueError:
        amt = 0.0
    uri = build_upi_link(amt, note.strip() or "Wholesale Payment", clean_upi, name.strip() or "Merchant")
    svg = generate_qr_svg(uri, box_size=4, border=3)
    return Response(content=svg, media_type="image/svg+xml")
