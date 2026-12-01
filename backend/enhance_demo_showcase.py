from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import select

from app.database import DATABASE_FILE, SessionLocal
from app.models import Order, Product, Stock, StockMovement, Warehouse
from app.routers.forecast import forecast_product
from app.services.ml_forecasting import load_model, predict_daily

DATA_DIR = Path(__file__).resolve().parent / "data"
BACKUP_FILE = DATA_DIR / "stockpilot_before_showcase_tuning.db"


def backup_database() -> None:
    if BACKUP_FILE.exists():
        return
    source = sqlite3.connect(str(DATABASE_FILE), timeout=20)
    destination = sqlite3.connect(str(BACKUP_FILE))
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()


def stable_tail_factor(base_sales: float, today: date, model: dict) -> float:
    """Choose a small last-week lift that makes the ML outlook stable vs 30d."""
    future_dates = [today + timedelta(days=offset) for offset in range(1, 31)]
    best_factor = 1.0
    best_gap = float("inf")
    for step in range(25, 401):
        factor = step / 100
        last_30 = [max(1, round(base_sales))] * 23 + [max(1, round(base_sales * factor))] * 7
        recent = [max(1, round(base_sales))] * 120 + last_30
        recent_average = sum(last_30) / 30
        rolling = recent[-7:]
        projected = []
        for future_day in future_dates:
            value = predict_daily(model, future_day, sum(rolling[-7:]) / 7, 0)
            projected.append(value)
            rolling.append(value)
        gap = abs((sum(projected) / len(projected) - recent_average) / max(recent_average, 0.01))
        if gap < best_gap:
            best_factor, best_gap = factor, gap
    return best_factor


def main() -> None:
    backup_database()
    database = SessionLocal()
    try:
        today = date.today()
        history_start = today - timedelta(days=149)
        trend_names = ("rising", "stable", "falling")
        trained_model = load_model()
        if trained_model is None:
            raise RuntimeError("Trained demo model is missing; run python -m app.services.ml_forecasting first")
        changed_sales = 0
        topups = 0
        summaries = []
        products = database.scalars(
            select(Product).where(Product.sku.like("DEMO-%")).order_by(Product.sku)
        ).all()
        warehouses = database.scalars(
            select(Warehouse).where(Warehouse.name.like("DEMO - %")).order_by(Warehouse.name)
        ).all()

        if not products or not warehouses:
            raise RuntimeError("Run python seed_demo_catalog.py first")

        for product in products:
            product_number = int(product.sku.rsplit("-", 1)[1])
            trend = trend_names[(product_number - 1) % len(trend_names)]
            for warehouse_number, warehouse in enumerate(warehouses, start=1):
                stock = database.get(Stock, (product.id, warehouse.id))
                if stock is None:
                    continue
                starting_stock = stock.quantity
                stock_adjustment = 0

                prior_movements = database.scalars(
                    select(StockMovement).where(
                        StockMovement.product_id == product.id,
                        StockMovement.warehouse_id == warehouse.id,
                        StockMovement.reason == "DEMO historical sale",
                        StockMovement.created_at >= datetime.combine(history_start, time.min),
                        StockMovement.created_at < datetime.combine(today - timedelta(days=29), time.min),
                    )
                ).all()
                if not prior_movements:
                    continue
                base_daily_sales = sum(-row.quantity_change for row in prior_movements) / len(prior_movements)
                stable_factor = stable_tail_factor(base_daily_sales, today, trained_model) if trend == "stable" else 1.0

                recent_orders = database.scalars(
                    select(Order).where(
                        Order.type == "sale",
                        Order.product_id == product.id,
                        Order.warehouse_id == warehouse.id,
                        Order.created_at >= datetime.combine(today - timedelta(days=29), time.min),
                        Order.created_at < datetime.combine(today + timedelta(days=1), time.min),
                    )
                ).all()
                for order in recent_orders:
                    movement = database.scalar(
                        select(StockMovement).where(
                            StockMovement.product_id == product.id,
                            StockMovement.warehouse_id == warehouse.id,
                            StockMovement.reason == "DEMO historical sale",
                            StockMovement.created_at == order.created_at,
                            StockMovement.quantity_change == -order.quantity,
                        )
                    )
                    if movement is None:
                        continue
                    day = order.created_at.date()
                    day_index = (day - (today - timedelta(days=29))).days
                    progress = (day_index + 1) / 30
                    if trend == "rising":
                        factor = 0.48 + 1.04 * progress
                    elif trend == "falling":
                        factor = 1.52 - 1.04 * progress
                    else:
                        factor = stable_factor if day_index >= 23 else 1.0
                    # Small deterministic variation keeps the rising/falling demo legible.
                    rng = random.Random(product_number * 10000 + warehouse_number * 1000 + day.toordinal())
                    if trend != "stable":
                        factor *= rng.uniform(0.97, 1.03)
                    new_quantity = max(1, round(base_daily_sales * factor))
                    delta = new_quantity - order.quantity
                    if delta:
                        order.quantity = new_quantity
                        movement.quantity_change = -new_quantity
                        stock_adjustment -= delta
                        changed_sales += 1

                database.flush()
                result = forecast_product(product.id, warehouse.id, 30, database)
                sufficient = (product_number + warehouse_number) % 2 == 0
                ledger_stock = starting_stock + stock_adjustment
                if sufficient:
                    desired_stock = result["target_stock"] + product.reorder_level + 10 + product_number
                    final_stock = max(ledger_stock, desired_stock)
                else:
                    final_stock = max(1, ledger_stock)
                added = final_stock - ledger_stock
                stock.quantity = final_stock
                if added:
                    database.add(StockMovement(
                            product_id=product.id,
                            warehouse_id=warehouse.id,
                            quantity_change=added,
                            reason="DEMO stock coverage top-up",
                            created_at=datetime.combine(today, time(13, 0)),
                        ))
                    topups += 1
                summaries.append((product.sku, warehouse.name, trend, "sufficient" if sufficient else "reorder", stock.quantity, result["target_stock"]))

        database.commit()
        print(f"Updated recent synthetic sales rows: {changed_sales}")
        print(f"Added stock top-ups: {topups}")
        for row in summaries:
            print(" | ".join(map(str, row)))
        print(f"Backup saved at: {BACKUP_FILE}")
    except Exception:
        database.rollback()
        raise
    finally:
        database.close()


if __name__ == "__main__":
    main()
