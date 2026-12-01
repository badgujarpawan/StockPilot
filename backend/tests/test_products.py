def test_create_product(client):
    response = client.post(
        "/products",
        json={
            "sku": "SKU-001",
            "name": "Notebook",
            "reorder_level": 5,
        },
    )

    assert response.status_code == 201
    assert response.json()["sku"] == "SKU-001"
    assert response.json()["name"] == "Notebook"


def test_list_products(client):
    client.post(
        "/products",
        json={
            "sku": "SKU-001",
            "name": "Notebook",
            "reorder_level": 5,
        },
    )

    response = client.get("/products")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Notebook"


def test_duplicate_sku_is_rejected(client):
    product = {
        "sku": "SKU-001",
        "name": "Notebook",
        "reorder_level": 5,
    }
    client.post("/products", json=product)

    response = client.post("/products", json=product)

    assert response.status_code == 409