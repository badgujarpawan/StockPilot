from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.routers.auth import require_manager

from app import models
from app.database import Base, engine
from app.routers import auth, events, forecast, inventory, orders, products, suppliers, warehouses


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="StockPilot API",
    description="Inventory management for products and multiple warehouses",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(
    products.router,
    dependencies=[Depends(require_manager)],
)
app.include_router(
    warehouses.router,
    dependencies=[Depends(require_manager)],
)
app.include_router(
    suppliers.router,
    dependencies=[Depends(require_manager)],
)
app.include_router(
    inventory.router,
    dependencies=[Depends(require_manager)],
)
app.include_router(
    orders.router,
    dependencies=[Depends(require_manager)],
)
app.include_router(
    forecast.router,
    dependencies=[Depends(require_manager)],
)
app.include_router(auth.router)
app.include_router(events.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}


STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")
