# Privacy

Europe road trip tolls is a skills package by Samautomation. It has no account, analytics or telemetry.

- `check_order.py`, `french_tolls.py` and `reminders.py` work on your own computer and make no network requests. Plates, confirmations and track files stay there.
- `trip.py` sends only the options you type to the public price service at mcp.vignettenoostenrijk.nl, mcp.vignette-europe.fr or mcp.vignettaonline.it: countries, dates, vehicle type, city. These services are ours, need no login and cannot place an order.
- `trip.py sticker --dutch-plate` sends a Dutch number plate to that service, which looks it up at the Dutch vehicle authority RDW. The skill tells the agent to ask you first. Fuel type and Euro class do the same job without a plate.

Your AI host (for example Claude or ChatGPT) processes your conversation and uploads under its own privacy policy.

Support: https://github.com/smrht/europe-road-trip-tolls-skill/issues. Do not post a plate or an order number in a public issue.

Updated 22 December 2026.
