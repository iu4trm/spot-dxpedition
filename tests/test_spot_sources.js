// Tests for the dual spot source (HamQTH + DX Summit) in index.html.
// Run: node tests/test_spot_sources.js
// Extracts the pure spot-source helpers from index.html and exercises
// them with fixtures shaped like the real feeds (verified 24 Dec 2026).
"use strict";
const fs = require("fs");
const path = require("path");
const assert = require("assert");

const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const start = html.indexOf("// ---- Spot sources:");
const end = html.indexOf("function fetchSpots(manual)");
assert(start > 0 && end > start, "spot-source helpers not found in index.html");
const helpers = html.slice(start, end);

// Stubs for the two page functions the helpers depend on.
const stubs = `
  function displayCall(raw) { return String(raw || "").toUpperCase().trim(); }
  function resolveCallsign(raw) {
    var call = displayCall(raw);
    if (/^(I|IK|IT|IU)/.test(call)) return { country: "Italy", cq: 15, utc: 1, continent: "EU" };
    if (/^SP|^SQ/.test(call)) return { country: "Poland", cq: 15, utc: 1, continent: "EU" };
    if (/^(K|N|W)/.test(call)) return { country: "United States", cq: 5, utc: -5, continent: "NA" };
    if (/^VK/.test(call)) return { country: "Australia", cq: 29, utc: 10, continent: "OC" };
    return null;
  }
`;
const api = new Function(
  stubs + helpers +
  "; return { matchExpeditionCall, cleanSpotterCall, bandFromFreqKhz," +
  " parseHamQthSpots, parseDxSummitSpots, mergeSpotSources, combineSpotSources };"
)();

const entityByCall = { "A33AA": "Tonga", "HR5/F2JD": "Honduras", "JD1BMH": "Ogasawara" };
const cutoff = Date.parse("2026-12-24T06:00:00Z");
let passed = 0;
function check(name, fn) { fn(); passed++; console.log("ok - " + name); }

// --- DX Summit parsing (fixture shaped like the real feed) ---
const dxSummitPayload = [
  { info: "TNX FT8", dx_country: "Tonga", de_latitude: 33.12, de_longitude: 82.2,
    de_call: "KR4FK-@", frequency: 7074.0, time: "2026-12-24T12:44:23",
    dx_call: "A33AA", dx_latitude: -21.1, dx_longitude: 175.2, id: 1 },
  { info: "FT8", dx_country: "Tonga", de_latitude: 37.5, de_longitude: -14.0,
    de_call: "IT9ZIR-@", frequency: 7074.0, time: "2026-12-24T12:40:00",
    dx_call: "A33AA/P", dx_latitude: -21.1, dx_longitude: 175.2, id: 2 },
  { info: null, dx_country: "Costa Rica", de_latitude: 39.78, de_longitude: -21.78,
    de_call: "SWL@-@", frequency: 14.0, time: "2026-12-24T12:41:24",
    dx_call: "TEST", dx_latitude: 10, dx_longitude: 84, id: 3 },
  { info: "599", dx_country: "Honduras", de_latitude: 54.17, de_longitude: -19.42,
    de_call: "SQ4INW-@", frequency: 14025.0, time: "2026-12-24T12:30:00",
    dx_call: "HR5/F2JD", dx_latitude: 15.5, dx_longitude: 86.5, id: 4 },
  { info: "599", dx_country: "Honduras", de_latitude: 54.17, de_longitude: -19.42,
    de_call: "SQ4INW-@", frequency: 14025.0, time: "2026-12-24T12:31:00",
    dx_call: "F2JD", dx_latitude: 15.5, dx_longitude: 86.5, id: 5 },
  { info: "old", dx_country: "Tonga", de_latitude: 33.12, de_longitude: 82.2,
    de_call: "KR4FK-@", frequency: 7074.0, time: "2026-12-24T05:00:00",
    dx_call: "A33AA", dx_latitude: -21.1, dx_longitude: 175.2, id: 6 }
];
const dxSpots = api.parseDxSummitSpots(dxSummitPayload, entityByCall, cutoff);

