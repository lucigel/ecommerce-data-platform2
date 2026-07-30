"""Searcher (weight 10%): semantic search → maybe view a result."""

import random

from locust import task

from scenarios.base import BaseApiUser

SEARCH_TERMS = [
    "noise cancelling headphones",
    "laptop for work",
    "something to make coffee",
    "running shoes",
    "book about data engineering",
    "warm jacket for winter",
    "flagship smartphone",
    "gift for a gamer",
    "office chair",
    "wireless earbuds",
]


class SearcherUser(BaseApiUser):
    weight = 10

    @task
    def search(self) -> None:
        q = random.choice(SEARCH_TERMS)
        r = self.client.get("/api/products/search", params={"q": q}, name="/products/search")
        results = r.json().get("data", []) if r.status_code == 200 else []
        self.emit(
            "search",
            {"query": q, "results_count": len(results), "search_type": "semantic"},
        )
        if results:
            p = random.choice(results[:5])
            self.client.get(f"/api/products/{p['id']}", name="/products/[id]")
            self.emit("product_view", {"product_id": p["id"], "product_name": p["name"]})
