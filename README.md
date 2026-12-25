# Spot DXpedition

A free web page that helps amateur radio operators see whether propagation to an active DXpedition is open from their own QTH.

**Live page:** https://spot-dxpedition.netlify.app/

by Massimiliano Losini, IU4TRM

## The idea

A DX cluster spot tells you a DXpedition is on the air, but not whether you can work it from where you are. If a station near you just worked the expedition, propagation from your area is open on that band and mode: you can go straight there with confidence.

## Features

- Enter your own callsign: country, CQ zone, time zone and continent are derived from the prefix (full European prefix table plus major countries worldwide; approximate for large countries spanning several zones or time zones).
- Four spotter filters, from narrowest to widest: **Same country**, **Same CQ zone**, **Same time zone** (default), **Same continent**, each with a spot count. Spotters from your own country are highlighted.
- "On the air now" and spots from the last 6 hours for the tracked active DXpeditions, from two public spot sources fetched by the visitor's browser and refreshed every minute, ordered newest spot first. Times in UTC with local time below.
  - **HamQTH** (primary): queried per expedition callsign, covers the last 6 hours.
  - **DX Summit** (second source): latest ~50 spots worldwide (about the last hour). It confirms and fills gaps; equivalent spots from the two sources are merged, keeping the richer HamQTH record. If HamQTH is unreachable, the page keeps working on DX Summit alone and labels the data as reduced; spots only DX Summit reported are tagged "via DX Summit".
- **Rare / Wanted stations** (optional, off by default): stations from the most wanted DXCC entities (Club Log Most Wanted ranking, top 100 or top 150 threshold), plus a wider **Wanted** band beyond the top 150 built only from the general HamQTH and DX Summit spots already loaded (no extra source, no personal list). Filtered by the same spotter filters, ordered newest spot first, each with its Most Wanted rank (or Wanted badge), approximate beam heading and distance from your reference. Continent, band and mode filters apply to this section only, All by default, each collapsed to one button until tapped; choices are saved only in your browser. Rare data from the public [RA3CO cluster API](https://www.ra3co.com/dx/api/), loaded only when switched on; the source lists at most 6 spotters per station, so filtering uses those listed spotters. The Wanted band sees only the latest general spots (HamQTH ~200, DX Summit ~50), so it shows recent activity, not a full 6-hour census.
- **Propagation now**: solar flux, Kp, A index and solar wind from NOAA SWPC, with a qualitative per-band outlook.
- **Grayline map**: real-time day/night terminator computed in the browser, your reference location, approximate DXpedition locations, sunrise/sunset UTC.
- No account, no tracking: your callsign stays in the page and is never transmitted.
- **Language EN/IT** selector at the top, English by default; Italian translates the interface (callsigns, entity names and spot comments stay as reported), choice saved only in your browser.
- Free for everyone, no ads. If it helps your DX, there is a discreet [Buy me a coffee](https://ko-fi.com/iu4trm) button at the top next to the language selector (a plain link, no external widget or tracker).

## Install as an app (PWA)

Spot DXpedition is an installable progressive web app: same page, own icon,
full screen without the browser bar, no app store and no cost.

- **Android / Chrome:** open the live page and tap **Install app** at the top
  (or the browser menu → Install app / Add to Home screen).
- **iPhone / iPad (Safari):** tap Share → **Add to Home Screen**.

The service worker caches only the static shell (page, manifest, icons);
spot data and the expedition list are always fetched live, never cached, so
you never see stale spots. An old home-screen shortcut keeps working too.

## Running it

Open `index.html` in a browser, or drop it on any static host. Spots and propagation indices are fetched client-side from HamQTH, DX Summit and NOAA (rare-station spots, only if enabled, from the RA3CO cluster API), so hosting costs nothing regardless of visitor count.

## Updating the expedition list (automatic, no redeploy)

The monitored DXpeditions live in [`expeditions.json`](expeditions.json) in
this repository. The live page loads that file from GitHub
(`https://raw.githubusercontent.com/iu4trm/spot-dxpedition/main/expeditions.json`)
in the visitor's browser, so the list updates without redeploying the site.

Nobody edits that list by hand. A GitHub Actions workflow
([`.github/workflows/update-expeditions.yml`](.github/workflows/update-expeditions.yml))
runs [`scripts/update_expeditions.py`](scripts/update_expeditions.py) every
day at 00:20 UTC. The script downloads the public
[NG3K announced DX operations calendar](https://www.ng3k.com/Misc/adxo.html),
merges [`expeditions-overrides.json`](expeditions-overrides.json), and writes
only the expeditions **active today** (UTC): an expedition enters the list on
its start date and leaves it after its end date. The workflow commits only
when the list actually changes. If the calendar is unreachable or the result
looks wrong, the script fails and the previous list stays untouched.

The only manual step left: operations NG3K does not list (for example long
Antarctic seasons) go into `expeditions-overrides.json` once, with
`callsign`, `entity`, `startDate`, `endDate` and approximate `lat`/`lon`.
Entering and leaving the public list is still automatic, by date. Operations
whose callsign is still TBA are skipped until a real callsign is announced.

Each entry in `expeditions.json` has `callsign`, `entity`, `endDate`
(`YYYY-MM-DD`) and approximate `lat`/`lon` for the grayline map. If GitHub is
unreachable or the JSON is invalid, the page falls back to a copy of the list
embedded in `index.html`.

## License

MIT. Free to use, copy and improve. 73 de IU4TRM.


Follow the project on Facebook: https://www.facebook.com/profile.php?id=61597742887927
