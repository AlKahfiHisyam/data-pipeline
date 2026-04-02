from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from database import engine, get_db, Base
from models.customer import Customer
from services.ingestion import fetch_all_customers, upsert_customers

# Create tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pipeline Service")


@app.post("/api/ingest")
def ingest(db: Session = Depends(get_db)):
    """Fetch all customers from the mock server and upsert into PostgreSQL."""
    try:
        records = fetch_all_customers()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch from mock server: {e}")

    try:
        count = upsert_customers(db, records)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

    return {"status": "success", "records_processed": count}


@app.get("/api/customers")
def list_customers(page: int = 1, limit: int = 10, db: Session = Depends(get_db)):
    """Return paginated customers from PostgreSQL."""
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="page and limit must be positive integers")

    total = db.scalar(select(func.count()).select_from(Customer))
    offset = (page - 1) * limit
    rows = db.execute(select(Customer).offset(offset).limit(limit)).scalars().all()

    data = [
        {
            "customer_id": r.customer_id,
            "first_name": r.first_name,
            "last_name": r.last_name,
            "email": r.email,
            "phone": r.phone,
            "address": r.address,
            "date_of_birth": r.date_of_birth.isoformat() if r.date_of_birth else None,
            "account_balance": float(r.account_balance) if r.account_balance is not None else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

    return {"data": data, "total": total, "page": page, "limit": limit}


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    """Return a single customer by customer_id or 404."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")

    return {
        "customer_id": customer.customer_id,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "phone": customer.phone,
        "address": customer.address,
        "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
        "account_balance": float(customer.account_balance) if customer.account_balance is not None else None,
        "created_at": customer.created_at.isoformat() if customer.created_at else None,
    }
