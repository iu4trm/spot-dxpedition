#!/usr/bin/env python3
"""Regenerate expeditions.json from the NG3K ADXO calendar plus overrides.

Only expeditions active *today* (UTC) are written: an expedition enters the
list on its start date and leaves it the day after its end date. Nobody has
to edit the list by hand; the GitHub Actions workflow runs this daily.

Sources
-------
1. NG3K "Announced DX Operations" calendar (https://www.ng3k.com/Misc/adxo.html),
   a public HTML table: Start Date | End Date | DXCC Entity | Call | QSL via |
   Reported by | Info.
2. expeditions-overrides.json: a small curated file for known operations that
   NG3K does not list (long Antarctic seasons, some holiday operations...).
   An override is added once, with its start/end dates; entering and leaving
   the public list is still automatic, by date. Overrides win over NG3K rows
   with the same callsign.

Safety
------
If the source is unreachable, unparsable, or the result looks suspicious
(too few parsed rows, empty or oversized active list), the script exits with
an error and does NOT touch the existing expeditions.json.

Standard library only. Coordinates are read from the COUNTRY_COORDS /
ENTITY_COORDS tables embedded in index.html, so they stay in one place.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import urllib.request
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

NG3K_URL = "https://www.ng3k.com/Misc/adxo.html"
ROOT = Path(__file__).resolve().parent.parent

# NG3K entity name -> (display name, coordinate key in index.html tables).
# Names not listed here are used as-is for both display and coordinates.
ENTITY_ALIASES = {
    "Falkland Is": ("Falkland Islands", "Falkland Islands"),
    "St Helena": ("Saint Helena", "Saint Helena"),
    "Canary Is": ("Canary Islands", "Canary Islands"),
    "Marianas": ("Mariana Islands", "Mariana Islands"),
    "Solomon Is": ("Solomon Islands", "Solomon Islands"),
    "Andaman Is": ("Andaman Islands", "Andaman Islands"),
    "Christmas I": ("Christmas Island", "Christmas Island"),
    "South Georgia I": ("South Georgia Island", "South Georgia Island"),
    "St Kitts & Nevis": ("Saint Kitts and Nevis", "Saint Kitts and Nevis"),
    "St Lucia": ("Saint Lucia", "Saint Lucia"),
    "St Pierre & Miquelon": ("St. Pierre & Miquelon", "St. Pierre & Miquelon"),
    "Wallis & Futuna": ("Wallis & Futuna Islands", "Wallis & Futuna Islands"),
    "Peter I": ("Peter I Island", "Peter I Island"),
    "Cocos Keeling": ("Cocos (Keeling) Islands", "Cocos (Keeling) Islands"),
    "South Cook Is": ("South Cook Islands", "Cook Islands"),
    "Lord Howe I": ("Lord Howe Island", "Lord Howe Island"),
    "Cyprus SBA": ("Cyprus SBA", "Cyprus SBA"),
    "Tanzania": ("Tanzania", "Tanzania"),
    "Gambia": ("Gambia", "Gambia"),
    "The Gambia": ("Gambia", "Gambia"),
    "Minami Torishima": ("Minami Torishima", "Minami Torishima"),
    "Ogasawara": ("Ogasawara", "Ogasawara"),
}

# Extra coordinates for entities missing from index.html tables.
EXTRA_COORDS = {
    "Christmas Island": (-10.45, 105.69),
    "Cocos (Keeling) Islands": (-12.16, 96.87),
    "Lord Howe Island": (-31.55, 159.08),
    "Cyprus SBA": (34.6, 32.9),
    "South Shetland Islands": (-62.2, -58.9),
}

CALL_RE = re.compile(r"^[A-Z0-9]{1,3}[0-9][A-Z0-9]*(/[A-Z0-9]+)?$")
AS_CALL_RE = re.compile(r"\bas\s+([A-Za-z0-9]+(?:/[A-Za-z0-9]+)?)")
DATE_RE = re.compile(r"^(\d{4})\s+([A-Za-z]{3})(\d{1,2})$")
MONTHS = {m: i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
     "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}

MIN_PARSED_ROWS = 10
MIN_ACTIVE = 3
MAX_ACTIVE = 80


class UpdateError(Exception):
    pass


# --------------------------------------------------------------------------
# Coordinates from index.html
# --------------------------------------------------------------------------

def load_coords(index_html: Path) -> dict:
    """Parse the "Name|lat,lon;..." tables embedded in index.html."""
    try:
        text = index_html.read_text(encoding="utf-8")
    except OSError as exc:
        raise UpdateError(f"cannot read {index_html}: {exc}") from exc
    coords = {}
    for name, lat, lon in re.findall(
            r'[";]([^"|;]+)\|(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)[;"]', text):
        coords[name.strip()] = (float(lat), float(lon))
    coords.update(EXTRA_COORDS)
    if len(coords) < 100:
        raise UpdateError(
            f"coordinate tables in index.html look broken ({len(coords)} entries)")
    return coords


# --------------------------------------------------------------------------
# NG3K parsing
# --------------------------------------------------------------------------

class TableParser(HTMLParser):
    """Collect table rows as lists of cell texts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def parse_ng3k_date(text: str):
    match = DATE_RE.match(text.strip())
    if not match:
        return None
    year, mon, day = int(match.group(1)), match.group(2), int(match.group(3))
    if mon not in MONTHS:
        return None
    try:
        return date(year, MONTHS[mon], day)
    except ValueError:
        return None


