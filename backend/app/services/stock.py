from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models import Stock


def change_stock_balance(
    database: Session,
    *,
    product_id: int,
    warehouse_id: int,
    quantity_change: int,
) -> None:
    """Atomically create or adjust one product/warehouse stock balance."""
    dialect = database.get_bind().dialect.name
    insert_statement = postgres_insert if dialect == "postgresql" else sqlite_insert
    statement = insert_statement(Stock).values(
        product_id=product_id,
        warehouse_id=warehouse_id,
        quantity=quantity_change,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[Stock.product_id, Stock.warehouse_id],
        set_={"quantity": Stock.quantity + quantity_change},
    )
    database.execute(statement)
