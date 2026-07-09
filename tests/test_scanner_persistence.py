from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from kartinsightsbot import scanner as scanner_module
from kartinsightsbot.scanner import SubredditScanner


def test_seen_file_created_if_missing(make_config, tmp_state_path, patch_praw):
    patch_praw([])
    assert not Path(tmp_state_path).exists()

    scanner = SubredditScanner(make_config())
    assert scanner._seen == set()

    scanner.mark_processed("abc")

    assert Path(tmp_state_path).exists()
    with open(tmp_state_path) as fh:
        assert json.load(fh) == ["abc"]


def test_seen_file_read_if_present(make_config, tmp_state_path, patch_praw):
    patch_praw([])
    Path(tmp_state_path).write_text(json.dumps(["old1", "old2"]))

    scanner = SubredditScanner(make_config())

    assert "old1" in scanner._seen
    assert "old2" in scanner._seen


def test_scan_skips_already_seen(make_config, tmp_state_path, fake_submission, patch_praw):
    sub = fake_submission(id="known")
    patch_praw([sub])
    Path(tmp_state_path).write_text(json.dumps(["known"]))

    scanner = SubredditScanner(make_config())
    result = scanner.scan_new_posts()

    assert result == []
    assert sub.reply_calls == []


def test_scan_does_not_mark_before_reply(make_config, tmp_state_path, fake_submission, patch_praw):
    sub = fake_submission(id="fresh")
    patch_praw([sub])

    scanner = SubredditScanner(make_config())
    matches = scanner.scan_new_posts()

    assert len(matches) == 1
    assert matches[0].post_id == "fresh"
    # The scan itself should NOT have persisted anything.
    assert not Path(tmp_state_path).exists() or json.loads(Path(tmp_state_path).read_text()) == []
    assert scanner._seen == set()


def test_mark_processed_evicts_when_over_cap(
    monkeypatch, make_config, tmp_state_path, patch_praw
):
    patch_praw([])
    Path(tmp_state_path).write_text(json.dumps(["a", "b", "c"]))

    monkeypatch.setattr(scanner_module, "MAX_SEEN", 3)

    scanner = SubredditScanner(make_config())
    scanner.mark_processed("d")

    assert "a" not in scanner._seen
    assert scanner._seen == {"b", "c", "d"}
    with open(tmp_state_path) as fh:
        assert json.load(fh) == ["b", "c", "d"]


def test_corrupt_state_file_falls_back_to_empty(
    caplog, make_config, tmp_state_path, patch_praw
):
    patch_praw([])
    Path(tmp_state_path).write_text("not json {")

    with caplog.at_level("WARNING"):
        scanner = SubredditScanner(make_config())

    assert scanner._seen == set()
    assert any("state file" in rec.message.lower() for rec in caplog.records)


def test_save_is_atomic_ish(make_config, tmp_state_path, patch_praw):
    patch_praw([])
    scanner = SubredditScanner(make_config())
    scanner.mark_processed("abc")

    state_dir = Path(tmp_state_path).parent
    leftovers = [p for p in state_dir.iterdir() if p.suffix == ".tmp"]
    assert leftovers == []


def test_non_matching_posts_are_not_marked(
    make_config, tmp_state_path, fake_submission, patch_praw
):
    sub = fake_submission(
        id="nope", title="just saying hello", selftext="nothing to see"
    )
    patch_praw([sub])

    scanner = SubredditScanner(make_config())
    matches = scanner.scan_new_posts()

    assert matches == []
    assert scanner._seen == set()
    assert not Path(tmp_state_path).exists()


def test_state_path_default_is_kip_bot_state_json(monkeypatch):
    from kartinsightsbot.config import Config

    for var in [
        "STATE_PATH",
        "REDDIT_CLIENT_ID",
        "REDDIT_CLIENT_SECRET",
        "REDDIT_USERNAME",
        "REDDIT_PASSWORD",
        "REDDIT_USER_AGENT",
        "KARTINSIGHTS_API_KEY",
        "SUBREDDITS",
        "SCAN_INTERVAL",
    ]:
        monkeypatch.delenv(var, raising=False)

    monkeypatch.setenv("REDDIT_CLIENT_ID", "x")
    monkeypatch.setenv("REDDIT_CLIENT_SECRET", "x")
    monkeypatch.setenv("REDDIT_USERNAME", "x")
    monkeypatch.setenv("REDDIT_PASSWORD", "x")
    monkeypatch.setenv("KARTINSIGHTS_API_KEY", "x")

    # Avoid picking up a real .env if the repo has one during test runs.
    monkeypatch.setattr("kartinsightsbot.config.load_dotenv", lambda: None)

    cfg = Config.from_env()
    assert cfg.state_path == "kip-bot-state.json"


def test_state_path_from_env(monkeypatch, tmp_path):
    from kartinsightsbot.config import Config

    monkeypatch.setenv("REDDIT_CLIENT_ID", "x")
    monkeypatch.setenv("REDDIT_CLIENT_SECRET", "x")
    monkeypatch.setenv("REDDIT_USERNAME", "x")
    monkeypatch.setenv("REDDIT_PASSWORD", "x")
    monkeypatch.setenv("KARTINSIGHTS_API_KEY", "x")
    target = str(tmp_path / "foo.json")
    monkeypatch.setenv("STATE_PATH", target)
    monkeypatch.setattr("kartinsightsbot.config.load_dotenv", lambda: None)

    cfg = Config.from_env()
    assert cfg.state_path == target
