import requests
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from models.customer import Customer

MOCK_SERVER_URL = "http://mock-server:5000"


def fetch_all_customers() -> list[dict]:
    """Fetch all customers from the mock server, handling pagination automatically."""
    customers = []
    page = 1
    limit = 10

    while True:
        response = requests.get(
            f"{MOCK_SERVER_URL}/api/customers",
            params={"page": page, "limit": limit},
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()

        batch = payload.get("data", [])
        customers.extend(batch)

        total = payload.get("total", 0)
        if len(customers) >= total or not batch:
            break

        page += 1

    return customers


def _parse_record(record: dict) -> dict:
    """Convert raw JSON fields to Python types suitable for the DB model."""
    dob = record.get("date_of_birth")
    created = record.get("created_at")
    balance = record.get("account_balance")

    return {
        "customer_id": record["customer_id"],
        "first_name": record["first_name"],
        "last_name": record["last_name"],
        "email": record["email"],
        "phone": record.get("phone"),
        "address": record.get("address"),
        "date_of_birth": date.fromisoformat(dob) if dob else None,
        "account_balance": Decimal(str(balance)) if balance is not None else None,
        "created_at": datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None,
    }


def upsert_customers(db: Session, records: list[dict]) -> int:
    """Upsert customer records into PostgreSQL. Returns the number of records processed."""
    if not records:
        return 0

    parsed = [_parse_record(r) for r in records]

    stmt = insert(Customer).values(parsed)
    stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "first_name": stmt.excluded.first_name,
            "last_name": stmt.excluded.last_name,
            "email": stmt.excluded.email,
            "phone": stmt.excluded.phone,
            "address": stmt.excluded.address,
            "date_of_birth": stmt.excluded.date_of_birth,
            "account_balance": stmt.excluded.account_balance,
            "created_at": stmt.excluded.created_at,
        },
    )
    db.execute(stmt)
    db.commit()
    return len(parsed)
