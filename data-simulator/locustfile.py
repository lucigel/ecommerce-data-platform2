"""Locust entry point for the e-commerce data simulator.

Run headless via scripts/generate-data.sh, or interactively:
    locust -f locustfile.py --host http://localhost:8000

User class weights (relative traffic mix):
    Browsing 40 | Buying 20 | Abandoner 15 | Returning 10 | Searcher 10 | Reviewer 5
Locust discovers the imported HttpUser subclasses automatically.
"""

from scenarios.abandoner import AbandonerUser
from scenarios.browser import BrowsingUser
from scenarios.buyer import BuyingUser
from scenarios.returner import ReturningUser
from scenarios.reviewer import ReviewerUser
from scenarios.searcher import SearcherUser

__all__ = [
    "BrowsingUser",
    "BuyingUser",
    "AbandonerUser",
    "ReturningUser",
    "SearcherUser",
    "ReviewerUser",
]
