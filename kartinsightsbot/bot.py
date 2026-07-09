from __future__ import annotations

import logging
import time

from .analyzer import KartInsightsAnalyzer
from .config import Config
from .replier import RedditReplier
from .scanner import SubredditScanner

logger = logging.getLogger(__name__)


def run(config: Config) -> None:
    scanner = SubredditScanner(config)
    analyzer = KartInsightsAnalyzer(config)
    replier = RedditReplier(config)

    logger.info(
        "Bot started — monitoring r/%s every %ds",
        ", r/".join(config.subreddits),
        config.scan_interval,
    )

    while True:
        try:
            posts = scanner.scan_new_posts()
            for post in posts:
                result = analyzer.request_analysis(post)
                if result and replier.reply(result):
                    scanner.mark_processed(post.post_id)
        except Exception:
            logger.exception("Error during scan cycle")

        time.sleep(config.scan_interval)
