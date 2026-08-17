# Measures (1) full CSV ingest+categorize+write time for the 3,000-row
# sample statement, and (2) row-by-row insert+commit vs a single batched
# insert, on the same data. Run scripts/generate_sample_statement.py first.
import sys
import time

sys.path.insert(0, ".")

from app.db import Base, engine, SessionLocal
from app.models import Category, ImportBatch, Transaction
from app.categorizer import CATEGORY_NAMES
from app.import_service import parse_csv, categorize_dataframe, insert_batched, insert_row_by_row

STATEMENT_PATH = sys.argv[1] if len(sys.argv) > 1 else "data/sample_statement_3000.csv"


def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    for name in CATEGORY_NAMES:
        db.add(Category(name=name))
    db.commit()
    return db


def main():
    db = setup_db()

    print(f"Loading {STATEMENT_PATH} ...")
    parse_start = time.perf_counter()
    with open(STATEMENT_PATH, "rb") as f:
        df = parse_csv(f)
    parse_ms = (time.perf_counter() - parse_start) * 1000

    category_name_to_id = {c.name: c.id for c in db.query(Category).all()}

    categorize_start = time.perf_counter()
    df = categorize_dataframe(df, category_name_to_id)
    categorize_ms = (time.perf_counter() - categorize_start) * 1000

    categorized = int((~df["needs_review"]).sum())
    needs_review = int(df["needs_review"].sum())
    total = len(df)

    print(f"\nRows: {total}")
    print(f"Auto-categorized: {categorized} ({100 * categorized / total:.1f}%)")
    print(f"Needs review: {needs_review} ({100 * needs_review / total:.1f}%)")
    print(f"Parse time: {parse_ms:.1f}ms")
    print(f"Categorize time: {categorize_ms:.1f}ms")

    # --- Full pipeline (parse + categorize + batched write) end-to-end ---
    db2 = setup_db()
    category_name_to_id2 = {c.name: c.id for c in db2.query(Category).all()}
    e2e_start = time.perf_counter()
    with open(STATEMENT_PATH, "rb") as f:
        df_e2e = parse_csv(f)
    df_e2e = categorize_dataframe(df_e2e, category_name_to_id2)
    batch = ImportBatch(filename="sample_statement_3000.csv", row_count=len(df_e2e))
    db2.add(batch)
    db2.commit()
    db2.refresh(batch)
    insert_batched(db2, batch.id, df_e2e)
    e2e_ms = (time.perf_counter() - e2e_start) * 1000
    print(f"\nFull pipeline (parse -> categorize -> batched write) for {total} rows: {e2e_ms:.1f}ms")

    # --- Row-by-row vs batched insert, same data, isolated batches ---
    db_naive = setup_db()
    cat_map = {c.name: c.id for c in db_naive.query(Category).all()}
    df_bench = categorize_dataframe(parse_csv(open(STATEMENT_PATH, "rb")), cat_map)

    batch_naive = ImportBatch(filename="naive", row_count=len(df_bench))
    db_naive.add(batch_naive)
    db_naive.commit()
    db_naive.refresh(batch_naive)
    naive_ms = insert_row_by_row(db_naive, batch_naive.id, df_bench)

    db_batched = setup_db()
    cat_map2 = {c.name: c.id for c in db_batched.query(Category).all()}
    df_bench2 = categorize_dataframe(parse_csv(open(STATEMENT_PATH, "rb")), cat_map2)
    batch_batched = ImportBatch(filename="batched", row_count=len(df_bench2))
    db_batched.add(batch_batched)
    db_batched.commit()
    db_batched.refresh(batch_batched)
    batched_ms = insert_batched(db_batched, batch_batched.id, df_bench2)

    print(f"\nInsert-only timing for {len(df_bench)} rows:")
    print(f"  Row-by-row (INSERT + commit per row): {naive_ms:.1f}ms")
    print(f"  Batched (single bulk_insert_mappings): {batched_ms:.1f}ms")
    print(f"  {naive_ms / batched_ms:.1f}x faster")


if __name__ == "__main__":
    main()
