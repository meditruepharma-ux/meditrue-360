// Meditrue 360 service-worker release: 20261230-production-v1
// Network-only policy: never serve stale HTML, trial data, or scripts.
self.addEventListener('install', event => { self.skipWaiting(); });
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
// Deliberately no fetch handler: every navigation, API request, and data request goes directly to the network.
