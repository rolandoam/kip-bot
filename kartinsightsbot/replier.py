from __future__ import annotations

import logging

import praw

from .analyzer import AnalysisResult
from .config import Config

logger = logging.getLogger(__name__)

REPLY_TEMPLATE = (
    "Hey! I ran a quick analysis on this using [KartInsights Pro]"
    "(https://kartinsightspro.app). Check it out here:\n\n"
    "{analysis_url}\n\n"
    "---\n"
    "^(I'm a bot. Questions/feedback? Message the maintainer.)"
)


class RedditReplier:
    def __init__(self, config: Config) -> None:
        self.reddit = praw.Reddit(
            client_id=config.reddit_client_id,
            client_secret=config.reddit_client_secret,
            username=config.reddit_username,
            password=config.reddit_password,
            user_agent=config.reddit_user_agent,
        )

    def reply(self, result: AnalysisResult) -> bool:
        """Post a reply to the matched submission. Returns True on success."""
        try:
            submission = self.reddit.submission(id=result.post_id)
            body = REPLY_TEMPLATE.format(analysis_url=result.analysis_url)
            submission.reply(body=body)
            logger.info("Replied to post %s", result.post_id)
            return True
        except Exception:
            logger.exception("Failed to reply to post %s", result.post_id)
            return False
