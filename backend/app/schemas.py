from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)
    reorder_level: int = Field(default=0, ge=0)


class ProductResponse(ProductCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    location: str = Field(default="", max_length=200)


class WarehouseResponse(WarehouseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    email: str = ""
    lead_days: int = Field(default=7, ge=0)


class SupplierResponse(SupplierCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class StockReceive(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int = Field(gt=0)
    supplier_id: int | None = None

class RegisterRequest(BaseModel):
    email: str = Field(
        min_length=5,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=20)


class SalesEventCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    start_date: date
    end_date: date
    sales_change_pct: float = Field(ge=-100, le=500)
    product_id: int | None = None
    warehouse_id: int | None = None
    notes: str = Field(default="", max_length=500)


class SalesEventResponse(SalesEventCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int