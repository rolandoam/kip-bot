# KartInsights Reddit Bot

A Reddit bot that monitors r/Karting (and other karting-related subreddits) for posts where users ask for driving advice or mention lap analysis, then triggers an analysis via the [KartInsights Pro](https://kartinsightspro.app) API and replies with a link to the results.

## How It Works

1. **Scan** — Continuously monitors configured subreddits for new posts/comments matching keywords (e.g., "how to improve", "lap time", "racing line", "telemetry").
2. **Analyze** — When a relevant post is found, sends a request to `https://kartinsightspro.app/api/reddit` with the post context.
3. **Reply** — Posts a comment with a link to the generated analysis.

## Setup

### Prerequisites

- Python 3.11+
- A Reddit account and [Reddit API credentials](https://www.reddit.com/prefs/apps) (script-type app)
- Access to the KartInsights Pro API

### Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

| Variable | Description |
|---|---|
| `REDDIT_CLIENT_ID` | Reddit app client ID |
| `REDDIT_CLIENT_SECRET` | Reddit app client secret |
| `REDDIT_USERNAME` | Bot's Reddit username |
| `REDDIT_PASSWORD` | Bot's Reddit password |
| `REDDIT_USER_AGENT` | User-agent string (e.g., `kartinsights-bot/0.1`) |
| `KARTINSIGHTS_API_KEY` | API key for KartInsights Pro |
| `SUBREDDITS` | Comma-separated list of subreddits to monitor (default: `Karting`) |
| `SCAN_INTERVAL` | Seconds between scans (default: `300`) |

### Running

```bash
python -m kartinsightsbot
```

## Project Structure

```
kartinsightsbot/
├── __init__.py
├── __main__.py          # Entry point
├── bot.py               # Main bot loop
├── scanner.py           # Reddit scanning logic
├── analyzer.py          # KartInsights API client
├── replier.py           # Reddit comment posting
└── config.py            # Configuration loading
```

## License

BSD 3-Clause License — see [LICENSE](LICENSE).
