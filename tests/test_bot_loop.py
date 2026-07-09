from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from kartinsightsbot.analyzer import KartInsightsAnalyzer
from kartinsightsbot.replier import RedditReplier
from kartinsightsbot.scanner import SubredditScanner


def _run_once(scanner: SubredditScanner, analyzer, replier) -> None:
    """Mirror the body of bot.run's while-loop for a single iteration."""
    posts = scanner.scan_new_posts()
    for post in posts:
        result = analyzer.request_analysis(post)
        if result and replier.reply(result):
            scanner.mark_processed(post.post_id)


def test_restart_after_successful_reply_does_not_re_reply(
    make_config, tmp_state_path, fake_submission, patch_praw, patch_httpx
):
    sub = fake_submission(id="s1")
    patch_praw([sub])
    patch_httpx(response_json={"analysis_url": "https://example.com/a1"})

    config = make_config()
    scanner = SubredditScanner(config)
    analyzer = KartInsightsAnalyzer(config)
    replier = RedditReplier(config)

    _run_once(scanner, analyzer, replier)

    assert len(sub.reply_calls) == 1
    with open(tmp_state_path) as fh:
        assert json.load(fh) == ["s1"]

    # Simulate a restart with the same state path and the same submission still visible.
    patch_praw([sub])
    patch_httpx(response_json={"analysis_url": "https://example.com/a1"})

    scanner2 = SubredditScanner(config)
    analyzer2 = KartInsightsAnalyzer(config)
    replier2 = RedditReplier(config)

    _run_once(scanner2, analyzer2, replier2)

    # No duplicate reply.
    assert len(sub.reply_calls) == 1


def test_restart_after_failed_reply_does_retry(
    make_config, tmp_state_path, fake_submission, patch_praw, patch_httpx
):
    sub = fake_submission(id="s2")
    sub.set_reply_side_effect(RuntimeError("boom"))
    patch_praw([sub])
    patch_httpx(response_json={"analysis_url": "https://example.com/a2"})

    config = make_config()
    scanner = SubredditScanner(config)
    analyzer = KartInsightsAnalyzer(config)
    replier = RedditReplier(config)

    _run_once(scanner, analyzer, replier)

    # Reply was attempted (and swallowed the exception via RedditReplier.reply).
    assert len(sub.reply_calls) == 1
    # State file should NOT contain the id — the reply failed.
    assert not Path(tmp_state_path).exists() or json.loads(
        Path(tmp_state_path).read_text()
    ) == []

    # Restart: same state path, same submission still surfaced, this time reply succeeds.
    sub.set_reply_side_effect(None)
    patch_praw([sub])
    patch_httpx(response_json={"analysis_url": "https://example.com/a2"})

    scanner2 = SubredditScanner(config)
    analyzer2 = KartInsightsAnalyzer(config)
    replier2 = RedditReplier(config)

    _run_once(scanner2, analyzer2, replier2)

    assert len(sub.reply_calls) == 2
    with open(tmp_state_path) as fh:
        assert json.load(fh) == ["s2"]


def test_failed_analyze_does_not_mark(
    make_config, tmp_state_path, fake_submission, patch_praw, patch_httpx
):
    sub = fake_submission(id="s3")
    patch_praw([sub])
    patch_httpx(raises=httpx.HTTPError("api down"))

    config = make_config()
    scanner = SubredditScanner(config)
    analyzer = KartInsightsAnalyzer(config)
    replier = RedditReplier(config)

    _run_once(scanner, analyzer, replier)

    assert sub.reply_calls == []
    assert not Path(tmp_state_path).exists() or json.loads(
        Path(tmp_state_path).read_text()
    ) == []

    # Second cycle: analyzer now works.
    patch_praw([sub])
    patch_httpx(response_json={"analysis_url": "https://example.com/a3"})

    scanner2 = SubredditScanner(config)
    analyzer2 = KartInsightsAnalyzer(config)
    replier2 = RedditReplier(config)

    _run_once(scanner2, analyzer2, replier2)

    assert len(sub.reply_calls) == 1
    with open(tmp_state_path) as fh:
        assert json.load(fh) == ["s3"]


def test_reply_bool_return_gates_mark(
    monkeypatch, make_config, tmp_state_path, fake_submission, patch_praw, patch_httpx
):
    sub = fake_submission(id="s4")
    patch_praw([sub])
    patch_httpx(response_json={"analysis_url": "https://example.com/a4"})

    config = make_config()
    scanner = SubredditScanner(config)
    analyzer = KartInsightsAnalyzer(config)
    replier = RedditReplier(config)

    # Force reply to return False without raising.
    monkeypatch.setattr(replier, "reply", lambda result: False)

    mark_calls: list[str] = []
    original_mark = scanner.mark_processed

    def _spy(post_id: str) -> None:
        mark_calls.append(post_id)
        original_mark(post_id)

    monkeypatch.setattr(scanner, "mark_processed", _spy)

    _run_once(scanner, analyzer, replier)

    assert mark_calls == []
    assert not Path(tmp_state_path).exists() or json.loads(
        Path(tmp_state_path).read_text()
    ) == []
