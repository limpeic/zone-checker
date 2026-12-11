// Minimal service worker. Chrome needs one before it offers "Install app".
// It does not cache anything, so the site always shows the latest zones and page.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
