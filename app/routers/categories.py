from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Category

router = APIRouter()


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    rows = db.query(Category).order_by(Category.name).all()
    return {"data": [{"id": c.id, "name": c.name} for c in rows]}
