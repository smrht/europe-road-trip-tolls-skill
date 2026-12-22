# Europe road trip tolls

A free skill for Claude, ChatGPT, Codex and other AI agents. Tell it where you are driving and it works out the vignettes, tunnel tolls and stickers, then checks your order before you pay.

- **The whole trip.** Vignettes for Austria, Switzerland, Slovenia, Hungary, Czechia, Slovakia, Romania, Bulgaria and Belgium with the cheapest mix of durations, plus Austrian section tolls. Current prices, no key needed.
- **Before you pay.** It compares the plate on the order with your registration document, letter by letter. An O instead of a 0 makes a vignette worthless. It also checks country, class and whether every driving day is covered.
- **French motorways without toll booths.** Which gantries you pass, who to pay and the 72 hour deadline. Give it a GPX file or your Google Maps Timeline; it is read on your own computer.
- **Emission zones.** Which Crit'Air class or German sticker your car gets and whether you may enter a city on a date.
- **Reminders** as a calendar file.

It never orders or pays without your yes.

## Install

**Claude Code**

```sh
git clone https://github.com/smrht/europe-road-trip-tolls-skill
cp -r europe-road-trip-tolls-skill/skills/europe-road-trip-tolls ~/.claude/skills/
```

**Codex**: the same, into `~/.agents/skills/`.

**Claude or ChatGPT in the browser**: download `europe-road-trip-tolls.zip` from the [latest release](https://github.com/smrht/europe-road-trip-tolls-skill/releases/latest) and add it as a skill in the settings. No skills in your plan? Attach the zip to a chat and write: *unpack this, read SKILL.md and follow it*. If the chat cannot reach the internet, it still knows the rules per country and checks orders, but it has no prices.

## Try it

- We drive from Utrecht to Croatia on 10 July and back on 24 July, with a caravan. What do we need?
- Here is my registration document and the order confirmation. Is this right?
- I drove from Amsterdam to Caen yesterday. Do I still have to pay toll?
- Wir fahren mit dem Wohnmobil über Österreich nach Slowenien. Welche Vignetten brauchen wir?

## Use the scripts without AI

```sh
cd skills/europe-road-trip-tolls/scripts
python3 trip.py plan DE,AT,SI,HR --start 2027-07-10 --end 2027-07-24 --toll tauern,karawanken
python3 check_order.py --registration AB120C --order AB12OC
python3 french_tolls.py trip Amsterdam Caen --when "2027-07-10 14:00"
python3 french_tolls.py track drive.gpx
```

Python 3.9 or later, nothing to install.

## Who makes this

Samautomation runs [vignettenoostenrijk.nl](https://vignettenoostenrijk.nl/), an independent application service for vignettes and stickers. We are not a government or road operator. The prices are ours and include a service fee; buying from the road operator yourself costs the tariff only. The skill says so and leaves the choice to you.

## What it does not know

Vehicles over 3.5 t, buses, toll at French, Italian, Spanish or Croatian booths, and countries that are not in [the list](skills/europe-road-trip-tolls/references/countries.md). It names them instead of skipping them. French gantries are those of 7 November 2026.

## Tests

```sh
python3 -m unittest discover tests
```

MIT license. The gantry list has its own sources, see [NOTICE.md](NOTICE.md). Privacy: [PRIVACY.md](PRIVACY.md).
