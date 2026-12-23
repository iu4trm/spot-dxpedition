// Spot DXpedition service worker: cache only the static shell.
// Spot data, APIs and expeditions.json are NEVER cached: always network,
// so the page never shows stale spots.
const CACHE = "spot-dxpedition-shell-v1";
const SHELL = ["./", "./index.html", "./manifest.webmanifest",
  "./icons/icon-192.png", "./icons/icon-512.png",
  "./icons/icon-maskable-512.png", "./icons/apple-touch-icon.png",
  "./banner-spot-dxpedition.jpg"];
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => Promise.all(SHELL.map((u) => c.add(u).catch(() => {})))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) =>
    Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return; // APIs: network only
  const path = url.pathname;
  const isShell = path.endsWith("/") || path.endsWith("/index.html") ||
    path.endsWith("manifest.webmanifest") || path.includes("/icons/") ||
    path.endsWith("banner-spot-dxpedition.jpg");
  if (!isShell) return; // expeditions.json and anything else: network only, never cached
  // Network-first so page updates arrive immediately; cache is offline fallback.
  e.respondWith(fetch(e.request).then((res) => {
    const copy = res.clone();
    caches.open(CACHE).then((c) => c.put(e.request, copy));
    return res;
  }).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
