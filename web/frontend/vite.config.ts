import { defineConfig } from 'vite'
import { fileURLToPath, URL } from 'node:url'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  base: '/',
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      scope: '/',
      base: '/',
      filename: 'sw.js',
      // Send cookies with the manifest request, so it still loads behind a
      // login proxy such as Cloudflare Access.
      useCredentials: true,
      manifest: {
        name: 'chatwire',
        short_name: 'chatwire',
        description: 'iMessage bridge web client',
        display: 'standalone',
        start_url: '/',
        scope: '/',
        theme_color: '#bd93f9',
        background_color: '#282a36',
        icons: [
          {
            src: 'icons/icon-192.png',
            sizes: '192x192',
            type: 'image/png',
          },
          {
            src: 'icons/icon-512.png',
            sizes: '512x512',
            type: 'image/png',
          },
          {
            src: 'icons/icon-512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: 'icons/icon-512-maskable.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable',
          },
        ],
      },
      workbox: {
        // Precache all built assets
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        // Shows alerts and opens the chat when one is tapped.
        importScripts: ['push-sw.js'],
        globIgnores: ['**/node_modules/**/*', 'push-sw.js'],
        runtimeCaching: [
          // Message send — NetworkOnly + BackgroundSync so offline sends
          // are queued in IndexedDB and retried when connectivity returns.
          {
            urlPattern: /^\/send$/,
            handler: 'NetworkOnly',
            options: {
              backgroundSync: {
                name: 'chatwire-send-queue',
                options: {
                  maxRetentionTime: 24 * 60, // 24 hours (minutes)
                },
              },
            },
          },
          // API: conversations + messages — NetworkFirst (fresh data when
          // online, cached copy when offline)
          {
            urlPattern: /^\/api\/ui\/(conversations|messages)/,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              expiration: {
                maxEntries: 50,
                maxAgeSeconds: 60 * 60, // 1 hour
              },
              networkTimeoutSeconds: 5,
            },
          },
          // Built JS/CSS/images — CacheFirst (hashed filenames, safe to
          // serve from cache forever)
          {
            urlPattern: /\/assets\/.+\.(js|css|png|svg|woff2)$/,
            handler: 'CacheFirst',
            options: {
              cacheName: 'static-assets',
              expiration: {
                maxEntries: 100,
                maxAgeSeconds: 30 * 24 * 60 * 60, // 30 days
              },
            },
          },
          // Thumbnail attachments (size=small or size=thumb) — CacheFirst.
          // These are deterministic resized JPEGs keyed by (path, mtime),
          // so it's safe to serve from cache. Dramatically speeds up
          // repeat conversation views, especially on mobile.
          {
            urlPattern: ({ url }: { url: URL }) =>
              url.pathname === '/attachment' &&
              (url.searchParams.get('size') === 'small' ||
               url.searchParams.get('size') === 'thumb'),
            handler: 'CacheFirst',
            options: {
              cacheName: 'thumb-cache',
              expiration: {
                maxEntries: 2000,
                maxAgeSeconds: 30 * 24 * 60 * 60, // 30 days
              },
            },
          },
          // Avatars — CacheFirst with shorter TTL (avatars change rarely).
          {
            urlPattern: ({ url }: { url: URL }) =>
              url.pathname === '/avatar',
            handler: 'CacheFirst',
            options: {
              cacheName: 'avatar-cache',
              expiration: {
                maxEntries: 500,
                maxAgeSeconds: 7 * 24 * 60 * 60, // 7 days
              },
            },
          },
          // Full-size attachments — NetworkOnly (too large to cache).
          {
            urlPattern: ({ url }: { url: URL }) =>
              url.pathname === '/attachment',
            handler: 'NetworkOnly',
          },
        ],
        // Offline fallback: serve the SPA shell when a navigation fails.
        // Exclude API / media endpoints so the SW never intercepts them.
        navigateFallback: '/index.html',
        navigateFallbackAllowlist: [/^\//],
        navigateFallbackDenylist: [
          /^\/attachment(\?|\/|$)/,
          /^\/avatar(\?|\/|$)/,
          /^\/api\//,
          /^\/send(\?|$)/,
          /^\/events(\?|$)/,
          /^\/healthz(\?|$)/,
          /^\/login(\?|$)/,
          /^\/logout(\?|$)/,
        ],
      },
    }),
  ],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
  server: {
    // In dev mode, proxy API and SSE calls to the running FastAPI server.
    proxy: {
      '/api': 'http://localhost:8723',
      '/events': 'http://localhost:8723',
      '/healthz': 'http://localhost:8723',
      '/login': 'http://localhost:8723',
      '/logout': 'http://localhost:8723',
    },
  },
})
