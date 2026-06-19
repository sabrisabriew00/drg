"""Tests for stock movements and the derived stock levels."""

import pytest


@pytest.fixture()
def setup(client):
    """Create a product and two warehouses; return their ids."""
    product_id = client.post(
        "/api/products", json={"sku": "P1", "name": "Part"}
    ).json()["id"]
    wh_a = client.post(
        "/api/warehouses", json={"code": "A", "name": "Main"}
    ).json()["id"]
    wh_b = client.post(
        "/api/warehouses", json={"code": "B", "name": "Backup"}
    ).json()["id"]
    return product_id, wh_a, wh_b


def _level(client, product_id, warehouse_id):
    levels = client.get(
        "/api/stock/levels",
        params={"product_id": product_id, "warehouse_id": warehouse_id},
    ).json()
    return float(levels[0]["quantity"]) if levels else 0.0


def test_in_then_out(client, setup):
    pid, wh_a, _ = setup

    resp = client.post(
        "/api/stock/movements",
        json={"product_id": pid, "warehouse_id": wh_a, "type": "IN", "quantity": 10},
    )
    assert resp.status_code == 201
    assert _level(client, pid, wh_a) == 10.0

    client.post(
        "/api/stock/movements",
        json={"product_id": pid, "warehouse_id": wh_a, "type": "OUT", "quantity": 4},
    )
    assert _level(client, pid, wh_a) == 6.0


def test_out_more_than_available_rejected(client, setup):
    pid, wh_a, _ = setup
    resp = client.post(
        "/api/stock/movements",
        json={"product_id": pid, "warehouse_id": wh_a, "type": "OUT", "quantity": 1},
    )
    assert resp.status_code == 400
    assert "Insufficient" in resp.json()["detail"]


def test_adjustment_can_be_negative(client, setup):
    pid, wh_a, _ = setup
    client.post(
        "/api/stock/movements",
        json={"product_id": pid, "warehouse_id": wh_a, "type": "IN", "quantity": 5},
    )
    client.post(
        "/api/stock/movements",
        json={
            "product_id": pid,
            "warehouse_id": wh_a,
            "type": "ADJUSTMENT",
            "quantity": -2,
        },
    )
    assert _level(client, pid, wh_a) == 3.0


def test_transfer_moves_between_warehouses(client, setup):
    pid, wh_a, wh_b = setup
    client.post(
        "/api/stock/movements",
        json={"product_id": pid, "warehouse_id": wh_a, "type": "IN", "quantity": 8},
    )
    resp = client.post(
        "/api/stock/movements",
        json={
            "product_id": pid,
            "warehouse_id": wh_a,
            "dest_warehouse_id": wh_b,
            "type": "TRANSFER",
            "quantity": 3,
        },
    )
    assert resp.status_code == 201
    assert _level(client, pid, wh_a) == 5.0
    assert _level(client, pid, wh_b) == 3.0


def test_transfer_requires_destination(client, setup):
    pid, wh_a, _ = setup
    resp = client.post(
        "/api/stock/movements",
        json={
            "product_id": pid,
            "warehouse_id": wh_a,
            "type": "TRANSFER",
            "quantity": 1,
        },
    )
    assert resp.status_code == 422  # schema validation


def test_failed_transfer_does_not_change_levels(client, setup):
    pid, wh_a, wh_b = setup
    client.post(
        "/api/stock/movements",
        json={"product_id": pid, "warehouse_id": wh_a, "type": "IN", "quantity": 2},
    )
    # Transfer more than available -> should roll back fully.
    resp = client.post(
        "/api/stock/movements",
        json={
            "product_id": pid,
            "warehouse_id": wh_a,
            "dest_warehouse_id": wh_b,
            "type": "TRANSFER",
            "quantity": 5,
        },
    )
    assert resp.status_code == 400
    assert _level(client, pid, wh_a) == 2.0
    assert _level(client, pid, wh_b) == 0.0
