# Changelog

## 2026-12-25

- **Language selector EN/IT** at the top of the page, English by default, choice saved in localStorage; Italian translation of the main and dynamic interface strings (callsigns, entity names and spot comments unchanged; What's new entries stay in English). Donation button moved from the footer to the top, next to the language selector.

- **Wanted stations** (prepared locally, not yet deployed): the Rare stations section gains a third threshold, Wanted, for stations beyond the Most Wanted top 150, built only from the general HamQTH (latest ~200) and DX Summit (latest ~50) spots already loaded — no new source, no personal missing-entity list, no QRZ import. Monitored DXpeditions and top-150 entities are excluded; the same spotter selector applies, newest first, capped at 50 rows. Continent, band and mode filters for this section only, All by default, each collapsed to a single button that expands its values and collapses again on choice, with Reset; choices saved only in the browser (localStorage). Honest limit, stated on the page: the Wanted band sees recent activity in the latest spot lists, not every station of the last 6 hours.


## 2026-12-24

- Optional Ko-fi donation button (prepared locally, not yet deployed): a discreet "Buy me a coffee" pill link in the footer, pointing to https://ko-fi.com/iu4trm (€3 a coffee). Plain link only — no Ko-fi script/widget, no tracker — so the page stays light; the site remains free for everyone, no ads.
- Two spot sources instead of one (prepared locally, not yet deployed): DXpedition spots are now fetched in parallel from HamQTH (primary, per-callsign, last 6 hours) and the DX Summit API (latest ~50 spots worldwide, about the last hour). Equivalent reports — same expedition, same spotter, frequency within 1.5 kHz, within 5 minutes — are merged into one row keeping the richer HamQTH record; spots only DX Summit reported are tagged "via DX Summit". DX Summit spotter callsigns are cleaned of the trailing "-@" marker and resolved through the same prefix table as HamQTH spotters, so the four spotter filters behave identically for both sources (unknown spotter prefix = matches no filter, never claimed as nearby). DX Summit longitudes are west-positive and are negated on import (verified against real spots: VK2OT −151, KR4FK +82, SQ4INW −19). If HamQTH is unreachable but DX Summit answers, the page keeps working and the status line says the data is reduced; only if both sources fail does the error box appear. No new server, no cost: both feeds are read directly by the visitor's browser.

## 2026-12-23

- Spot DXpedition is now an installable PWA: `manifest.webmanifest`, icons (192/512 + maskable, apple-touch-icon) and a lightweight service worker (`sw.js`) that caches only the static shell with a network-first strategy. Spot data, APIs and `expeditions.json` are never cached, so spots are always live and page updates arrive immediately. A discreet **Install app** button appears in the header only when the browser offers installation (hidden when already installed/standalone); on iPhone/iPad a short hint says Share → Add to Home Screen. Existing home-screen shortcuts keep working.

- Spot lists are now ordered by spot time, newest first, in both the DXpedition section and Rare stations (previously Rare stations were ordered by Most Wanted rank, which meant scrolling past old spots to find fresh ones). The Most Wanted rank, beam heading and distance remain on each rare-station row; Top 100/150 threshold and spotter filters unchanged.

- Expedition list is now fully automatic: a daily GitHub Actions workflow runs `scripts/update_expeditions.py`, which rebuilds `expeditions.json` from the NG3K announced DX operations calendar plus a small curated `expeditions-overrides.json` (operations NG3K does not list, e.g. Antarctic seasons). Only expeditions active today (UTC) are listed: each one enters on its start date and leaves after its end date, with no manual editing and no site redeploy. The previous hand-picked list missed active operations (e.g. EA8/M9WHU Canary Islands, HF0PAS South Shetland) and kept finished/future ones; the list regenerated for 23 Dec 2026 has 17 active expeditions. Callsign-TBA operations are skipped; if the source fails or the result looks suspicious, the previous list is kept.

## 2026-12-22

- Time fixes: daylight saving is now applied to prefix-table UTC offsets (Europe, North America, New Zealand, south-east Australia and Chile rules; other countries keep standard offset), so the Same time zone filter and labels use the offset in force today. Spot local times are shown at the visitor reference instead of the browser time zone. Rare stations within 50 km of the reference show "Same area" without a meaningless beam heading.

- New optional **Rare stations** switch (off by default): stations from the most wanted DXCC entities (Club Log Most Wanted ranking) with a selectable top 100 / top 150 threshold (default top 150, so entities like Uganda and Chad are included), filtered by the same spotter filters. Each station shows its Most Wanted rank, approximate beam heading (degrees and compass point) and distance from the visitor's reference. Data from the public RA3CO cluster API, fetched only when switched on, with a graceful message if unreachable; the source lists at most 6 spotters per station, so filtering uses those listed spotters, as stated on the page. Monitored DXpeditions are not repeated in the rare list.

- Monitored expedition list moved to `expeditions.json` in this repository: the page loads it from GitHub in the visitor's browser, so new DXpeditions can be added by committing that file alone, without redeploying the site. The embedded list remains as a fallback if GitHub is unreachable or the JSON is invalid.
- Launched the Spot DXpedition Facebook page and linked it from the site header, footer and What's new. A short reel will be prepared for each new DXpedition.

All notable changes to Spot DXpedition, newest first.

## 2026-12-21

- Added 5H1RK (Tanzania/Zanzibar, until 6 Jan 2027), JD1BMH (Ogasawara, until 1 Jan 2027) and HR5/F2JD (Honduras, until 15 Mar 2027) to the monitored expeditions, with grayline coordinates. Callsigns with a slash are now matched in full.

## 2026-12-20

- Propagation reliability indicator: for each expedition, how many nearby spotters (matching the active filter) reported it in the last 30 minutes, from weak to strong. One nearby spot is a hint; several nearby spotters within a few minutes confirm the path is really open.
- "What's new" section added to the page, tracking improvements.
- Source code published on GitHub under the MIT licence.
- Fourth spotter filter added: **Same country**, the narrowest of all, before Same CQ zone / Same time zone / Same continent.
- Privacy-friendly visit statistics added to the live site (GoatCounter, no cookies). The snippet is not included in this repository copy.
- Author signature added: by Massimiliano Losini, IU4TRM.
- First public release: enter your callsign and filter DXpedition spots by spotters in your same CQ zone, same time zone or same continent; "On the air now" and last-6-hours spots from HamQTH, live NOAA propagation indices, real-time grayline map, monitored expedition list. Free static hosting on Netlify.
