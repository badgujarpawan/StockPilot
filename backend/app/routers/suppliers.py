from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import Order, Supplier
from app.schemas import SupplierCreate, SupplierResponse

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.post("", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
def create_supplier(supplier_data: SupplierCreate, database: Session = Depends(get_database)):
    supplier = Supplier(**supplier_data.model_dump())
    database.add(supplier)
    database.commit()
    database.refresh(supplier)
    return supplier


@router.get("", response_model=list[SupplierResponse])
def list_suppliers(database: Session = Depends(get_database)):
    return database.scalars(select(Supplier).order_by(Supplier.id)).all()


@router.put("/{supplier_id}", response_model=SupplierResponse)
def update_supplier(supplier_id: int, supplier_data: SupplierCreate, database: Session = Depends(get_database)):
    supplier = database.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    for key, value in supplier_data.model_dump().items():
        setattr(supplier, key, value)
    try:
        database.commit()
        database.refresh(supplier)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="Supplier could not be updated") from error
    return supplier


@router.delete("/{supplier_id}")
def delete_supplier(supplier_id: int, database: Session = Depends(get_database)):
    supplier = database.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    if database.scalar(select(func.count()).select_from(Order).where(Order.supplier_id == supplier_id)):
        raise HTTPException(status_code=409, detail="This supplier is used by purchase history and cannot be deleted")
    database.delete(supplier)
    database.commit()
    return {"message": "Supplier deleted"}
