"""Tests for product and category CRUD."""


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_get_product(client):
    resp = client.post(
        "/api/products",
        json={"sku": "SKU-1", "name": "Widget", "sale_price": "9.99"},
    )
    assert resp.status_code == 201
    product = resp.json()
    assert product["sku"] == "SKU-1"
    assert product["is_active"] is True

    got = client.get(f"/api/products/{product['id']}")
    assert got.status_code == 200
    assert got.json()["name"] == "Widget"


def test_duplicate_sku_rejected(client):
    payload = {"sku": "DUP", "name": "A"}
    assert client.post("/api/products", json=payload).status_code == 201
    assert client.post("/api/products", json=payload).status_code == 409


def test_product_with_invalid_category_rejected(client):
    resp = client.post(
        "/api/products",
        json={"sku": "X", "name": "X", "category_id": 999},
    )
    assert resp.status_code == 400


def test_product_search_and_filter(client):
    client.post("/api/products", json={"sku": "AAA", "name": "Alpha"})
    client.post("/api/products", json={"sku": "BBB", "name": "Beta"})

    results = client.get("/api/products", params={"search": "alph"}).json()
    assert len(results) == 1
    assert results[0]["sku"] == "AAA"


def test_update_and_delete_product(client):
    pid = client.post("/api/products", json={"sku": "S", "name": "N"}).json()["id"]

    upd = client.patch(f"/api/products/{pid}", json={"name": "New Name"})
    assert upd.status_code == 200
    assert upd.json()["name"] == "New Name"

    assert client.delete(f"/api/products/{pid}").status_code == 204
    assert client.get(f"/api/products/{pid}").status_code == 404


def test_category_crud(client):
    cat = client.post("/api/categories", json={"name": "Tools"}).json()
    assert cat["name"] == "Tools"
    assert client.get(f"/api/categories/{cat['id']}").status_code == 200
