// WatchForge PWA — Service Worker
// 仅用于满足可安装性判定（Chrome / Edge / Android），不缓存业务数据。
const VERSION = 'watchforge-v1';

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  // 全部直通，保留网页原生交互与表单提交
  if (event.request.method !== 'GET') return;
  event.respondWith(fetch(event.request));
});
