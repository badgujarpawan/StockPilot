from datetime import date

from app.services.ml_forecasting import load_model, predict_daily


def test_trained_model_has_at_least_ten_thousand_demo_rows():
    model = load_model()
    assert model is not None
    assert model["training_data_type"] == "synthetic_demo"
    assert model["total_rows"] >= 10000
    assert model["holdout_rows"] > 0
    assert model["holdout_mae"] >= 0


def test_model_includes_simulated_event_uplift():
    model = load_model()
    assert model is not None
    ordinary = predict_daily(model, date(2026, 11, 23), 10, 0)
    event = predict_daily(model, date(2026, 11, 23), 10, 100)
    assert event > ordinary
