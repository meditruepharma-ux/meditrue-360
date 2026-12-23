// Meditrue 360: network-only policy. Never serve stale HTML, trial data, or scripts.
self.addEventListener('install', event => {
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

// Deliberately no fetch handler: every navigation, API request, and data request
// goes directly to the network. This prevents stale cached trial results.
