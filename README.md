# Freebie Notifier

A small Python service that watches for free PC game giveaways, free in-game loot/cosmetics,
and PUBG: Battlegrounds news, and pushes new items to my phone via [ntfy](https://ntfy.sh).

## Sources
- **GamerPower API** – free games and loot (skins, cosmetics, DLC)
- **Steam News API** – PUBG: Battlegrounds announcements and events

## How it works
1. Each source is a small function returning items in a common format (id, title, message, url).
2. Already-seen items are tracked in SQLite, so only new items trigger a notification.
3. Notifications are sent through ntfy's JSON API.
4. GitHub Actions runs the script every 30 minutes; `seen.db` persists between runs via the Actions cache.

The first run marks everything currently available as seen, so the phone is not flooded.

## Run locally
```bash
pip install -r requirements.txt
export NTFY_TOPIC=your-hard-to-guess-topic   # PowerShell: $env:NTFY_TOPIC="..."
python freebie_notifier.py
```

## Deploy on GitHub Actions
Add a repository secret named `NTFY_TOPIC` (Settings → Secrets and variables → Actions),
then the workflow in `.github/workflows/notify.yml` takes care of the rest.

## Adding a source
Write a function that returns a list of `{id, title, message, url, tag}` dicts and
register it in `SOURCES` in `freebie_notifier.py`.
