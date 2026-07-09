from __future__ import annotations

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    reddit_client_id: str
    reddit_client_secret: str
    reddit_username: str
    reddit_password: str
    reddit_user_agent: str
    kartinsights_api_key: str
    subreddits: list[str] = field(default_factory=lambda: ["Karting"])
    scan_interval: int = 300
    state_path: str = "kip-bot-state.json"

    @classmethod
    def from_env(cls) -> Config:
        load_dotenv()
        return cls(
            reddit_client_id=os.environ["REDDIT_CLIENT_ID"],
            reddit_client_secret=os.environ["REDDIT_CLIENT_SECRET"],
            reddit_username=os.environ["REDDIT_USERNAME"],
            reddit_password=os.environ["REDDIT_PASSWORD"],
            reddit_user_agent=os.getenv("REDDIT_USER_AGENT", "kartinsights-bot/0.1"),
            kartinsights_api_key=os.environ["KARTINSIGHTS_API_KEY"],
            subreddits=[
                s.strip()
                for s in os.getenv("SUBREDDITS", "Karting").split(",")
                if s.strip()
            ],
            scan_interval=int(os.getenv("SCAN_INTERVAL", "300")),
            state_path=os.getenv("STATE_PATH", "kip-bot-state.json"),
        )
