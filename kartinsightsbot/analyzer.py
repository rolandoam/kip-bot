from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from .config import Config
from .scanner import MatchedPost

logger = logging.getLogger(__name__)

API_URL = "https://kartinsightspro.app/api/reddit"


@dataclass
class AnalysisResult:
    analysis_url: str
    post_id: str


class KartInsightsAnalyzer:
    def __init__(self, config: Config) -> None:
        self.api_key = config.kartinsights_api_key

    def request_analysis(self, post: MatchedPost) -> AnalysisResult | None:
        """Send a post to the KartInsights API for analysis.

        Returns an AnalysisResult on success, or None on failure.
        """
        try:
            response = httpx.post(
                API_URL,
                json={
                    "post_id": post.post_id,
                    "title": post.title,
                    "url": post.url,
                    "selftext": post.selftext,
                    "subreddit": post.subreddit,
                    "author": post.author,
                },
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()
            return AnalysisResult(
                analysis_url=data["analysis_url"],
                post_id=post.post_id,
            )
        except httpx.HTTPError:
            logger.exception("Failed to request analysis for post %s", post.post_id)
            return None
