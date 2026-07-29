async def test_add_and_get_cart(auth_client, sample_products):
    pid = str(sample_products["in_stock"]["id"])
    add = await auth_client.post("/api/cart/items", json={"product_id": pid, "quantity": 2})
    assert add.status_code == 201

    cart = await auth_client.get("/api/cart")
    assert cart.status_code == 200
    body = cart.json()
    assert body["item_count"] == 1
    assert body["items"][0]["quantity"] == 2
    assert float(body["total"]) == 999.00 * 2


async def test_add_exceeding_stock_rejected(auth_client, sample_products):
    pid = str(sample_products["out_of_stock"]["id"])
    resp = await auth_client.post("/api/cart/items", json={"product_id": pid, "quantity": 1})
    assert resp.status_code == 422


async def test_update_cart_quantity(auth_client, sample_products):
    pid = str(sample_products["in_stock"]["id"])
    await auth_client.post("/api/cart/items", json={"product_id": pid, "quantity": 1})
    upd = await auth_client.put(f"/api/cart/items/{pid}", json={"product_id": pid, "quantity": 3})
    assert upd.status_code == 200

    cart = await auth_client.get("/api/cart")
    assert cart.json()["items"][0]["quantity"] == 3


async def test_remove_cart_item(auth_client, sample_products):
    pid = str(sample_products["in_stock"]["id"])
    await auth_client.post("/api/cart/items", json={"product_id": pid, "quantity": 1})
    rm = await auth_client.delete(f"/api/cart/items/{pid}")
    assert rm.status_code == 204

    cart = await auth_client.get("/api/cart")
    assert cart.json()["item_count"] == 0


async def test_cart_requires_auth(client):
    resp = await client.get("/api/cart")
    assert resp.status_code in (401, 403)
