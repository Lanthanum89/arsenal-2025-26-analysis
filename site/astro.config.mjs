// @ts-check
import { defineConfig } from "astro/config";
import { AstroPWAIntegration as AstroPWA } from "@vite-pwa/astro";

// GitHub Pages project site: https://lanthanum89.github.io/arsenal-2025-26-analysis/
const base = "/arsenal-2025-26-analysis/";

export default defineConfig({
  site: "https://lanthanum89.github.io",
  base,
  trailingSlash: "always",
  integrations: [
    AstroPWA({
      base,
      scope: base,
      registerType: "autoUpdate",
      includeManifestIcons: false,
      manifest: {
        name: "Built from the back: Arsenal in data",
        short_name: "Arsenal in data",
        description: "How Arsenal won the 2025/26 Premier League, and a live tracker for 2026/27.",
        start_url: base,
        scope: base,
        display: "standalone",
        background_color: "#FBF9F4",
        theme_color: "#FBF9F4",
        icons: [
          { src: "icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      generateSW: {
        navigateFallback: base,
        // Opening the PDF or a full-size chart is a page navigation too. Without this the service worker
        // answers it with the cached home page, so those links appeared to do nothing.
        navigateFallbackDenylist: [/\.pdf$/, /\/figures\//],
        globPatterns: ["**/*.{html,css,js,svg,png,woff2}"],
        maximumFileSizeToCacheInBytes: 4 * 1024 * 1024,
        // The PDF is large, so it is cached the first time someone opens it rather than up front
        runtimeCaching: [
          { urlPattern: /\.pdf$/, handler: "CacheFirst", options: { cacheName: "report", expiration: { maxEntries: 2 } } },
        ],
      },
    }),
  ],
});
