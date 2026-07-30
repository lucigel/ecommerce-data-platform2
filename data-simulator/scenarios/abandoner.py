"""Window shopper (weight 15%): browse → add to cart → leave (no checkout)."""

import random

from locust import task

from scenarios.base import BaseApiUser


class AbandonerUser(BaseApiUser):
    weight = 15

    @task
    def abandon(self) -> None:
        self.emit("page_view", {"page": "/"})
        for _ in range(random.randint(1, 3)):
            p = self.view_random_product()
            if p:
                self.add_to_cart(p)
        # Leaves without checking out.
