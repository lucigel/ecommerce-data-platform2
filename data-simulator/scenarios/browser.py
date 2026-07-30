"""Browsing user (weight 40%): homepage → view 3-5 random products."""

import random

from locust import task

from scenarios.base import BaseApiUser


class BrowsingUser(BaseApiUser):
    weight = 40

    @task
    def browse(self) -> None:
        self.emit("page_view", {"page": "/"})
        for _ in range(random.randint(3, 5)):
            self.view_random_product()
