import time
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.config import settings
from app.models import ImportBatch, Category
from app.import_service import parse_csv, categorize_dataframe, insert_batched, InvalidStatementError

router = APIRouter()


@router.post("/imports")
async def create_import(file: UploadFile = File(...), db: Session = Depends(get_db)):
    overall_start = time.perf_counter()

    try:
        df = parse_csv(file.file)
    except InvalidStatementError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {err}")

    if len(df) > settings.max_upload_rows:
        raise HTTPException(status_code=413, detail=f"CSV has {len(df)} rows, max is {settings.max_upload_rows}")

    category_name_to_id = {c.name: c.id for c in db.query(Category).all()}
    df = categorize_dataframe(df, category_name_to_id)

    batch = ImportBatch(filename=file.filename, row_count=len(df))
    db.add(batch)
    db.commit()
    db.refresh(batch)

    insert_batched(db, batch.id, df)

    categorized_count = int((~df["needs_review"]).sum())
    needs_review_count = int(df["needs_review"].sum())
    total_duration_ms = (time.perf_counter() - overall_start) * 1000

    batch.categorized_count = categorized_count
    batch.needs_review_count = needs_review_count
    batch.import_duration_ms = round(total_duration_ms, 2)
    db.commit()

    return {
        "import_batch_id": batch.id,
        "filename": batch.filename,
        "row_count": batch.row_count,
        "categorized_count": categorized_count,
        "needs_review_count": needs_review_count,
        "categorized_pct": round(100 * categorized_count / batch.row_count, 1) if batch.row_count else 0,
        "import_duration_ms": round(total_duration_ms, 2),
    }


@router.get("/imports")
def list_imports(db: Session = Depends(get_db)):
    rows = db.query(ImportBatch).order_by(ImportBatch.uploaded_at.desc()).all()
    return {
        "data": [
            {
                "id": b.id,
                "filename": b.filename,
                "uploaded_at": b.uploaded_at.isoformat(),
                "row_count": b.row_count,
                "categorized_count": b.categorized_count,
                "needs_review_count": b.needs_review_count,
                "import_duration_ms": float(b.import_duration_ms),
            }
            for b in rows
        ]
    }
