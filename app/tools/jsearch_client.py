import asyncio
import logging
import time

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

JSEARCH_BASE_URL = "https://jsearch.p.rapidapi.com"


class JSearchClient:
    """Client for the RapidAPI JSearch endpoint.

    Free tier: 500 requests/month. Implements local rate limiting with backoff.
    """

    def __init__(self) -> None:
        self._request_count = 0
        self._window_start = time.monotonic()
        self._monthly_limit = 500

    def _check_rate_limit(self) -> None:
        now = time.monotonic()
        elapsed = now - self._window_start
        if elapsed > 30 * 24 * 3600:
            self._request_count = 0
            self._window_start = now
        if self._request_count >= self._monthly_limit:
            raise RateLimitExceededError(
                f"JSearch monthly rate limit of {self._monthly_limit} reached"
            )

    async def search(
        self,
        query: str,
        location: str = "",
        page: int = 1,
        num_pages: int = 1,
        date_posted: str = "all",
    ) -> list[dict]:
        """Search for jobs via JSearch API.

        Args:
            query: Job search query (e.g. "Python developer").
            location: Optional location filter.
            page: Page number (1-indexed).
            num_pages: Number of pages to fetch.
            date_posted: Filter by date posted (all, today, 3days, week, month).

        Returns:
            List of normalized job dicts.
        """
        self._check_rate_limit()

        headers = {
            "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }

        # When no location specified, search each allowed city separately
        if not location:
            all_jobs: list[dict] = []
            seen_ids: set[str] = set()
            async with httpx.AsyncClient(timeout=60.0) as client:
                for i, city in enumerate(settings.ALLOWED_LOCATIONS):
                    params = {
                        "query": f"{query} in {city}",
                        "page": str(page),
                        "num_pages": str(num_pages),
                        "date_posted": date_posted,
                    }
                    city_jobs = await self._fetch_jobs(
                        client, headers, params, page, num_pages
                    )
                    for job in city_jobs:
                        eid = job.get("external_id")
                        if eid and eid not in seen_ids:
                            seen_ids.add(eid)
                            all_jobs.append(job)
                    # Small delay between city searches to avoid rate limiting
                    if i < len(settings.ALLOWED_LOCATIONS) - 1:
                        await asyncio.sleep(1)
            return self._filter_by_location(all_jobs)

        params = {
            "query": f"{query} in {location}",
            "page": str(page),
            "num_pages": str(num_pages),
            "date_posted": date_posted,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            all_jobs = await self._fetch_jobs(client, headers, params, page, num_pages)
        return self._filter_by_location(all_jobs)

    async def _fetch_jobs(
        self,
        client: httpx.AsyncClient,
        headers: dict,
        params: dict,
        page: int,
        num_pages: int,
    ) -> list[dict]:
        """Fetch jobs from JSearch API with pagination and retry logic."""
        all_jobs: list[dict] = []

        for p in range(page, page + num_pages):
            params["page"] = str(p)
            try:
                response = await client.get(
                    f"{JSEARCH_BASE_URL}/search-v2",
                    headers=headers,
                    params=params,
                )
                response.raise_for_status()
                self._request_count += 1

                data = response.json()
                raw_jobs = (
                    data.get("data", {}).get("jobs", [])
                    if isinstance(data.get("data"), dict)
                    else data.get("data", [])
                )
                for raw in raw_jobs:
                    normalized = self._normalize_job(raw)
                    if normalized:
                        all_jobs.append(normalized)

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    logger.warning("JSearch rate limited, backing off")
                    await asyncio.sleep(2 ** (p - page + 1))
                    continue
                logger.error("JSearch HTTP error: %s", e.response.status_code)
                raise JSearchAPIError(
                    f"JSearch API error: {e.response.status_code}"
                ) from e
            except httpx.RequestError as e:
                logger.error("JSearch request failed: %s", e)
                raise JSearchAPIError(
                    f"JSearch request failed: {e}"
                ) from e

        return all_jobs

    def _filter_by_location(self, jobs: list[dict]) -> list[dict]:
        """Filter jobs to only include those in allowed locations."""
        allowed = [
            loc.lower() for loc in settings.ALLOWED_LOCATIONS
        ]
        filtered = []
        for job in jobs:
            loc = (job.get("location") or "").lower()
            if not loc:
                filtered.append(job)
                continue
            if any(pattern in loc for pattern in allowed):
                filtered.append(job)
            else:
                logger.debug("Filtering out job at location: %s", job.get("location"))
        logger.info(
            "Location filter: %d/%d jobs passed", len(filtered), len(jobs)
        )
        return filtered

    def _normalize_job(self, raw: dict) -> dict | None:
        """Normalize a raw JSearch result to our job schema."""
        job_id = raw.get("job_id")
        title = raw.get("job_title")
        company = raw.get("employer_name")
        if not job_id or not title or not company:
            return None

        salary_min = None
        salary_max = None
        if raw.get("job_min_salary"):
            salary_min = int(float(raw["job_min_salary"]))
        if raw.get("job_max_salary"):
            salary_max = int(float(raw["job_max_salary"]))

        return {
            "external_id": str(job_id),
            "title": title,
            "company": company,
            "location": (
                raw.get("job_city")
                or raw.get("job_state")
                or raw.get("job_country")
                or ""
            ),
            "salary_min": salary_min,
            "salary_max": salary_max,
            "description": raw.get("job_description", ""),
            "url": raw.get("job_apply_link") or raw.get("job_google_link") or "",
            "source": "jsearch",
        }


class JSearchAPIError(Exception):
    pass


class RateLimitExceededError(JSearchAPIError):
    pass
