# Exercises every endpoint against a running server (start with
# `uvicorn app.main:app` first, and generate data/sample_statement_3000.csv
# via generate_sample_statement.py if it doesn't exist yet).
import sys
import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
STATEMENT_PATH = "data/sample_statement_3000.csv"

passed = 0
failed = 0


def check(label, condition, detail=""):
    global passed, failed
    if condition:
        print(f"  PASS  {label}")
        passed += 1
    else:
        print(f"  FAIL  {label} -- {detail}")
        failed += 1


def main():
    r = requests.get(f"{BASE}/health")
    check("GET /health", r.status_code == 200 and r.json().get("status") == "ok", r.text)

    r = requests.get(f"{BASE}/api/categories")
    check("GET /api/categories", r.status_code == 200 and len(r.json()["data"]) == 14, r.text)

    with open(STATEMENT_PATH, "rb") as f:
        r = requests.post(f"{BASE}/api/imports", files={"file": ("sample.csv", f, "text/csv")})
    check("POST /api/imports", r.status_code == 200, r.text)
    import_json = r.json()
    check("  import row_count == 3000", import_json.get("row_count") == 3000, import_json)
    check("  import categorized_pct is plausible", 60 < import_json.get("categorized_pct", 0) <= 100, import_json)
    batch_id = import_json.get("import_batch_id")

    r = requests.post(f"{BASE}/api/imports", files={"file": ("bad.csv", b"not,a,valid,csv\n1,2", "text/csv")})
    check("POST /api/imports (missing columns -> 400)", r.status_code == 400, r.text)

    r = requests.get(f"{BASE}/api/imports")
    check("GET /api/imports", r.status_code == 200 and len(r.json()["data"]) >= 1, r.text)

    r = requests.get(f"{BASE}/api/transactions?limit=10")
    check("GET /api/transactions", r.status_code == 200 and len(r.json()["data"]) == 10, r.text)

    r = requests.get(f"{BASE}/api/transactions?needs_review=true&limit=5")
    check(
        "GET /api/transactions?needs_review=true",
        r.status_code == 200 and all(t["needs_review"] for t in r.json()["data"]),
        r.text,
    )

    r = requests.get(f"{BASE}/api/transactions?category=Dining&limit=5")
    check(
        "GET /api/transactions?category=Dining",
        r.status_code == 200 and all(t["category"] == "Dining" for t in r.json()["data"]),
        r.text,
    )

    r = requests.get(f"{BASE}/api/transactions?import_batch_id={batch_id}&limit=1")
    check("GET /api/transactions?import_batch_id=", r.status_code == 200, r.text)

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
