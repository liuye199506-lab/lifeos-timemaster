/**
 * LifeOS Timemaster V0 — Service Worker
 * 缓存策略：Cache-First（优先从缓存加载，离线可用）
 * 首次访问缓存所有静态资源后，断网/飞行模式下也能完整运行
 */
const CACHE_NAME = 'lifeos-timemaster-v0-20260508';

// 需要预缓存的核心资源
const PRE_CACHE = [
  './',
  './index.html',
  './lifeos-timemaster.html'
];

/* ========== install：预缓存核心资源 ========== */
self.addEventListener('install', event => {
  console.log('[SW] 正在安装…');
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      console.log('[SW] 预缓存资源:', PRE_CACHE);
      return cache.addAll(PRE_CACHE).catch(err => {
        // 个别资源失败不阻塞安装
        console.warn('[SW] 预缓存部分失败:', err);
      });
    }).then(() => self.skipWaiting())
  );
});

/* ========== activate：清理旧版本缓存 ========== */
self.addEventListener('activate', event => {
  console.log('[SW] 已激活');
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(
        keys.filter(key => key !== CACHE_NAME).map(key => {
          console.log('[SW] 删除旧缓存:', key);
          return caches.delete(key);
        })
      )
    ).then(() => self.clients.claim())
  );
});

/* ========== fetch：Cache-First 策略 ========== */
self.addEventListener('fetch', event => {
  // 跳过非 GET 请求和 chrome-extension 等非 http(s) 请求
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  if (!url.protocol.startsWith('http')) return;

  event.respondWith(
    caches.match(event.request).then(cached => {
      if (cached) {
        // 缓存命中，后台更新（Stale-While-Revalidate 思想）
        fetch(event.request).then(response => {
          if (response.ok) {
            caches.open(CACHE_NAME).then(cache =>
              cache.put(event.request, response)
            );
          }
        }).catch(() => {});
        return cached;
      }
      // 缓存未命中，尝试网络
      return fetch(event.request).then(response => {
        if (!response.ok) return response;
        const clone = response.clone();
        caches.open(CACHE_NAME).then(cache =>
          cache.put(event.request, clone)
        );
        return response;
      }).catch(() => {
        // 网络也失败时，返回一个简单的离线提示（仅对页面请求）
        if (event.request.headers.get('Accept')?.includes('text/html')) {
          return new Response(
            '<html><body style="background:#0f0f23;color:#e0e0e0;display:flex;align-items:center;justify-content:center;height:100vh;font-family:sans-serif"><div style="text-align:center"><h1>🧭</h1><p>LifeOS Timemaster 离线可用</p><p style="color:#a0a0b0">请先在有网络时访问一次以缓存应用</p></div></body></html>',
            { headers: { 'Content-Type': 'text/html' } }
          );
        }
        return new Response('', { status: 408 });
      });
    })
  );
});
