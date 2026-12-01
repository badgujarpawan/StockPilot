# StockPilot backend

## Run the API

```powershell
python -m uvicorn app.main:app --reload
```

## Database configuration

The backend uses the local `stockpilot.db` SQLite file when `DATABASE_URL` is not set. For a hosted PostgreSQL database, set `DATABASE_URL` in the hosting provider's private environment settings to the Supabase Session Pooler URI. Never commit the URI or database password to GitHub. PostgreSQL connections use SSL and the `psycopg` driver.

## Synthetic ML forecast demo

The forecast demo has a locally trained linear regression model. The deterministic generator creates 21,930 synthetic daily sales rows across two full years across 15 demo products and two demo warehouses. It trains on earlier dates, evaluates on the later 20%, and reports its holdout error. Generated rows are stored separately from the inventory database.

To regenerate the CSV and retrain the model from this folder:

```powershell
python -m app.services.ml_forecasting
```

The outputs are in `data/synthetic_sales.csv` and `data/synthetic_forecast_model.json`. The API and dashboard identify the training records as synthetic. Festival sales uplift is simulated for demonstration, not learned from real business sales.


To load a clearly labeled demo catalog and recent synthetic sales into the local database, run this once from `backend`:

```powershell
python seed_demo_catalog.py
```

This adds 15 `DEMO` products, two `DEMO` warehouses, 150 days of synthetic sale history for each product/warehouse pair, matching stock movements, and starting stock. It creates a database backup first. The script skips combinations already seeded, so rerunning it does not duplicate their demo history.


To tune the catalog examples so the dashboard includes rising, stable, and falling demand plus both sufficient-stock and reorder recommendations, run this from `backend`:

```powershell
python enhance_demo_showcase.py
```

This only adjusts clearly labeled `DEMO` history and stock. The script is repeatable. The Warehouses page has an expandable product list for each location; the Inventory page shows every product/warehouse balance in a table.
