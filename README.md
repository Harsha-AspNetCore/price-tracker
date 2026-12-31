# Price Drop Tracker

A Python script that checks the prices of the Mystery books on [Books to Scrape](https://books.toscrape.com/), a practice store made for web scraping, keeps every price in a SQLite database, and emails an alert when a book on your watchlist gets cheaper.

## Setup

1. Install [uv](https://docs.astral.sh/uv/) and [Mailpit](https://mailpit.axllent.org/).
2. In this folder, run `uv sync`.
3. Copy `.env.example` to `.env`, and set your email settings in it.
4. List the books you want to watch in `watchlist.csv`, with a target price for each.

## Run

Start Mailpit, then run:

```
uv run main.py
```

An alert arrives in Mailpit's inbox at http://localhost:8025 when a watched book reaches its target, or drops 10% or more since the last check. Each price alerts only once. Every run is written to `tracker.log`.

## Schedule

A Windows Task Scheduler task runs `uv run main.py` every day at 8:00 AM, with this folder as its Start in folder. The exit code says how the run went: 0 for a good run, 1 when the check failed, and 2 when another run was still going.

## Scraping rules

The tracker reads `robots.txt` first, names itself in its User-Agent, waits two seconds between pages, and reads only public prices.
