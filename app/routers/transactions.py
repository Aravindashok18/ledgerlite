from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db import get_db
from app.models import Transaction, Category

router = APIRouter()


@router.get("/transactions")
def list_transactions(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
    category: Optional[str] = None,
    needs_review: Optional[bool] = None,
    import_batch_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Transaction).outerjoin(Category)

    if category:
        q = q.filter(Category.name == category)
    if needs_review is not None:
        q = q.filter(Transaction.needs_review == needs_review)
    if import_batch_id is not None:
        q = q.filter(Transaction.import_batch_id == import_batch_id)

    total = q.with_entities(func.count(Transaction.id)).scalar()
    rows = (
        q.order_by(Transaction.posted_date.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    data = [
        {
            "id": t.id,
            "posted_date": t.posted_date.isoformat(),
            "description": t.description,
            "amount": float(t.amount),
            "category": t.category.name if t.category else None,
            "needs_review": t.needs_review,
        }
        for t in rows
    ]

    return {
        "data": data,
        "page": page,
        "limit": limit,
        "total": total,
        "totalPages": max(1, -(-total // limit)),
    }