check("DX Summit: only monitored, fresh, sane spots survive", () => {
  assert.strictEqual(dxSpots.length, 3); // TEST, bare F2JD and the old spot dropped
  assert.deepStrictEqual(dxSpots.map(s => s.dxcall), ["A33AA", "A33AA", "HR5/F2JD"]);
});
check("DX Summit: -@ stripped, spotter resolved, band derived, time is UTC", () => {
  const it = dxSpots[1];
  assert.strictEqual(it.spotter, "IT9ZIR");
  assert.strictEqual(it.info.country, "Italy");
  assert.strictEqual(it.band, "40M");
  assert.strictEqual(it.time, "2026-12-24T12:40:00.000Z");
  assert.deepStrictEqual(it.sources, ["DX Summit"]);
});
check("DX Summit: west-positive longitudes negated", () => {
  assert.strictEqual(dxSpots[0].spotterLon, -82.2);  // KR4FK, Georgia USA
  assert.strictEqual(dxSpots[1].spotterLon, 14.0);   // IT9ZIR, Sicily
  assert.strictEqual(dxSpots[2].spotterLon, 19.42);  // SQ4INW, Poland
});
check("DX Summit: invalid payload -> null (source failed)", () => {
  assert.strictEqual(api.parseDxSummitSpots({ nope: 1 }, entityByCall, cutoff), null);
  assert.strictEqual(api.parseHamQthSpots(null, entityByCall, cutoff), null);
});

// --- HamQTH parsing + cross-source deduplication ---
const hamqthPayload = { spots: [
  { spotter: "IT9ZIR", dxcall: "A33AA", freq: 7074.0, band: "40M", mode: "DIGI",
    comment: "FT8 -12", time: "2026-12-24T12:41:00Z" },
  { spotter: "K1LEC", dxcall: "A33AA", freq: 7074.0, band: "40M", mode: "DIGI",
    comment: "", time: "2026-12-24T12:05:00Z" }
]};
const hamSpots = api.parseHamQthSpots(hamqthPayload, entityByCall, cutoff);
check("HamQTH: parsing keeps mode/comment/sources", () => {
  assert.strictEqual(hamSpots.length, 2);
  assert.strictEqual(hamSpots[0].mode, "DIGI");
  assert.deepStrictEqual(hamSpots[0].sources, ["HamQTH"]);
});

const merged = api.mergeSpotSources(hamSpots, dxSpots);
check("merge: equivalent IT9ZIR report deduplicated, HamQTH record kept", () => {
  const it = merged.filter(s => s.spotter === "IT9ZIR");
  assert.strictEqual(it.length, 1);
  assert.strictEqual(it[0].comment, "FT8 -12");
  assert.deepStrictEqual(it[0].sources, ["HamQTH", "DX Summit"]);
  assert.strictEqual(merged.length, 4); // 2 HamQTH + KR4FK + SQ4INW
});
check("merge: newest first", () => {
  for (let i = 1; i < merged.length; i++) assert(merged[i - 1].time >= merged[i].time);
});

// --- Fallback combinations ---
check("fallback: HamQTH down, DX Summit up -> reduced data, still works", () => {
  const combined = api.combineSpotSources(null, dxSpots);
  assert.strictEqual(combined.spots.length, 3);
  assert.deepStrictEqual(combined.sources, { hamqth: false, dxsummit: true });
});
check("fallback: DX Summit down, HamQTH up -> normal service", () => {
  const combined = api.combineSpotSources(hamSpots, null);
  assert.strictEqual(combined.spots.length, 2);
  assert.deepStrictEqual(combined.sources, { hamqth: true, dxsummit: false });
});
check("fallback: both down -> null (error box)", () => {
  assert.strictEqual(api.combineSpotSources(null, null), null);
});
check("empty-but-healthy source is not a failure", () => {
  const combined = api.combineSpotSources([], []);
  assert.deepStrictEqual(combined.sources, { hamqth: true, dxsummit: true });
  assert.strictEqual(combined.spots.length, 0);
});

console.log("\n" + passed + " checks passed");
