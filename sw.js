// Նվազագույն service worker (Android-ի «Տեղադրել» առաջարկի համար). ոչինչ չի քեշավորում, որ նոր տարբերակները միշտ գան անմիջապես։
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => { e.respondWith(fetch(e.request)); });
