"""Where the API gets its data from.

The layout matches what the Pre-compute + storage step wrote to MongoDB Atlas
(see api_contract.md):
  recommendations: {_id: user_id, recommendations: [10 parent_asin, best first], rated: [{parent_asin, rating}]}
  products:        {_id: parent_asin, title, main_category, price|null, average_rating, image_url|null}

Two interchangeable sources with the same methods:
- FixtureRepository: sample JSON files in /fixtures (same layout, made-up products), for working offline.
- MongoRepository: the team's MongoDB Atlas (read-only user team_reader).

main.py picks one based on the MONGODB_URI setting.
"""
import json
import os
import random
from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


class FixtureRepository:
    name = "fixtures"

    def __init__(self, folder: Path = FIXTURES_DIR):
        products = json.loads((folder / "products.json").read_text())
        users = json.loads((folder / "recommendations.json").read_text())
        self.products = {p["_id"]: p for p in products}
        self.users = {u["_id"]: u for u in users}

    def get_user(self, user_id: str):
        return self.users.get(user_id)

    def get_products(self, product_ids: list[str]) -> dict:
        return {pid: self.products[pid] for pid in product_ids if pid in self.products}

    def sample_user_ids(self, limit: int) -> list[str]:
        ids = list(self.users)
        return random.sample(ids, min(limit, len(ids)))


class MongoRepository:
    name = "mongodb"

    def __init__(self, uri: str, db_name: str = "recommender", client=None):
        if client is None:
            from pymongo import MongoClient
            client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        db = client[db_name]
        self.users = db[os.getenv("MONGODB_RECS_COLLECTION", "recommendations")]
        self.products = db[os.getenv("MONGODB_PRODUCTS_COLLECTION", "products")]

    def get_user(self, user_id: str):
        return self.users.find_one({"_id": user_id})

    def get_products(self, product_ids: list[str]) -> dict:
        if not product_ids:
            return {}
        # one query for all products; $in does not keep the order, so main.py re-orders
        return {p["_id"]: p for p in self.products.find({"_id": {"$in": list(product_ids)}})}

    def sample_user_ids(self, limit: int) -> list[str]:
        pipeline = [{"$sample": {"size": limit}}, {"$project": {"_id": 1}}]
        return [doc["_id"] for doc in self.users.aggregate(pipeline)]
