from __future__ import annotations

import csv
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
CSV_PATH = DATA_DIR / "synthetic_sales.csv"
MODEL_PATH = DATA_DIR / "synthetic_forecast_model.json"
MODEL_LABEL = "Linear regression trained on synthetic demonstration data"
FEATURE_NAMES = ["intercept", "recent_7_day_average", "weekday_sin", "weekday_cos", "year_sin", "year_cos", "event_pct", "promotion"]

# Event dates are real Indian festival/calendar dates for the demo years;
# their sales uplift is simulated, not learned from real retail transactions.
EVENTS = {
    date(2024, 1, 1): ("New Year", 25.0),
    date(2024, 1, 26): ("Republic Day", 10.0),
    date(2024, 3, 25): ("Holi", 45.0),
    date(2024, 8, 15): ("Independence Day", 12.0),
    date(2024, 10, 31): ("Diwali", 100.0),
    date(2024, 12, 25): ("Christmas", 55.0),
    date(2025, 1, 1): ("New Year", 25.0),
    date(2025, 1, 26): ("Republic Day", 10.0),
    date(2025, 3, 14): ("Holi", 45.0),
    date(2025, 8, 15): ("Independence Day", 12.0),
    date(2025, 10, 20): ("Diwali", 100.0),
    date(2025, 12, 25): ("Christmas", 55.0),
}


def _features(day: date, recent_average: float, event_pct: float = 0.0, promotion: float = 0.0) -> list[float]:
    weekday_angle = 2 * math.pi * day.weekday() / 7
    year_length = 366 if (date(day.year, 12, 31) - date(day.year, 1, 1)).days == 365 else 365
    year_angle = 2 * math.pi * (day.timetuple().tm_yday - 1) / year_length
    return [1.0, max(0.0, recent_average), math.sin(weekday_angle), math.cos(weekday_angle), math.sin(year_angle), math.cos(year_angle), event_pct / 100.0, promotion]


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    """Solve a small regularized normal-equation system using Gaussian elimination."""
    size = len(vector)
    augmented = [matrix[row][:] + [vector[row]] for row in range(size)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise ValueError("Training data does not contain enough feature variation")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(size):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [a - factor * b for a, b in zip(augmented[row], augmented[column])]
    return [augmented[row][-1] for row in range(size)]


def generate_synthetic_sales(path: Path = CSV_PATH, seed: int = 42) -> int:
    """Write two full years of deterministic, explicitly synthetic daily sales examples."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    start = date(2024, 1, 1)
    day_count = 731
    products = 15
    warehouses = 2
    count = 0
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["date", "product_code", "warehouse_code", "units_sold", "event_name", "event_uplift_pct", "promotion", "source"])
        writer.writeheader()
        for product in range(1, products + 1):
            product_baseline = rng.uniform(5.0, 35.0)
            for warehouse in range(1, warehouses + 1):
                warehouse_factor = rng.uniform(0.7, 1.35)
                previous: list[int] = []
                for offset in range(day_count):
                    day = start + timedelta(days=offset)
                    event_name, event_pct = EVENTS.get(day, ("", 0.0))
                    weekday_factor = 1.18 if day.weekday() in (4, 5) else (0.82 if day.weekday() == 6 else 1.0)
                    annual_angle = 2 * math.pi * (day.timetuple().tm_yday - 1) / 365.25
                    annual_factor = 1.0 + 0.16 * math.sin(annual_angle - 0.8)
                    promotion = 1 if rng.random() < 0.035 else 0
                    disruption = 0.48 if rng.random() < 0.012 else 1.0
                    recent_average = sum(previous[-7:]) / min(len(previous), 7) if previous else product_baseline * warehouse_factor
                    event_factor = 1.0 + event_pct / 100.0
                    expected = product_baseline * warehouse_factor * weekday_factor * annual_factor * event_factor * (1.35 if promotion else 1.0) * disruption
                    units = max(0, round(expected + rng.gauss(0, max(1.0, expected * 0.14))))
                    writer.writerow({"date": day.isoformat(), "product_code": f"DEMO-P{product:02d}", "warehouse_code": f"DEMO-W{warehouse:02d}", "units_sold": units, "event_name": event_name, "event_uplift_pct": event_pct, "promotion": promotion, "source": "synthetic_demo"})
                    previous.append(units)
                    count += 1
    return count


def _read_training_rows(path: Path) -> list[tuple[date, list[float], float]]:
    examples = []
    series: dict[tuple[str, str], list[int]] = {}
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            day = date.fromisoformat(row["date"])
            key = (row["product_code"], row["warehouse_code"])
            previous = series.setdefault(key, [])
            recent = sum(previous[-7:]) / min(len(previous), 7) if previous else float(row["units_sold"])
            features = _features(day, recent, float(row["event_uplift_pct"]), float(row["promotion"]))
            examples.append((day, features, float(row["units_sold"])))
            previous.append(int(row["units_sold"]))
    return examples


def train_synthetic_model(csv_path: Path = CSV_PATH, model_path: Path = MODEL_PATH) -> dict:
    """Train ridge linear regression and evaluate on the latest 20% of dates."""
    if not csv_path.exists():
        generate_synthetic_sales(csv_path)
    examples = _read_training_rows(csv_path)
    unique_days = sorted({example[0] for example in examples})
    cutoff = unique_days[max(1, int(len(unique_days) * 0.8))]
    train = [row for row in examples if row[0] < cutoff]
    test = [row for row in examples if row[0] >= cutoff]
    width = len(FEATURE_NAMES)
    xtx = [[0.0] * width for _ in range(width)]
    xty = [0.0] * width
    for _, features, target in train:
        for i in range(width):
            xty[i] += features[i] * target
            for j in range(width):
                xtx[i][j] += features[i] * features[j]
    for i in range(1, width):
        xtx[i][i] += 0.1
    weights = _solve(xtx, xty)
    predictions = [max(0.0, sum(a * b for a, b in zip(features, weights))) for _, features, _ in test]
    baseline_predictions = [max(0.0, features[1]) for _, features, _ in test]
    targets = [target for _, _, target in test]
    mae = sum(abs(actual - predicted) for actual, predicted in zip(targets, predictions)) / max(1, len(targets))
    baseline_mae = sum(abs(actual - predicted) for actual, predicted in zip(targets, baseline_predictions)) / max(1, len(targets))
    artifact = {"model_name": MODEL_LABEL, "training_data_type": "synthetic_demo", "training_rows": len(train), "total_rows": len(examples), "holdout_rows": len(test), "holdout_mae": round(mae, 3), "baseline_mae": round(baseline_mae, 3), "holdout_start": cutoff.isoformat(), "feature_names": FEATURE_NAMES, "weights": weights}
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    return artifact


def load_model(path: Path = MODEL_PATH) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def predict_daily(model: dict, day: date, recent_average: float, event_pct: float = 0.0) -> float:
    values = _features(day, recent_average, event_pct)
    return round(max(0.0, sum(a * b for a, b in zip(values, model["weights"]))), 2)


def main() -> None:
    generated = generate_synthetic_sales()
    model = train_synthetic_model()
    print(f"Generated {generated:,} synthetic daily sales rows: {CSV_PATH}")
    print(f"Trained {model['model_name']}")
    print(f"Training rows: {model['training_rows']:,}; holdout rows: {model['holdout_rows']:,}")
    print(f"Holdout MAE: {model['holdout_mae']} units; recent-average baseline MAE: {model['baseline_mae']} units")
    print(f"Saved model: {MODEL_PATH}")


if __name__ == "__main__":
    main()
