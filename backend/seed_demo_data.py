from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import Order, Product, Warehouse


database = SessionLocal()

try:
    product = database.scalar(
        select(Product).where(Product.sku == "SKU-001")
    )
    warehouse = database.scalar(
        select(Warehouse).where(Warehouse.name == "Main Warehouse")
    )

    if product is None or warehouse is None:
        print("Create SKU-001 and Main Warehouse first.")
    else:
        sample_sales = [2, 3, 2, 4, 3, 5]
        added = 0

        for offset, quantity in enumerate(sample_sales):
            sale_day = date.today() - timedelta(days=6 - offset)

            existing_sale = database.scalar(
                select(Order.id).where(
                    Order.type == "sale",
                    Order.product_id == product.id,
                    Order.warehouse_id == warehouse.id,
                    func.date(Order.created_at) == sale_day.isoformat(),
                )
            )

            if existing_sale is None:
                database.add(
                    Order(
                        type="sale",
                        product_id=product.id,
                        warehouse_id=warehouse.id,
                        quantity=quantity,
                        created_at=datetime.combine(sale_day, time(12, 0)),
                    )
                )
                added += 1

        database.commit()
        print(f"Added {added} days of sample sales history.")
finally:
    database.close()