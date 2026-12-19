from datetime import date, datetime, time, timedelta
from math import ceil

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_database
from app.models import Order, Product, SalesEvent, Stock, Warehouse
from app.services.forecasting import moving_average_forecast
from app.services.ml_forecasting import load_model, predict_daily

router = APIRouter(prefix="/forecast", tags=["Forecast"])


@router.get("/{product_id}")
def forecast_product(
    product_id: int,
    warehouse_id: int,
    days: int = Query(default=30, ge=1, le=90),
    database: Session = Depends(get_database),
):
    product = database.get(Product, product_id)
    warehouse = database.get(Warehouse, warehouse_id)

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    today = date.today()
    first_history_day = today - timedelta(days=149)
    history = {
        (first_history_day + timedelta(days=offset)).isoformat(): 0
        for offset in range(150)
    }
    history_start = datetime.combine(first_history_day, time.min)
    history_end = datetime.combine(today + timedelta(days=1), time.min)

    sales_rows = database.execute(
        select(
            func.date(Order.created_at).label("sale_day"),
            func.sum(Order.quantity).label("units_sold"),
        )
        .where(
            Order.type == "sale",
            Order.product_id == product_id,
            Order.warehouse_id == warehouse_id,
            Order.created_at >= history_start,
            Order.created_at < history_end,
        )
        .group_by(func.date(Order.created_at))
    ).all()

    for sale_day, units_sold in sales_rows:
        history[str(sale_day)] = int(units_sold)

    forecast_start = today + timedelta(days=1)
    forecast_end = today + timedelta(days=days)

    events = database.scalars(
        select(SalesEvent).where(
            SalesEvent.start_date <= forecast_end,
            SalesEvent.end_date >= forecast_start,
            or_(SalesEvent.product_id.is_(None), SalesEvent.product_id == product_id),
            or_(
                SalesEvent.warehouse_id.is_(None),
                SalesEvent.warehouse_id == warehouse_id,
            ),
        )
    ).all()

    forecast_dates = [
        (forecast_start + timedelta(days=offset)).isoformat()
        for offset in range(days)
    ]
    changes_by_day = {day: 0.0 for day in forecast_dates}
    events_by_day = {day: [] for day in forecast_dates}

    for event in events:
        event_start = max(event.start_date, forecast_start)
        event_end = min(event.end_date, forecast_end)
        current_day = event_start

        while current_day <= event_end:
            day_key = current_day.isoformat()
            changes_by_day[day_key] += event.sales_change_pct
            events_by_day[day_key].append(event.name)
            current_day += timedelta(days=1)

    adjustments = [
        max(-100, min(500, changes_by_day[day]))
        for day in forecast_dates
    ]

    history_values = list(history.values())
    observed_sales_days = sum(1 for value in history_values if value > 0)

    # Keep the established moving average as a fallback and confidence estimate.
    baseline = moving_average_forecast(
        history_values,
        days_to_forecast=days,
        event_adjustments_pct=adjustments,
        observed_sales_days=observed_sales_days,
    )
    trained_model = load_model()
    if trained_model is not None:
        recent_values = history_values[-7:]
        predictions = []
        for offset, day_text in enumerate(forecast_dates):
            recent_average = sum(recent_values[-7:]) / max(1, len(recent_values[-7:]))
            value = predict_daily(
                trained_model,
                date.fromisoformat(day_text),
                recent_average,
                adjustments[offset],
            )
            predictions.append(value)
            recent_values.append(value)
        prediction = {
            **baseline,
            "average_daily_sales": round(sum(predictions) / len(predictions), 2),
            "daily_forecast": predictions,
            "model_name": trained_model["model_name"],
            "training_data_type": trained_model["training_data_type"],
            "training_rows": trained_model["training_rows"],
            "dataset_rows": trained_model["total_rows"],
            "holdout_mae": trained_model["holdout_mae"],
            "baseline_mae": trained_model["baseline_mae"],
        }
    else:
        prediction = {
            **baseline,
            "model_name": "Moving-average fallback (ML model not trained)",
            "training_data_type": "none",
            "training_rows": 0,
            "dataset_rows": 0,
            "holdout_mae": None,
            "baseline_mae": None,
        }

    stock_record = database.get(Stock, (product_id, warehouse_id))
    stock_on_hand = stock_record.quantity if stock_record is not None else 0
    forecast_demand = sum(prediction["daily_forecast"])
    target_stock = ceil(forecast_demand + product.reorder_level)
    recommended_order_quantity = max(0, target_stock - stock_on_hand)

    return {
        "product_id": product.id,
        "product_name": product.name,
        "warehouse_id": warehouse.id,
        "warehouse_name": warehouse.name,
        "forecast_days": days,
        "history_window_days": 150,
        "historical_daily_sales": history,
        "forecast_dates": forecast_dates,
        "events_by_day": events_by_day,
        "stock_on_hand": stock_on_hand,
        "reorder_level": product.reorder_level,
        "forecast_horizon_demand": round(forecast_demand, 2),
        "target_stock": target_stock,
        "recommended_order_quantity": recommended_order_quantity,
        "stock_status": "sufficient" if recommended_order_quantity == 0 else "reorder",
        **prediction,
    }

