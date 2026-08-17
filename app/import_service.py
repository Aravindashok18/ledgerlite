import time
import pandas as pd
from app.categorizer import categorize

REQUIRED_COLUMNS = {"date", "description", "amount"}


class InvalidStatementError(Exception):
    pass


def parse_csv(file_obj) -> pd.DataFrame:
    df = pd.read_csv(file_obj)
    df.columns = [c.strip().lower() for c in df.columns]
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise InvalidStatementError(f"CSV missing required columns: {sorted(missing)}")

    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["amount"] = pd.to_numeric(df["amount"])
    df["description"] = df["description"].astype(str)
    return df


def categorize_dataframe(df: pd.DataFrame, category_name_to_id: dict) -> pd.DataFrame:
    categories = []
    needs_review_flags = []
    for description in df["description"]:
        category, needs_review = categorize(description)
        categories.append(category_name_to_id.get(category) if category else None)
        needs_review_flags.append(needs_review)
    df = df.copy()
    df["category_id"] = categories
    df["needs_review"] = needs_review_flags
    return df


def insert_batched(db, import_batch_id: int, df: pd.DataFrame) -> float:
    """Single bulk insert for the whole DataFrame. Returns elapsed ms."""
    start = time.perf_counter()
    mappings = [
        {
            "import_batch_id": import_batch_id,
            "posted_date": row.date,
            "description": row.description,
            "amount": row.amount,
            "category_id": row.category_id,
            "needs_review": bool(row.needs_review),
        }
        for row in df.itertuples(index=False)
    ]
    db.bulk_insert_mappings(_transaction_mapper(db), mappings)
    db.commit()
    return (time.perf_counter() - start) * 1000


def insert_row_by_row(db, import_batch_id: int, df: pd.DataFrame) -> float:
    """One INSERT + commit per row -- the naive path benchmarked against
    insert_batched() in scripts/benchmark_import.py."""
    from app.models import Transaction

    start = time.perf_counter()
    for row in df.itertuples(index=False):
        db.add(
            Transaction(
                import_batch_id=import_batch_id,
                posted_date=row.date,
                description=row.description,
                amount=row.amount,
                category_id=row.category_id,
                needs_review=bool(row.needs_review),
            )
        )
        db.commit()
    return (time.perf_counter() - start) * 1000


def _transaction_mapper(db):
    from app.models import Transaction

    return Transaction
