import uuid

from sqlalchemy import update

from app.models.product import Product
from tests.conftest import ORDER_PAYLOAD


async def _add_to_cart(auth_client, pid: str, quantity: int = 1):
    return await auth_client.post(
        "/api/cart/items", json={"product_id": pid, "quantity": quantity}
    )


async def test_create_order_happy_path(auth_client, sample_products, db_session):
    pid = sample_products["in_stock"]["id"]
    await _add_to_cart(auth_client, str(pid), 2)

    resp = await auth_client.post("/api/orders", json=ORDER_PAYLOAD)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "confirmed"
    assert float(body["total_amount"]) == 999.00 * 2
    assert len(body["items"]) == 1

    # Stock was deducted (10 - 2 = 8)
    product = await db_session.get(Product, pid)
    assert product.stock == 8


async def test_create_order_empty_cart(auth_client):
    resp = await auth_client.post("/api/orders", json=ORDER_PAYLOAD)
    assert resp.status_code == 422


async def test_create_order_insufficient_stock(auth_client, sample_products, db_session):
    pid = sample_products["in_stock"]["id"]
    await _add_to_cart(auth_client, str(pid), 5)

    # Drop stock below the cart quantity after it was added.
    await db_session.execute(update(Product).where(Product.id == pid).values(stock=1))
    await db_session.commit()

    resp = await auth_client.post("/api/orders", json=ORDER_PAYLOAD)
    assert resp.status_code == 422


async def test_list_and_get_order(auth_client, sample_products):
    pid = str(sample_products["in_stock"]["id"])
    await _add_to_cart(auth_client, pid, 1)
    created = await auth_client.post("/api/orders", json=ORDER_PAYLOAD)
    order_id = created.json()["id"]

    listing = await auth_client.get("/api/orders")
    assert listing.status_code == 200
    assert listing.json()["total"] >= 1

    detail = await auth_client.get(f"/api/orders/{order_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == order_id


async def test_get_order_not_found(auth_client):
    resp = await auth_client.get(f"/api/orders/{uuid.uuid4()}")
    assert resp.status_code == 404
