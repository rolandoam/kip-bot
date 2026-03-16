from __future__ import annotations

import logging
import re
from dataclasses import dataclass

import praw

from .config import Config

logger = logging.getLogger(__name__)

KEYWORDS: list[re.Pattern[str]] = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in [
        r"how (do I|can I|to) improve",
        r"lap time",
        r"racing line",
        r"telemetry",
        r"data log",
        r"onboard video",
        r"what am I doing wrong",
        r"tips for (faster|getting faster|improving)",
        r"analyze my",
    ]
]


@dataclass
class MatchedPost:
    post_id: str
    title: str
    url: str
    selftext: str
    subreddit: str
    author: str


def _matches(text: str) -> bool:
    return any(kw.search(text) for kw in KEYWORDS)


class SubredditScanner:
    def __init__(self, config: Config) -> None:
        self.reddit = praw.Reddit(
            client_id=config.reddit_client_id,
            client_secret=config.reddit_client_secret,
            username=config.reddit_username,
            password=config.reddit_password,
            user_agent=config.reddit_user_agent,
        )
        self.subreddits = config.subreddits
        self._seen: set[str] = set()

    def scan_new_posts(self) -> list[MatchedPost]:
        matches: list[MatchedPost] = []
        multi = "+".join(self.subreddits)
        subreddit = self.reddit.subreddit(multi)

        for submission in subreddit.new(limit=50):
            if submission.id in self._seen:
                continue
            self._seen.add(submission.id)

            text = f"{submission.title} {submission.selftext}"
            if _matches(text):
                logger.info("Matched post %s: %s", submission.id, submission.title)
                matches.append(
                    MatchedPost(
                        post_id=submission.id,
                        title=submission.title,
                        url=submission.url,
                        selftext=submission.selftext,
                        subreddit=submission.subreddit.display_name,
                        author=str(submission.author),
                    )
                )

        return matches
