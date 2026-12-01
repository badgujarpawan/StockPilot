import pytest

from app.services.forecasting import moving_average_forecast


def test_forecast_uses_recent_sales():
    result = moving_average_forecast([4, 4, 4, 4, 4, 4, 4])

    assert result["average_daily_sales"] == 4
    assert result["daily_forecast"] == [4, 4, 4, 4, 4, 4, 4]


def test_recent_sales_have_more_weight():
    history = [10] * 120 + [20] * 30
    result = moving_average_forecast(history, days_to_forecast=1)

    assert result["history_days_used"] == 150
    assert result["average_daily_sales"] == 17.6


def test_event_adjustments_change_forecast():
    result = moving_average_forecast(
        [10] * 30,
        days_to_forecast=3,
        event_adjustments_pct=[50, -50, 0],
    )

    assert result["daily_forecast"] == [15, 5, 10]


def test_forecast_returns_zero_when_there_are_no_sales():
    result = moving_average_forecast([])

    assert result["average_daily_sales"] == 0
    assert result["daily_forecast"] == [0, 0, 0, 0, 0, 0, 0]
    assert result["confidence"] == "low"


def test_forecast_rejects_invalid_number_of_days():
    with pytest.raises(ValueError):
        moving_average_forecast([1, 2, 3], 0)


def test_forecast_endpoint_uses_saved_sales(client):
    product = client.post(
        "/products",
        json={
            "sku": "FORECAST-001",
            "name": "Test Notebook",
            "reorder_level": 2,
        },
    ).json()

    warehouse = client.post(
        "/warehouses",
        json={"name": "Forecast Warehouse", "location": "Test"},
    ).json()

    client.post(
        "/stock/receive",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 5,
        },
    )

    client.post(
        "/orders/sales",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 2,
        },
    )

    response = client.get(
        f"/forecast/{product['id']}?warehouse_id={warehouse['id']}&days=3"
    )

    assert response.status_code == 200
    result = response.json()
    assert sum(result["historical_daily_sales"].values()) == 2
    assert result["history_window_days"] == 150
    assert result["training_data_type"] == "synthetic_demo"
    assert result["training_rows"] == 17520
    assert result["dataset_rows"] == 21930
    assert result["model_name"].startswith("Linear regression")
    assert len(result["daily_forecast"]) == 3
    assert all(value >= 0 for value in result["daily_forecast"])