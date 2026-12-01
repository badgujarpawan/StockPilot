from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import Order, SalesEvent, Stock, StockMovement, Warehouse
from app.schemas import WarehouseCreate, WarehouseResponse

router = APIRouter(prefix="/warehouses", tags=["Warehouses"])


@router.post("", response_model=WarehouseResponse, status_code=status.HTTP_201_CREATED)
def create_warehouse(warehouse_data: WarehouseCreate, database: Session = Depends(get_database)):
    warehouse = Warehouse(**warehouse_data.model_dump())
    database.add(warehouse)
    try:
        database.commit()
        database.refresh(warehouse)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="Warehouse name already exists") from error
    return warehouse


@router.get("", response_model=list[WarehouseResponse])
def list_warehouses(database: Session = Depends(get_database)):
    return database.scalars(select(Warehouse).order_by(Warehouse.id)).all()


@router.put("/{warehouse_id}", response_model=WarehouseResponse)
def update_warehouse(warehouse_id: int, warehouse_data: WarehouseCreate, database: Session = Depends(get_database)):
    warehouse = database.get(Warehouse, warehouse_id)
    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    warehouse.name = warehouse_data.name
    warehouse.location = warehouse_data.location
    try:
        database.commit()
        database.refresh(warehouse)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="Warehouse name already exists") from error
    return warehouse


@router.delete("/{warehouse_id}")
def delete_warehouse(warehouse_id: int, database: Session = Depends(get_database)):
    warehouse = database.get(Warehouse, warehouse_id)
    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    references = sum(database.scalar(select(func.count()).select_from(model).where(model.warehouse_id == warehouse_id)) or 0 for model in (Order, Stock, StockMovement, SalesEvent))
    if references:
        raise HTTPException(status_code=409, detail="This warehouse has stock or history. Transfer or sell its stock before deleting it.")
    database.delete(warehouse)
    database.commit()
    return {"message": "Warehouse deleted"}
