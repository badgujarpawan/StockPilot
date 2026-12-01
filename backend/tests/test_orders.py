def create_product_warehouse_and_stock(client, quantity):
    product = client.post(
        "/products",
        json={
            "sku": "SKU-001",
            "name": "Notebook",
            "reorder_level": 2,
        },
    ).json()

    warehouse = client.post(
        "/warehouses",
        json={"name": "Main Warehouse", "location": "Central"},
    ).json()

    client.post(
        "/stock/receive",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": quantity,
        },
    )

    return product, warehouse


def test_sale_reduces_stock(client):
    product, warehouse = create_product_warehouse_and_stock(client, 5)

    response = client.post(
        "/orders/sales",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 2,
        },
    )

    assert response.status_code == 200
    assert client.get("/stock").json()[0]["quantity"] == 3


def test_sale_cannot_oversell(client):
    product, warehouse = create_product_warehouse_and_stock(client, 1)

    first_sale = client.post(
        "/orders/sales",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 1,
        },
    )
    second_sale = client.post(
        "/orders/sales",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 1,
        },
    )

    assert first_sale.status_code == 200
    assert second_sale.status_code == 409
    assert client.get("/stock").json()[0]["quantity"] == 0


def test_purchase_adds_stock(client):
    product, warehouse = create_product_warehouse_and_stock(client, 2)

    response = client.post(
        "/orders/purchases",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 5,
        },
    )

    assert response.status_code == 200
    assert client.get("/stock").json()[0]["quantity"] == 7


def test_removing_sale_restores_stock_and_removes_it_from_order_history(client):
    product, warehouse = create_product_warehouse_and_stock(client, 5)
    sale = client.post(
        "/orders/sales",
        json={
            "product_id": product["id"],
            "warehouse_id": warehouse["id"],
            "quantity": 2,
        },
    ).json()

    response = client.delete(f"/orders/{sale['order_id']}")

    assert response.status_code == 200
    assert client.get("/stock").json()[0]["quantity"] == 5
    assert all(order["id"] != sale["order_id"] for order in client.get("/orders").json())
    movements = client.get("/movements").json()
    assert movements[0]["quantity_change"] == 2
    assert movements[0]["reason"] == "sale cancelled"