def is_full_callsign(call: str) -> bool:
    """A usable on-air callsign (not a bare prefix like EA8, S79, KH0, FW)."""
    if not CALL_RE.match(call):
        return False
    if "/" in call:
        return True
    # Bare prefixes end with a digit (EA8, S79, KH0, JD1, 4S6) or have no
    # digit at all (FW). Real callsigns end with a suffix letter, even
    # short ones (5X7W, XU7O, C5H).
    return len(call) >= 3 and call[-1].isalpha()


def extract_callsigns(call_cell: str, info: str):
    """Return (callsigns, reason_if_skipped).

    NG3K sometimes lists only a prefix in the Call column (EA8, S79, KH0)
    and the real callsign in the notes ("By M9WHU as EA8/M9WHU ...").
    Operations whose callsign is TBA are skipped: never invent a call.
    """
    call = call_cell.replace("[spots]", "").strip().upper()
    call = call.split()[0] if call else ""
    if is_full_callsign(call):
        return [call], None
    found = []
    for candidate in AS_CALL_RE.findall(info):
        candidate = candidate.upper()
        if candidate == "TBA":
            continue
        if is_full_callsign(candidate) and candidate not in found:
            found.append(candidate)
    if found:
        return found, None
    if "TBA" in info.upper() or call in ("", "TBA"):
        return [], "callsign TBA"
    return [], f"no full callsign (Call column: {call or 'empty'})"


def parse_ng3k(html_text: str):
    """Return (operations, warnings). Each operation is a dict with
    callsign/entity/start/end; date filtering happens later."""
    parser = TableParser()
    parser.feed(html_text)
    operations, warnings = [], []
    parsed_rows = 0
    for row in parser.rows:
        if len(row) < 7:
            continue
        start = parse_ng3k_date(row[0])
        end = parse_ng3k_date(row[1])
        if start is None or end is None:
            continue  # header, month separators, contest banners
        parsed_rows += 1
        entity_raw, call_cell, info = row[2].strip(), row[3], row[6]
        callsigns, reason = extract_callsigns(call_cell, info)
        if not callsigns:
            warnings.append(f"skip {entity_raw} {start}..{end}: {reason}")
            continue
        for callsign in callsigns:
            operations.append({
                "callsign": callsign,
                "entity_raw": entity_raw,
                "info": info,
                "start": start,
                "end": end,
                "source": "NG3K",
            })
    if parsed_rows < MIN_PARSED_ROWS:
        raise UpdateError(
            f"NG3K page parsed only {parsed_rows} dated rows "
            f"(expected >= {MIN_PARSED_ROWS}); refusing to update")
    return operations, warnings


