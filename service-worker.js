"use strict";
const CACHE_NAME = "cfa-pwa-shell-v1";
const APP_SHELL = ["./", "./cfa-icon.svg"];
self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.addAll(APP_SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith("cfa-pwa-") && key !== CACHE_NAME).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  // Do not intercept writes, cross-origin requests, or Google Sheets/API traffic.
  if (request.method !== "GET" || url.origin !== self.location.origin) return;
  // Always prefer live website content; use cached app shell only if offline.
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).then(response => {
      if (response && response.ok) {
        const copy = response.clone();
        caches.open(CACHE_NAME).then(cache => cache.put("./", copy));
      }
      return response;
    }).catch(() => caches.match("./").then(cached => cached || Response.error())));
  }
});
