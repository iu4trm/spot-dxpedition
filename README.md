# Spot DXpedition

A free web page that helps amateur radio operators see whether propagation to an active DXpedition is open from their own QTH.

**Live page:** https://spot-dxpedition.netlify.app/

by Massimiliano Losini, IU4TRM

## The idea

A DX cluster spot tells you a DXpedition is on the air, but not whether you can work it from where you are. If a station near you just worked the expedition, propagation from your area is open on that band and mode: you can go straight there with confidence.

## Features

- Enter your own callsign: country, CQ zone, time zone and continent are derived from the prefix (full European prefix table plus major countries worldwide; approximate for large countries spanning several zones or time zones).
- Four spotter filters, from narrowest to widest: **Same country**, **Same CQ zone**, **Same time zone** (default), **Same continent**, each with a spot count. Spotters from your own country are highlighted.
- "On the air now" and spots from the last 6 hours for the tracked active DXpeditions, from the public HamQTH cluster feed, fetched by the visitor's browser and refreshed every minute. Times in UTC with local time below.
- **Rare stations** (optional, off by default): stations from the most wanted DXCC entities (Club Log Most Wanted ranking, top 100 or top 150 threshold), filtered by the same spotter filters, each with its Most Wanted rank, approximate beam heading and distance from your reference. Data from the public [RA3CO cluster API](https://www.ra3co.com/dx/api/), loaded only when switched on; the source lists at most 6 spotters per station, so filtering uses those listed spotters.
- **Propagation now**: solar flux, Kp, A index and solar wind from NOAA SWPC, with a qualitative per-band outlook.
- **Grayline map**: real-time day/night terminator computed in the browser, your reference location, approximate DXpedition locations, sunrise/sunset UTC.
- No account, no tracking: your callsign stays in the page and is never transmitted.

## Running it

Open `index.html` in a browser, or drop it on any static host. Spots and propagation indices are fetched client-side from HamQTH and NOAA (rare-station spots, only if enabled, from the RA3CO cluster API), so hosting costs nothing regardless of visitor count.

## Updating the expedition list (no redeploy)

The monitored DXpeditions live in [`expeditions.json`](expeditions.json) in this repository. The live page loads that file from GitHub
(`https://raw.githubusercontent.com/iu4trm/spot-dxpedition/main/expeditions.json`)
in the visitor's browser, so adding or removing an expedition only means
editing and committing `expeditions.json` here — the site itself does not
need to be redeployed.

Each entry needs `callsign`, `entity`, `endDate` (`YYYY-MM-DD`), and
approximate `lat`/`lon` for the grayline map. Expired expeditions are marked
finished and excluded from spot requests automatically. If GitHub is
unreachable or the JSON is invalid, the page falls back to a copy of the list
embedded in `index.html`.

## License

MIT. Free to use, copy and improve. 73 de IU4TRM.


Follow the project on Facebook: https://www.facebook.com/profile.php?id=61597742887927
