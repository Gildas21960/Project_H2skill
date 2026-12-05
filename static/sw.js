// Minimal service worker: makes the app installable and keeps the page
// shell available offline. API calls always go to the network.
const CACHE = "scamshield-v4";
const SHELL = ["/", "/static/styles.css?v=4", "/static/app.js?v=4", "/manifest.webmanifest", "/static/icons/icon-192.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
  );
  self.clients.claim();
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.pathname.startsWith("/api/")) return;
  // Network first (always fresh after a deploy), cache as fallback when offline.
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(url.pathname === "/" ? "/" : e.request, copy));
        return res;
      })
      .catch(() => caches.match(url.pathname === "/" ? "/" : e.request))
  );
});
