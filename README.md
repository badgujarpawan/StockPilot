# StockPilot

StockPilot is an inventory management project for tracking products across warehouses, recording stock changes and sales, and exploring demand forecasts.

## Deployed Link

https://stock-pilot-bay.vercel.app/

## Features

- Product, warehouse, and supplier management
- Stock receiving, sales, and transfers between warehouses
- Low-stock alerts and stock movement history
- Sales history and demand forecasts
- Manager registration, sign-in, and email verification
- Demo catalog and generated sales data for showcasing the project

## Technology

- Python and FastAPI
- SQLAlchemy
- SQLite for local development; PostgreSQL through Supabase for deployment
- HTML, CSS, and JavaScript frontend
- A linear regression forecasting model trained on generated demonstration data

> Forecasting note: The included sales history and model-training data are synthetic demo data, not real business sales. Forecasts are for demonstrating the project and should not be treated as verified business predictions.

## Run locally

Open PowerShell in the project folder, then run:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload 
