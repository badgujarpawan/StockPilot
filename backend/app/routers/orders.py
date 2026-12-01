from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import Order, Product, Stock, StockMovement, Warehouse
from app.schemas import OrderCreate

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/sales")
def create_sale(data: OrderCreate, database: Session = Depends(get_database)):
    try:
        result = database.execute(
            update(Stock)
            .where(Stock.product_id == data.product_id, Stock.warehouse_id == data.warehouse_id, Stock.quantity >= data.quantity)
            .values(quantity=Stock.quantity - data.quantity)
        )
        if result.rowcount != 1:
            database.rollback()
            raise HTTPException(status_code=409, detail="Not enough stock for this sale")
        order = Order(type="sale", product_id=data.product_id, warehouse_id=data.warehouse_id, quantity=data.quantity)
        database.add(order)
        database.add(StockMovement(product_id=data.product_id, warehouse_id=data.warehouse_id, quantity_change=-data.quantity, reason="sale"))
        database.commit()
        database.refresh(order)
        return {"order_id": order.id, "message": "Sale recorded"}
    except HTTPException:
        raise
    except Exception as error:
        database.rollback()
        raise HTTPException(status_code=404, detail="Product or warehouse not found") from error


@router.post("/purchases")
def create_purchase(data: OrderCreate, database: Session = Depends(get_database)):
    try:
        statement = insert(Stock).values(product_id=data.product_id, warehouse_id=data.warehouse_id, quantity=data.quantity)
        statement = statement.on_conflict_do_update(index_elements=["product_id", "warehouse_id"], set_={"quantity": Stock.quantity + data.quantity})
        database.execute(statement)
        order = Order(type="purchase", product_id=data.product_id, warehouse_id=data.warehouse_id, quantity=data.quantity, supplier_id=data.supplier_id)
        database.add(order)
        database.add(StockMovement(product_id=data.product_id, warehouse_id=data.warehouse_id, quantity_change=data.quantity, reason="purchase"))
        database.commit()
        database.refresh(order)
        return {"order_id": order.id, "message": "Purchase recorded"}
    except Exception as error:
        database.rollback()
        raise HTTPException(status_code=404, detail="Product, warehouse, or supplier not found") from error


@router.get("")
def list_orders(database: Session = Depends(get_database)):
    rows = database.execute(select(Order, Product.sku).join(Product, Product.id == Order.product_id).order_by(Order.id.desc())).all()
    return [
        {"id": order.id, "type": order.type, "product_id": order.product_id, "warehouse_id": order.warehouse_id,
         "quantity": order.quantity, "supplier_id": order.supplier_id, "created_at": order.created_at,
         "is_demo": sku.startswith("DEMO-")}
        for order, sku in rows
    ]


@router.delete("/{order_id}")
def cancel_order(order_id: int, database: Session = Depends(get_database)):
    order = database.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found; it may already have been removed")
    try:
        if order.type == "sale":
            statement = insert(Stock).values(product_id=order.product_id, warehouse_id=order.warehouse_id, quantity=order.quantity)
            statement = statement.on_conflict_do_update(index_elements=["product_id", "warehouse_id"], set_={"quantity": Stock.quantity + order.quantity})
            database.execute(statement)
            reversal = order.quantity
            reason = "sale cancelled"
        else:
            result = database.execute(
                update(Stock)
                .where(Stock.product_id == order.product_id, Stock.warehouse_id == order.warehouse_id, Stock.quantity >= order.quantity)
                .values(quantity=Stock.quantity - order.quantity)
            )
            if result.rowcount != 1:
                database.rollback()
                raise HTTPException(status_code=409, detail="This purchase cannot be cancelled because those units have already left the warehouse")
            reversal = -order.quantity
            reason = "purchase cancelled"
        database.add(StockMovement(product_id=order.product_id, warehouse_id=order.warehouse_id, quantity_change=reversal, reason=reason))
        database.delete(order)
        database.commit()
        return {"message": "Order removed and stock updated"}
    except HTTPException:
        raise
    except Exception as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="Order could not be removed safely") from error
