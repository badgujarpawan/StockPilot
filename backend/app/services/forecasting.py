def moving_average_forecast(
    daily_sales: list[int],
    days_to_forecast: int = 7,
    event_adjustments_pct: list[float] | None = None,
    observed_sales_days: int | None = None,
) -> dict:
    if days_to_forecast < 1:
        raise ValueError("days_to_forecast must be at least 1")

    history = [max(0, int(value)) for value in daily_sales[-150:]]

    if history:
        long_average = sum(history) / len(history)
        recent_history = history[-30:]
        recent_average = sum(recent_history) / len(recent_history)
        baseline = (recent_average * 0.7) + (long_average * 0.3)
    else:
        baseline = 0.0

    if observed_sales_days is None:
        observed_sales_days = sum(1 for value in history if value > 0)

    if observed_sales_days >= 90:
        confidence = "high"
    elif observed_sales_days >= 30:
        confidence = "medium"
    else:
        confidence = "low"

    adjustments = event_adjustments_pct or []
    daily_forecast = []

    for day_index in range(days_to_forecast):
        adjustment = adjustments[day_index] if day_index < len(adjustments) else 0
        multiplier = max(0, 1 + adjustment / 100)
        daily_forecast.append(round(baseline * multiplier, 2))

    return {
        "average_daily_sales": round(baseline, 2),
        "daily_forecast": daily_forecast,
        "confidence": confidence,
        "history_days_used": len(history),
    }