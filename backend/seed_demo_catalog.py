from __future__ import annotations

import csv
import random
import sqlite3
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import select

from app.database import DATABASE_FILE, SessionLocal
from app.models import Order, Product, Stock, StockMovement, Warehouse

DATA_DIR = Path(__file__).resolve().parent / "data"
SALES_FILE = DATA_DIR / "synthetic_sales.csv"
BACKUP_FILE = DATA_DIR / "stockpilot_before_demo_catalog_seed.db"
HISTORY_DAYS = 150

PRODUCTS = [
    ("DEMO-001", "DEMO - Notebook", 12),
    ("DEMO-002", "DEMO - Ballpoint Pens", 15),
    ("DEMO-003", "DEMO - Pencil Pack", 10),
    ("DEMO-004", "DEMO - Sketchbook", 8),
    ("DEMO-005", "DEMO - School Backpack", 6),
    ("DEMO-006", "DEMO - Scientific Calculator", 5),
    ("DEMO-007", "DEMO - Stainless Water Bottle", 8),
    ("DEMO-008", "DEMO - USB Drive 32GB", 7),
    ("DEMO-009", "DEMO - Desk Lamp", 5),
    ("DEMO-010", "DEMO - Wireless Mouse", 6),
    ("DEMO-011", "DEMO - Keyboard", 5),
    ("DEMO-012", "DEMO - Wired Earphones", 8),
    ("DEMO-013", "DEMO - Phone Charger", 7),
    ("DEMO-014", "DEMO - Power Bank", 5),
    ("DEMO-015", "DEMO - Lunch Box", 8),
]
WAREHOUSES = [
    ("DEMO - Mumbai Warehouse", "Mumbai"),
    ("DEMO - Delhi Warehouse", "Delhi"),
]


def backup_database() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if BACKUP_FILE.exists():
        return
    source = sqlite3.connect(str(DATABASE_FILE), timeout=20)
    destination = sqlite3.connect(str(BACKUP_FILE))
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()


def load_sales_profiles() -> dict[tuple[str, str], list[int]]:
    if not SALES_FILE.exists():
        raise FileNotFoundError(
            f"{SALES_FILE} is missing. Run: python -m app.services.ml_forecasting"
        )
    values: dict[tuple[str, str], list[int]] = {}
    with SALES_FILE.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            key = (row["product_code"], row["warehouse_code"])
            values.setdefault(key, []).append(int(row["units_sold"]))
    return {key: rows[-HISTORY_DAYS:] for key, rows in values.items()}


def main() -> None:
    backup_database()
    profiles = load_sales_profiles()
    database = SessionLocal()
    try:
        demo_products = {}
        for index, (sku, name, reorder_level) in enumerate(PRODUCTS, start=1):
            product = database.scalar(select(Product).where(Product.sku == sku))
            if product is None:
                product = Product(sku=sku, name=name, reorder_level=reorder_level)
                database.add(product)
                database.flush()
            demo_products[index] = product

        demo_warehouses = {}
        for index, (name, location) in enumerate(WAREHOUSES, start=1):
            warehouse = database.scalar(select(Warehouse).where(Warehouse.name == name))
            if warehouse is None:
                warehouse = Warehouse(name=name, location=location)
                database.add(warehouse)
                database.flush()
            demo_warehouses[index] = warehouse

        today = date.today()
        first_day = today - timedelta(days=HISTORY_DAYS - 1)
        orders_added = 0
        movements_added = 0
        pairs_seeded = 0
        rng = random.Random(20261121)

        for product_number, product in demo_products.items():
            for warehouse_number, warehouse in demo_warehouses.items():
                already_seeded = database.scalar(
                    select(StockMovement.id).where(
                        StockMovement.product_id == product.id,
                        StockMovement.warehouse_id == warehouse.id,
                        StockMovement.reason == "DEMO opening balance",
                    ).limit(1)
                )
                if already_seeded:
                    continue

                profile = profiles[(f"DEMO-P{product_number:02d}", f"DEMO-W{warehouse_number:02d}")]
                if len(profile) != HISTORY_DAYS:
                    raise ValueError("Synthetic history profile is incomplete")

                current_quantity = product.reorder_level + rng.randint(8, 35)
                total_sold = sum(profile)
                opening_quantity = current_quantity + total_sold
                database.add(Stock(
                    product_id=product.id,
                    warehouse_id=warehouse.id,
                    quantity=current_quantity,
                ))
                database.add(StockMovement(
                    product_id=product.id,
                    warehouse_id=warehouse.id,
                    quantity_change=opening_quantity,
                    reason="DEMO opening balance",
                    created_at=datetime.combine(first_day - timedelta(days=1), time(12, 0)),
                ))
                movements_added += 1

                for offset, quantity in enumerate(profile):
                    sale_day = first_day + timedelta(days=offset)
                    if quantity <= 0:
                        continue
                    sold_at = datetime.combine(sale_day, time(12, 0))
                    database.add(Order(
                        type="sale",
                        product_id=product.id,
                        warehouse_id=warehouse.id,
                        quantity=quantity,
                        created_at=sold_at,
                    ))
                    database.add(StockMovement(
                        product_id=product.id,
                        warehouse_id=warehouse.id,
                        quantity_change=-quantity,
                        reason="DEMO historical sale",
                        created_at=sold_at,
                    ))
                    orders_added += 1
                    movements_added += 1
                pairs_seeded += 1

        database.commit()
        print(f"Demo products available: {len(demo_products)}")
        print(f"Demo warehouses available: {len(demo_warehouses)}")
        print(f"Product/warehouse combinations seeded: {pairs_seeded}")
        print(f"Synthetic sales orders added: {orders_added}")
        print(f"Audit movements added: {movements_added}")
        print(f"History covers: {first_day.isoformat()} through {today.isoformat()}")
        print(f"Backup saved at: {BACKUP_FILE}")
    except Exception:
        database.rollback()
        raise
    finally:
        database.close()


if __name__ == "__main__":
    main()
