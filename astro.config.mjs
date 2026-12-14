import { defineConfig } from 'astro/config';

// The site is served from https://blueplanet-ai.github.io/blueprint-museum/.
// With a custom domain, set `site` to it and `base` to '/'.
export default defineConfig({
  vite: { build: { chunkSizeWarningLimit: 1000 } }, // Three.js is one ~700 kB chunk
  site: 'https://blueplanet-ai.github.io',
  base: '/blueprint-museum',
  trailingSlash: 'always',
});
