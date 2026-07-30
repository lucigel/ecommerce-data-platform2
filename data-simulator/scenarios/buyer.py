"""Buying user (weight 20%): browse → add 1-3 items → checkout."""

import random

from locust import task

from scenarios.base import BaseApiUser


class BuyingUser(BaseApiUser):
    weight = 20

    @task
    def buy(self) -> None:
        self.emit("page_view", {"page": "/"})
        self.buy_products(count=random.randint(1, 3))
