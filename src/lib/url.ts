/**
 * Prefix a root-relative path with the deploy base path.
 * On GitHub Pages without a custom domain the site lives at /<repo>/; with a custom domain the base is "/".
 */
export function withBase(path: string): string {
  if (!path.startsWith('/') || path.startsWith('//')) return path;
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  return base + path;
}
