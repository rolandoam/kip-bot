from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

import pytest

from kartinsightsbot.config import Config


class FakeSubmission:
    """Test double that mimics the parts of a praw submission the bot uses."""

    def __init__(
        self,
        id: str,
        title: str,
        selftext: str,
        subreddit: str = "Karting",
        author: str = "alice",
        url: str | None = None,
    ) -> None:
        self.id = id
        self.title = title
        self.selftext = selftext
        self.url = url or f"https://reddit.com/r/{subreddit}/comments/{id}"
        self.subreddit = SimpleNamespace(display_name=subreddit)
        self.author = author
        self.reply_calls: list[str] = []
        self._reply_side_effect: Exception | None = None

    def set_reply_side_effect(self, exc: Exception | None) -> None:
        self._reply_side_effect = exc

    def reply(self, body: str) -> None:
        self.reply_calls.append(body)
        if self._reply_side_effect is not None:
            raise self._reply_side_effect


class FakeSubredditListing:
    def __init__(self, submissions: list[FakeSubmission]) -> None:
        self._submissions = submissions

    def new(self, limit: int = 50) -> list[FakeSubmission]:
        return list(self._submissions[:limit])


class FakeReddit:
    def __init__(self, submissions: list[FakeSubmission]) -> None:
        self._submissions = submissions
        self._by_id = {s.id: s for s in submissions}

    def subreddit(self, name: str) -> FakeSubredditListing:
        return FakeSubredditListing(self._submissions)

    def submission(self, id: str) -> FakeSubmission:
        return self._by_id[id]


class FakeHttpxResponse:
    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


@pytest.fixture
def tmp_state_path(tmp_path) -> str:
    return str(tmp_path / "state.json")


@pytest.fixture
def make_config(tmp_state_path: str) -> Callable[..., Config]:
    def _make(**overrides) -> Config:
        defaults = dict(
            reddit_client_id="cid",
            reddit_client_secret="csec",
            reddit_username="botuser",
            reddit_password="botpass",
            reddit_user_agent="kartinsights-test/0.1",
            kartinsights_api_key="apikey",
            subreddits=["Karting"],
            scan_interval=300,
            state_path=tmp_state_path,
        )
        defaults.update(overrides)
        return Config(**defaults)

    return _make


@pytest.fixture
def fake_submission() -> Callable[..., FakeSubmission]:
    def _make(
        id: str = "abc",
        title: str = "how do I improve my lap time?",
        selftext: str = "help please",
        subreddit: str = "Karting",
        author: str = "alice",
    ) -> FakeSubmission:
        return FakeSubmission(
            id=id,
            title=title,
            selftext=selftext,
            subreddit=subreddit,
            author=author,
        )

    return _make


@pytest.fixture
def patch_praw(monkeypatch) -> Callable[[list[FakeSubmission]], FakeReddit]:
    """Patches praw.Reddit in both scanner and replier modules to yield the given submissions.

    Returns the FakeReddit instance so tests can inspect it.
    """

    def _patch(submissions: list[FakeSubmission]) -> FakeReddit:
        fake = FakeReddit(submissions)

        def _factory(*args, **kwargs):
            return fake

        monkeypatch.setattr("kartinsightsbot.scanner.praw.Reddit", _factory)
        monkeypatch.setattr("kartinsightsbot.replier.praw.Reddit", _factory)
        return fake

    return _patch


@pytest.fixture
def patch_httpx(monkeypatch) -> Callable[..., None]:
    """Patches httpx.post used by the analyzer.

    Either returns a fake response with `response_json` on `.json()`, or
    raises the provided exception when called.
    """

    def _patch(response_json: dict | None = None, raises: Exception | None = None) -> None:
        def _post(*args, **kwargs):
            if raises is not None:
                raise raises
            assert response_json is not None
            return FakeHttpxResponse(response_json)

        monkeypatch.setattr("kartinsightsbot.analyzer.httpx.post", _post)

    return _patch
