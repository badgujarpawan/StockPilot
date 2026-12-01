def create_product_and_warehouses(client, reorder_level=3):
    product = client.post(
        "/products",
        json={
            "sku": "SKU-001",
            "name": "Notebook",
            "reorder_level": reorder_level,
        },
    ).json()

    warehouse_a = client.post(
        "/warehouses",
        json={"name": "Warehouse A", "location": "North"},
    ).json()

    warehouse_b = client.post(
        "/warehouses",
        json={"name": "Warehouse B", "location": "South"},
    ).json()

    return product, warehouse_a, warehouse_b


def test_receive_stock_and_list_inventory(client):
    product, warehouse_a, _ = create_product_and_warehouses(client)

    response = client.post(
        "/stock/receive",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse_a["id"],
            "quantity": 10,
        },
    )

    assert response.status_code == 200
    inventory = client.get("/stock").json()
    assert inventory[0]["quantity"] == 10


def test_transfer_moves_stock_between_warehouses(client):
    product, warehouse_a, warehouse_b = create_product_and_warehouses(client)

    client.post(
        "/stock/receive",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse_a["id"],
            "quantity": 10,
        },
    )

    response = client.post(
        "/stock/transfers",
        json={
            "product_id": product["id"],
            "from_warehouse_id": warehouse_a["id"],
            "to_warehouse_id": warehouse_b["id"],
            "quantity": 4,
        },
    )

    assert response.status_code == 200

    quantities = {
        row["warehouse_id"]: row["quantity"]
        for row in client.get("/stock").json()
    }
    assert quantities[warehouse_a["id"]] == 6
    assert quantities[warehouse_b["id"]] == 4


def test_low_stock_alert_and_movement_history(client):
    product, warehouse_a, warehouse_b = create_product_and_warehouses(client, reorder_level=5)

    client.post(
        "/stock/receive",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse_a["id"],
            "quantity": 3,
        },
    )

    alerts = client.get("/alerts/low-stock").json()
    movements = client.get("/movements").json()

    assert len(alerts) == 2
    alert_quantities = {row["warehouse_id"]: row["quantity"] for row in alerts}
    assert alert_quantities[warehouse_a["id"]] == 3
    assert alert_quantities[warehouse_b["id"]] == 0
    assert movements[0]["quantity_change"] == 3

def test_movement_analytics_totals_stock_in_and_out(client):
    product, warehouse_a, warehouse_b = create_product_and_warehouses(client)

    client.post(
        "/stock/receive",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse_a["id"],
            "quantity": 10,
        },
    )

    client.post(
        "/orders/sales",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse_a["id"],
            "quantity": 3,
        },
    )

    client.post(
        "/stock/transfers",
        json={
            "product_id": product["id"],
            "from_warehouse_id": warehouse_a["id"],
            "to_warehouse_id": warehouse_b["id"],
            "quantity": 2,
        },
    )

    response = client.get("/analytics/movements")

    assert response.status_code == 200
    results = {row["warehouse_id"]: row for row in response.json()}

    assert results[warehouse_a["id"]]["units_in"] == 10
    assert results[warehouse_a["id"]]["units_out"] == 5
    assert results[warehouse_a["id"]]["movement_count"] == 3
    assert results[warehouse_b["id"]]["units_in"] == 2
    assert results[warehouse_b["id"]]["units_out"] == 0
