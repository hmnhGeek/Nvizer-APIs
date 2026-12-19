import os
from enum import Enum

import httpx
from fastapi import APIRouter, HTTPException, Query, Response

# GNews only accepts browser requests from localhost on this plan, so the API fetches news for the frontend
GNEWS_BASE = "https://gnews.io/api/v4"

feed_controller_router = APIRouter()


class Category(str, Enum):
    general = "general"
    world = "world"
    nation = "nation"
    business = "business"
    technology = "technology"
    entertainment = "entertainment"
    sports = "sports"
    science = "science"
    health = "health"


def fetch_from_gnews(path: str, params: dict, response: Response):
    api_key = os.environ.get("GNEWS_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="News is not configured.")

    try:
        upstream = httpx.get(f"{GNEWS_BASE}/{path}", params={**params, "apikey": api_key}, timeout=8)
        upstream.raise_for_status()
        body = upstream.json()
    except (httpx.HTTPError, ValueError):
        # The underlying error carries the request URL, which includes the key, so it is not passed on
        raise HTTPException(status_code=502, detail="Could not fetch news.") from None

    # Let Vercel's CDN reuse results to spare the daily request quota
    response.headers["Cache-Control"] = "public, s-maxage=300"
    return body


@feed_controller_router.get("/top_headlines")
def top_headlines(response: Response, category: Category = Category.general):
    return fetch_from_gnews("top-headlines", {"category": category.value, "lang": "en"}, response)


@feed_controller_router.get("/search")
def search(response: Response, q: str = Query(min_length=1, max_length=200)):
    return fetch_from_gnews("search", {"q": q}, response)
