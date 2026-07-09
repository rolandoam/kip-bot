from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path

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

# Maximum number of processed post IDs to retain on disk. `subreddit.new(limit=50)`
# will never surface a submission older than the newest 50, so any cap
# comfortably larger than the per-cycle fetch limit is safe. If that limit
# is ever raised beyond MAX_SEEN, this cap must be raised too.
MAX_SEEN = 5000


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
        self._state_path = Path(config.state_path)
        self._seen_order: list[str] = self._load_seen()
        self._seen: set[str] = set(self._seen_order)

    def _load_seen(self) -> list[str]:
        """Load the ordered list of processed post IDs from disk.

        Returns an empty list if the state file does not exist or is
        unreadable/corrupt.
        """
        if not self._state_path.exists():
            return []
        try:
            with self._state_path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError, ValueError):
            logger.warning(
                "Could not read state file %s; starting with empty set",
                self._state_path,
                exc_info=True,
            )
            return []
        if not isinstance(data, list):
            logger.warning(
                "State file %s did not contain a JSON list; ignoring",
                self._state_path,
            )
            return []
        return [str(item) for item in data]

    def _save_seen(self) -> None:
        """Atomically persist `_seen_order` to `_state_path`."""
        tmp_path = self._state_path.with_name(self._state_path.name + ".tmp")
        try:
            parent = self._state_path.parent
            if str(parent) and not parent.exists():
                parent.mkdir(parents=True, exist_ok=True)
            with tmp_path.open("w", encoding="utf-8") as fh:
                json.dump(self._seen_order, fh)
            os.replace(tmp_path, self._state_path)
        except OSError:
            logger.exception(
                "Failed to persist state file %s", self._state_path
            )
            # Best-effort cleanup of any leftover temp file
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                pass

    def mark_processed(self, post_id: str) -> None:
        """Record that a post has been successfully processed (analyze + reply).

        Persists the updated set of IDs to disk. Evicts the oldest entries
        once the cap is exceeded.
        """
        if post_id in self._seen:
            return
        self._seen.add(post_id)
        self._seen_order.append(post_id)
        while len(self._seen_order) > MAX_SEEN:
            evicted = self._seen_order.pop(0)
            self._seen.discard(evicted)
        self._save_seen()

    def scan_new_posts(self) -> list[MatchedPost]:
        matches: list[MatchedPost] = []
        multi = "+".join(self.subreddits)
        subreddit = self.reddit.subreddit(multi)

        for submission in subreddit.new(limit=50):
            if submission.id in self._seen:
                continue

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
