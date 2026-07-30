"""Reviewer (weight 5%): buy a product → submit a review for it."""

import random

from locust import task

from scenarios.base import BaseApiUser

COMMENTS = [
    "Great product, highly recommend!",
    "Good value for the price.",
    "Works as described.",
    "Happy with this purchase.",
    "Decent quality, fast shipping.",
]


class ReviewerUser(BaseApiUser):
    weight = 5

    @task
    def review(self) -> None:
        bought = self.buy_products(count=1)
        if not bought:
            return
        product = bought[0]
        rating = random.randint(3, 5)
        self.client.post(
            f"/api/products/{product['id']}/reviews",
            json={"rating": rating, "comment": random.choice(COMMENTS)},
            headers=self.auth,
            name="/products/[id]/reviews",
        )
        self.emit("review_submitted", {"product_id": product["id"], "rating": rating})