def fetch_ng3k(url: str = NG3K_URL) -> str:
    request = urllib.request.Request(
        url, headers={"User-Agent": "spot-dxpedition-list-updater/1.0 "
                                   "(+https://spot-dxpedition.netlify.app/)"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return response.read().decode(charset, errors="replace")
    except Exception as exc:  # network, HTTP, TLS...
        raise UpdateError(f"cannot download NG3K calendar: {exc}") from exc


# --------------------------------------------------------------------------
# Overrides
# --------------------------------------------------------------------------

def load_overrides(path: Path):
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UpdateError(f"cannot read overrides {path}: {exc}") from exc
    rows = payload.get("expeditions") if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise UpdateError("overrides file must contain an 'expeditions' list")
    operations = []
    for row in rows:
        try:
            operations.append({
                "callsign": str(row["callsign"]).upper().strip(),
                "entity": str(row["entity"]).strip(),
                "start": date.fromisoformat(row["startDate"]),
                "end": date.fromisoformat(row["endDate"]),
                "lat": float(row["lat"]),
                "lon": float(row["lon"]),
                "source": "override",
            })
        except (KeyError, TypeError, ValueError) as exc:
            raise UpdateError(f"invalid override entry {row!r}: {exc}") from exc
    return operations


# --------------------------------------------------------------------------
# Build the active list
# --------------------------------------------------------------------------

def resolve_entity(op, coords):
    """Display name + coordinates for an NG3K operation, or (None, reason)."""
    raw = op["entity_raw"]
    display, key = ENTITY_ALIASES.get(raw, (raw, raw))
    # Zanzibar operations are listed by NG3K under Tanzania.
    if raw == "Tanzania" and "zanzibar" in op.get("info", "").lower():
        display, key = "Tanzania (Zanzibar)", "Zanzibar"
    if key not in coords:
        return None, f"no coordinates for entity {raw!r}"
    lat, lon = coords[key]
    return {"entity": display, "lat": lat, "lon": lon}, None


def build_active(operations, overrides, coords, today: date):
    warnings = []
    by_callsign = {}
    # NG3K first, overrides second so curated entries win on duplicates.
    for op in operations:
        if not (op["start"] <= today <= op["end"]):
            continue
        resolved, reason = resolve_entity(op, coords)
        if resolved is None:
            warnings.append(f"skip {op['callsign']}: {reason}")
            continue
        entry = {"callsign": op["callsign"], "entity": resolved["entity"],
                 "endDate": op["end"].isoformat(),
                 "lat": resolved["lat"], "lon": resolved["lon"]}
        previous = by_callsign.get(op["callsign"])
        if previous is None or entry["endDate"] > previous["endDate"]:
            by_callsign[op["callsign"]] = entry
    for op in overrides:
        if not (op["start"] <= today <= op["end"]):
            continue
        by_callsign[op["callsign"]] = {
            "callsign": op["callsign"], "entity": op["entity"],
            "endDate": op["end"].isoformat(), "lat": op["lat"], "lon": op["lon"],
        }
    active = sorted(by_callsign.values(),
                    key=lambda e: (e["endDate"], e["callsign"]))
    return active, warnings


def validate(active, today: date):
    if not (MIN_ACTIVE <= len(active) <= MAX_ACTIVE):
        raise UpdateError(
            f"active list has {len(active)} entries "
            f"(expected {MIN_ACTIVE}..{MAX_ACTIVE}); refusing to update")
    seen = set()
    for entry in active:
        call = entry["callsign"]
        if call in seen:
            raise UpdateError(f"duplicate callsign {call}")
        seen.add(call)
        if not is_full_callsign(call):
            raise UpdateError(f"invalid callsign {call!r}")
        if not entry["entity"] or len(entry["entity"]) > 80:
            raise UpdateError(f"invalid entity for {call}")
        end = date.fromisoformat(entry["endDate"])  # raises if malformed
        if end < today:
            raise UpdateError(f"{call} already ended on {end}")
        for value, limit in ((entry["lat"], 90), (entry["lon"], 180)):
            if not math.isfinite(value) or abs(value) > limit:
                raise UpdateError(f"invalid coordinates for {call}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--date", help="treat this YYYY-MM-DD as today (UTC)")
    ap.add_argument("--input-html", help="read NG3K HTML from this file "
                                         "instead of downloading it")
    ap.add_argument("--overrides", default=str(ROOT / "expeditions-overrides.json"))
    ap.add_argument("--output", default=str(ROOT / "expeditions.json"))
    ap.add_argument("--index", default=str(ROOT / "index.html"))
    ap.add_argument("--dry-run", action="store_true",
                    help="print the result, write nothing")
    args = ap.parse_args(argv)

    today = (date.fromisoformat(args.date) if args.date
             else datetime.now(timezone.utc).date())
    try:
        html_text = (Path(args.input_html).read_text(encoding="utf-8",
                                                     errors="replace")
                     if args.input_html else fetch_ng3k())
        operations, warnings = parse_ng3k(html_text)
        overrides = load_overrides(Path(args.overrides))
        coords = load_coords(Path(args.index))
        active, build_warnings = build_active(operations, overrides,
                                              coords, today)
        warnings += build_warnings
        validate(active, today)
    except UpdateError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("expeditions.json left unchanged", file=sys.stderr)
        return 1

    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    payload = {"updated": today.isoformat(), "expeditions": active}
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.dry_run:
        print(text, end="")
    else:
        output = Path(args.output)
        tmp = output.with_suffix(".json.tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(output)
    print(f"{today}: {len(active)} active expeditions: "
          + ", ".join(e["callsign"] for e in active), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
