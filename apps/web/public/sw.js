// Cache only the public shell icon. Authenticated API responses never enter CacheStorage.
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",event=>event.waitUntil(self.clients.claim()));
self.addEventListener("fetch",event=>{if(new URL(event.request.url).pathname==="/icon.svg")event.respondWith(caches.open("h2t-public-v1").then(async cache=>{const cached=await cache.match(event.request);if(cached)return cached;const response=await fetch(event.request);await cache.put(event.request,response.clone());return response;}));});
