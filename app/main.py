import logging
from fastapi import FastAPI
from app.config import settings
from app.logging_middleware import RequestLoggingMiddleware
from app.db import Base, engine, SessionLocal
from app.categorizer import CATEGORY_NAMES
from app.models import Category
from app.routers import health, imports, transactions, categories

logging.basicConfig(level=settings.log_level.upper())

app = FastAPI(title="LedgerLite", version="1.0.0")
app.add_middleware(RequestLoggingMiddleware)

app.include_router(health.router, tags=["health"])
app.include_router(imports.router, prefix="/api", tags=["imports"])
app.include_router(transactions.router, prefix="/api", tags=["transactions"])
app.include_router(categories.router, prefix="/api", tags=["categories"])


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = {c.name for c in db.query(Category).all()}
        for name in CATEGORY_NAMES:
            if name not in existing:
                db.add(Category(name=name))
        db.commit()
    finally:
        db.close()
