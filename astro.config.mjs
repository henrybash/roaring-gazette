// @ts-check
import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';

// SITE_URL / BASE_PATH are set by the GitHub Pages workflow (.github/workflows/deploy.yml).
// Locally, and once the custom domain is live, the site is served from the root.
const site = process.env.SITE_URL || 'https://theroaringgazette.net';
const base = process.env.BASE_PATH || '/';

/** Prefix root-relative <img src> and <a href> in Markdown articles with the base path. */
function rehypeBasePath() {
  const prefix = base.replace(/\/$/, '');
  /** @param {any} node */
  const visit = (node) => {
    if (node.type === 'element' && prefix) {
      for (const attr of ['src', 'href']) {
        const v = node.properties?.[attr];
        if (typeof v === 'string' && v.startsWith('/') && !v.startsWith('//') && !v.startsWith(prefix + '/')) {
          node.properties[attr] = prefix + v;
        }
      }
    }
    node.children?.forEach(visit);
  };
  return /** @param {any} tree */ (tree) => visit(tree);
}

export default defineConfig({
  site,
  base,
  output: 'static',
  trailingSlash: 'ignore',
  integrations: [tailwind({ applyBaseStyles: true })],
  markdown: { rehypePlugins: [rehypeBasePath] },
});
