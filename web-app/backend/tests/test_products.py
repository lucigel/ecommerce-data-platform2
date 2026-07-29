import uuid


async def test_list_products_returns_paginated(client, sample_products):
    resp = await client.get("/api/products")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 2
    assert len(body["data"]) >= 2
    assert {"page", "page_size", "total"} <= body.keys()


async def test_list_products_filter_by_category(client, sample_products):
    resp = await client.get(
        "/api/products", params={"category_id": str(sample_products["category_id"])}
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) == 2
    assert all(p["category_id"] == str(sample_products["category_id"]) for p in data)


async def test_list_products_search(client, sample_products):
    resp = await client.get("/api/products", params={"search": "Phone"})
    assert resp.status_code == 200
    names = [p["name"] for p in resp.json()["data"]]
    assert any("Phone" in n for n in names)


async def test_get_product_detail(client, sample_products):
    pid = sample_products["in_stock"]["id"]
    resp = await client.get(f"/api/products/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Phone"


async def test_get_product_not_found(client):
    resp = await client.get(f"/api/products/{uuid.uuid4()}")
    assert resp.status_code == 404


async def test_list_categories(client, sample_products):
    resp = await client.get("/api/products/categories")
    assert resp.status_code == 200
    slugs = [c["slug"] for c in resp.json()]
    assert "electronics" in slugs
