"""Product recommendation API (FastAPI).

Run locally:   uvicorn app.main:app --reload
Docs:          http://localhost:8000/docs
"""
import os
import time
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .repository import FixtureRepository, MongoRepository

try:                                   # read settings from a .env file if one exists
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

MAX_RATED_SHOWN = 10                   # past ratings returned for the page (some users have hundreds)


def build_repository():
    uri = os.getenv("MONGODB_URI")
    if uri:
        return MongoRepository(uri, os.getenv("MONGODB_DB", "recommender"))
    return FixtureRepository()


app = FastAPI(title="Product Recommender API", version="2.0.0",
              description="Serves the pre-computed ALS recommendations stored in MongoDB Atlas.")
app.state.repo = build_repository()

# Allow the React page (on another address) to call this API
allowed = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in allowed.split(",") if o.strip()],  # tolerate a trailing slash
    allow_methods=["GET"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time-Ms", "X-DB-Time-Ms"],
)


@app.middleware("http")
async def add_process_time(request: Request, call_next):
    """Total time the server spends on each request."""
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - start) * 1000:.2f}"
    return response


# ---------- response shapes (see api_contract.md) ----------
class Product(BaseModel):
    rank: int
    parent_asin: str
    title: Optional[str] = None
    price: Optional[float] = None
    average_rating: Optional[float] = None
    image_url: Optional[str] = None


class RatedProduct(BaseModel):
    parent_asin: str
    rating: float
    title: Optional[str] = None


class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: list[Product]
    rated: list[RatedProduct]
    rated_total: int
    db_lookup_ms: float
    server_time_ms: float


class SampleUsers(BaseModel):
    user_ids: list[str]


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {"status": "ok", "data_source": app.state.repo.name}


@app.get("/api/users/sample", response_model=SampleUsers)
def sample_users(limit: int = Query(5, ge=1, le=20)):
    return {"user_ids": app.state.repo.sample_user_ids(limit)}


def _recommendations(user_id: str, response_headers: dict):
    start = time.perf_counter()
    repo = app.state.repo

    # MongoDB lookup (timed separately for the Q4 comparison): 1 read for the user, 1 read for all products
    db_start = time.perf_counter()
    user = repo.get_user(user_id.strip())
    if not user:
        raise HTTPException(status_code=404, detail="Unknown user_id")
    rec_ids = list(user.get("recommendations", []))[:10]
    rated_all = user.get("rated", [])
    rated = rated_all[:MAX_RATED_SHOWN]
    products = repo.get_products(rec_ids + [r["parent_asin"] for r in rated])
    db_ms = (time.perf_counter() - db_start) * 1000

    def info(pid):
        return products.get(pid, {})

    body = {
        "user_id": user["_id"],
        # keep the stored order: position 1 = best
        "recommendations": [
            {"rank": i, "parent_asin": pid, "title": info(pid).get("title"), "price": info(pid).get("price"),
             "average_rating": info(pid).get("average_rating"), "image_url": info(pid).get("image_url")}
            for i, pid in enumerate(rec_ids, start=1)
        ],
        "rated": [{"parent_asin": r["parent_asin"], "rating": r["rating"], "title": info(r["parent_asin"]).get("title")}
                  for r in rated],
        "rated_total": len(rated_all),
        "db_lookup_ms": round(db_ms, 2),
        "server_time_ms": round((time.perf_counter() - start) * 1000, 2),
    }
    response_headers["X-DB-Time-Ms"] = f"{db_ms:.2f}"
    return body


@app.get("/recommendations/{user_id}", response_model=RecommendationResponse)
def recommendations(user_id: str, request: Request):
    headers = {}
    body = _recommendations(user_id, headers)
    return JSONResponse(content=RecommendationResponse(**body).model_dump(), headers=headers)


# Older address, kept so earlier links keep working
@app.get("/api/users/{user_id}/recommendations", response_model=RecommendationResponse, include_in_schema=False)
def recommendations_legacy(user_id: str, request: Request):
    return recommendations(user_id, request)
