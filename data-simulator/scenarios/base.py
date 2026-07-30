"""Base Locust user for the e-commerce load simulator.

Each simulated user registers a fresh account, then drives the real REST API
(browse, cart, checkout, search, review) while emitting clickstream events —
generating realistic data across every table for the data pipeline.
"""

import random
import uuid

from locust import HttpUser, between

DEVICES = ["desktop", "mobile", "tablet"]
PAYMENT_METHODS = ["credit_card", "bank_transfer", "cod"]

SHIPPING_ADDRESS = {
    "street": "123 Load Test St",
    "city": "Ho Chi Minh City",
    "state": "HCM",
    "zip": "70000",
    "country": "VN",
}


class BaseApiUser(HttpUser):
    """Shared auth + helper methods. Not instantiated directly (abstract)."""

    abstract = True
    wait_time = between(1, 4)

    def on_start(self) -> None:
        self.session_id = str(uuid.uuid4())
        self.token: str | None = None
        self.products: list[dict] = []
        self._register_and_login()
        self._load_catalog()

    # ---- auth ----
    def _register_and_login(self) -> None:
        email = f"sim_{uuid.uuid4().hex[:12]}@load.test"
        password = "password123"
        self.client.post(
            "/api/auth/register",
            json={"email": email, "password": password, "name": "Sim User"},
            name="/auth/register",
        )
        r = self.client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
            name="/auth/login",
        )
        if r.status_code == 200:
            self.token = r.json().get("access_token")

    @property
    def auth(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    # ---- events ----
    def emit(self, event_type: str, data: dict | None = None) -> None:
        self.client.post(
            "/api/events",
            json={
                "event_type": event_type,
                "session_id": self.session_id,
                "data": data or {},
                "device_type": random.choice(DEVICES),
            },
            headers=self.auth,
            name="/events",
        )

    # ---- catalog / browse ----
    def _load_catalog(self) -> None:
        r = self.client.get("/api/products?page_size=40", name="/products")
        if r.status_code == 200:
            self.products = r.json().get("data", [])

    def view_random_product(self) -> dict | None:
        if not self.products:
            return None
        p = random.choice(self.products)
        self.client.get(f"/api/products/{p['id']}", name="/products/[id]")
        self.emit(
            "product_view",
            {"product_id": p["id"], "product_name": p["name"], "price": float(p["price"])},
        )
        return p

    # ---- cart / checkout ----
    def add_to_cart(self, product: dict, quantity: int = 1) -> bool:
        r = self.client.post(
            "/api/cart/items",
            json={"product_id": product["id"], "quantity": quantity},
            headers=self.auth,
            name="/cart/items",
        )
        if r.status_code == 201:
            self.emit("add_to_cart", {"product_id": product["id"], "quantity": quantity})
            return True
        return False

    def checkout(self) -> dict | None:
        self.emit("checkout_start", {})
        r = self.client.post(
            "/api/orders",
            json={
                "shipping_address": SHIPPING_ADDRESS,
                "payment_method": random.choice(PAYMENT_METHODS),
            },
            headers=self.auth,
            name="/orders",
        )
        return r.json() if r.status_code == 201 else None

    def buy_products(self, count: int = 1) -> list[dict]:
        """View + add N random products, then checkout. Returns purchased products."""
        if not self.products:
            return []
        picks = random.sample(self.products, min(count, len(self.products)))
        bought = [p for p in picks if (self.view_random_product() or p) and self.add_to_cart(p)]
        if bought:
            self.checkout()
        return bought
