# API contract and MongoDB layout (Group 10)

**Owner:** App lead (API + UI). The MongoDB layout below is what the Pre-compute + storage step wrote to Atlas
(source: `precompute_store_markdown.md`, 2026-11-30). The app only **reads** it, with the read-only user `team_reader`.

## 1. MongoDB Atlas (written by step 3–4)

Database: `recommender`

### Collection `recommendations` (314,448 documents, one per user)
```json
{
  "_id": "AE222HFZDH6BPTYFOUWGGU63YSIQ",
  "recommendations": ["B089QYP649", "B0C2C85JKV", "..."],
  "rated": [{ "parent_asin": "B0BW17W9GM", "rating": 5.0 }]
}
```
- `_id`: the original Amazon `user_id`.
- `recommendations`: exactly 10 `parent_asin`, already in rank order (position 1 = best). No scores are stored.
- `rated`: the user's past ratings (latest per product). No dates.

### Collection `products` (51,788 documents, one per product)
```json
{
  "_id": "B089QYP649",
  "title": "Turtle Beach Stealth 600 Wireless Surround Sound Gaming Headset ...",
  "main_category": "Video Games",
  "price": 168.75,
  "average_rating": 4.5,
  "image_url": "https://m.media-amazon.com/images/I/41kF5gBpgJL.jpg"
}
```
- `price` and `image_url` are `null` when missing (true for many products).

## 2. API (FastAPI)

Base URL: `https://game-picks-api.onrender.com` (locally `http://localhost:8000`). Interactive docs: `/docs`.

### `GET /recommendations/{user_id}`
Reads the user's document, then **all needed products in one query** (`$in`), and returns the 10 recommendations in the stored order (`$in` does not keep order, so the API re-orders).

```json
{
  "user_id": "AE222HFZDH6BPTYFOUWGGU63YSIQ",
  "recommendations": [
    { "rank": 1, "parent_asin": "B089QYP649", "title": "Turtle Beach Stealth 600 ...",
      "price": 168.75, "average_rating": 4.5, "image_url": "https://..." }
  ],
  "rated": [{ "parent_asin": "B0BW17W9GM", "rating": 5.0, "title": "..." }],
  "rated_total": 6,
  "db_lookup_ms": 24.8,
  "server_time_ms": 25.3
}
```
- `rated` holds at most the first 10 past ratings; `rated_total` is the full count.
- `db_lookup_ms`: time spent in MongoDB for this request (both reads), for the Q4 comparison. Also sent as the `X-DB-Time-Ms` header; `X-Process-Time-Ms` is the total server time.
- No `score` is returned: it is a ranking strength, not a star rating.
- Unknown user (not one of the 314,448 users with 3+ ratings): **404** `{"detail": "Unknown user_id"}`.
- The older address `/api/users/{user_id}/recommendations` returns the same response.

### `GET /api/users/sample?limit=5`
A few random user IDs (`$sample`), used by the speed test.

### `GET /health`
`{"status": "ok", "data_source": "mongodb"}` (`"fixtures"` when no database is configured).

## 3. Demo users (from the model handoff)

| Label on the page | user_id |
|---|---|
| Nintendo 3DS owner | `AE22CFXT3QZKUQJORVTGL3VQXAAA` |
| PC gaming keyboard buyer | `AE22323PICKFDFFMANILNBTZYXUA` |
| Xbox owner | `AE222HFZDH6BPTYFOUWGGU63YSIQ` |

## 4. Connection settings (never in GitHub)

| Setting | Value |
|---|---|
| `MONGODB_URI` | `mongodb+srv://team_reader:<password>@group10-recommender.0qekcpg.mongodb.net/` (password from the private group chat) |
| `MONGODB_DB` | `recommender` |

Put these in `backend/.env` locally and in Render's Environment settings. `.env` is excluded from Git.
