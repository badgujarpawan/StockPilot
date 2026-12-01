from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select, true, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import Product, Stock, StockMovement, Warehouse
from app.schemas import StockReceive

router = APIRouter(tags=["Inventory"])


class TransferCreate(BaseModel):
    product_id: int
    from_warehouse_id: int
    to_warehouse_id: int
    quantity: int = Field(gt=0)


@router.post("/stock/receive")
def receive_stock(
    data: StockReceive,
    database: Session = Depends(get_database),
):
    statement = insert(Stock).values(
        product_id=data.product_id,
        warehouse_id=data.warehouse_id,
        quantity=data.quantity,
    )
    statement = statement.on_conflict_do_update(
        index_elements=["product_id", "warehouse_id"],
        set_={"quantity": Stock.quantity + data.quantity},
    )

    try:
        database.execute(statement)
        database.add(StockMovement(
            product_id=data.product_id,
            warehouse_id=data.warehouse_id,
            quantity_change=data.quantity,
            reason="stock received",
        ))
        database.commit()
    except Exception:
        database.rollback()
        raise HTTPException(status_code=404, detail="Product or warehouse not found")

    return {"message": "Stock received", "quantity_added": data.quantity}


@router.get("/stock")
def list_stock(database: Session = Depends(get_database)):
    records = database.execute(
        select(
            Stock.product_id,
            Product.name.label("product"),
            Stock.warehouse_id,
            Warehouse.name.label("warehouse"),
            Stock.quantity,
        )
        .join(Product, Product.id == Stock.product_id)
        .join(Warehouse, Warehouse.id == Stock.warehouse_id)
        .order_by(Product.name, Warehouse.name)
    ).mappings().all()

    return [dict(record) for record in records]


@router.post("/stock/transfers")
def transfer_stock(
    data: TransferCreate,
    database: Session = Depends(get_database),
):
    if data.from_warehouse_id == data.to_warehouse_id:
        raise HTTPException(status_code=400, detail="Choose two different warehouses")

    try:
        result = database.execute(
            update(Stock)
            .where(
                Stock.product_id == data.product_id,
                Stock.warehouse_id == data.from_warehouse_id,
                Stock.quantity >= data.quantity,
            )
            .values(quantity=Stock.quantity - data.quantity)
        )

        if result.rowcount != 1:
            database.rollback()
            raise HTTPException(
                status_code=409,
                detail="Not enough stock at the source warehouse",
            )

        statement = insert(Stock).values(
            product_id=data.product_id,
            warehouse_id=data.to_warehouse_id,
            quantity=data.quantity,
        )
        statement = statement.on_conflict_do_update(
            index_elements=["product_id", "warehouse_id"],
            set_={"quantity": Stock.quantity + data.quantity},
        )
        database.execute(statement)

        database.add_all([
            StockMovement(
                product_id=data.product_id,
                warehouse_id=data.from_warehouse_id,
                quantity_change=-data.quantity,
                reason="transfer out",
            ),
            StockMovement(
                product_id=data.product_id,
                warehouse_id=data.to_warehouse_id,
                quantity_change=data.quantity,
                reason="transfer in",
            ),
        ])
        database.commit()
    except HTTPException:
        raise
    except Exception:
        database.rollback()
        raise HTTPException(status_code=404, detail="Product or warehouse not found")

    return {"message": "Stock transferred", "quantity": data.quantity}


@router.get("/alerts/low-stock")
def low_stock_alerts(database: Session = Depends(get_database)):
    records = database.execute(
        select(
            Product.id.label("product_id"),
            Product.name.label("product"),
            Warehouse.id.label("warehouse_id"),
            Warehouse.name.label("warehouse"),
            func.coalesce(Stock.quantity, 0).label("quantity"),
            Product.reorder_level,
        )
        .select_from(Product)
        .join(Warehouse, true())
        .outerjoin(
            Stock,
            (Stock.product_id == Product.id)
            & (Stock.warehouse_id == Warehouse.id),
        )
        .where(func.coalesce(Stock.quantity, 0) <= Product.reorder_level)
        .order_by(Product.name, Warehouse.name)
    ).mappings().all()

    return [dict(record) for record in records]


@router.get("/movements")
def list_movements(database: Session = Depends(get_database)):
    records = database.execute(
        select(StockMovement, Product.name, Warehouse.name)
        .join(Product, Product.id == StockMovement.product_id)
        .join(Warehouse, Warehouse.id == StockMovement.warehouse_id)
        .order_by(StockMovement.id.desc())
    ).all()

    return [
        {
            "id": movement.id,
            "product": product_name,
            "warehouse": warehouse_name,
            "quantity_change": movement.quantity_change,
            "reason": movement.reason,
            "created_at": movement.created_at,
        }
        for movement, product_name, warehouse_name in records
    ]

@router.get("/analytics/movements")
def movement_analytics(database: Session = Depends(get_database)):
    records = database.execute(
        select(
            Product.id.label("product_id"),
            Product.name.label("product"),
            Warehouse.id.label("warehouse_id"),
            Warehouse.name.label("warehouse"),
            func.sum(
                case(
                    (StockMovement.quantity_change > 0,
                     StockMovement.quantity_change),
                    else_=0,
                )
            ).label("units_in"),
            func.sum(
                case(
                    (StockMovement.quantity_change < 0,
                     -StockMovement.quantity_change),
                    else_=0,
                )
            ).label("units_out"),
            func.count(StockMovement.id).label("movement_count"),
        )
        .join(StockMovement, StockMovement.product_id == Product.id)
        .join(Warehouse, Warehouse.id == StockMovement.warehouse_id)
        .group_by(Product.id, Warehouse.id)
        .order_by(Product.name, Warehouse.name)
    ).mappings().all()

    return [dict(record) for record in records]
