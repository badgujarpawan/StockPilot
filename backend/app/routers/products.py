from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import Order, Product, SalesEvent, Stock, StockMovement
from app.schemas import ProductCreate, ProductResponse

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(product_data: ProductCreate, database: Session = Depends(get_database)):
    product = Product(**product_data.model_dump())
    database.add(product)
    try:
        database.commit()
        database.refresh(product)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="A product with that SKU already exists") from error
    return product


@router.get("", response_model=list[ProductResponse])
def list_products(database: Session = Depends(get_database)):
    return database.scalars(select(Product).order_by(Product.id)).all()


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, product_data: ProductCreate, database: Session = Depends(get_database)):
    product = database.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    for key, value in product_data.model_dump().items():
        setattr(product, key, value)
    try:
        database.commit()
        database.refresh(product)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="A product with that SKU already exists") from error
    return product


@router.delete("/{product_id}")
def delete_product(product_id: int, database: Session = Depends(get_database)):
    product = database.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    references = sum(database.scalar(select(func.count()).select_from(model).where(model.product_id == product_id)) or 0 for model in (Order, Stock, StockMovement, SalesEvent))
    if references:
        raise HTTPException(status_code=409, detail="This product has stock or history. Record a sale or transfer its stock instead of deleting it.")
    database.delete(product)
    database.commit()
    return {"message": "Product deleted"}
