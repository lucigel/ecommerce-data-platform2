"""Returning customer (weight 10%): buy → view order history → buy again."""

from locust import task

from scenarios.base import BaseApiUser


class ReturningUser(BaseApiUser):
    weight = 10

    @task
    def repeat_purchase(self) -> None:
        self.buy_products(count=1)
        self.client.get("/api/orders", headers=self.auth, name="/orders")
        self.buy_products(count=1)
